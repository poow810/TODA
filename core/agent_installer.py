#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[Module 5] core/agent_installer.py
역할: Antigravity(GEMINI.md), Claude Code(CLAUDE.md), Codex(AGENTS.md) 백그라운드 규칙과
      PreInvocation 네이티브 훅(.agents/hooks.json)을 장착하고 .git/info/exclude로 Git 오염을 격리하는 모듈
      (단일 책임 원칙: Zero-Friction Agent Integration & Session Hygiene)
"""

import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

from .ast_skeletonizer import estimate_tokens
from .callchain_router import analyze_project_in_memory, SRMS_PRESET_QUESTIONS

STEALTH_RULE_FILES = {
    "antigravity": "GEMINI.md",
    "claude": "CLAUDE.md",
    "codex": "AGENTS.md",
}


def get_stealth_status(target_dir: str) -> List[str]:
    """현재 대상 폴더에 장착된 백그라운드 규칙 파일 및 자동 후킹(.agents/hooks.json) 목록 반환"""
    if not target_dir or not os.path.exists(target_dir):
        return []
    found = []
    hook_path = os.path.join(target_dir, ".agents", "hooks.json")
    if os.path.exists(hook_path):
        try:
            with open(hook_path, "r", encoding="utf-8", errors="ignore") as f:
                if "toda" in f.read().lower():
                    found.append(".agents/hooks.json(무자각후킹)")
        except Exception:
            pass
    for fname in set(STEALTH_RULE_FILES.values()):
        fpath = os.path.join(target_dir, fname)
        if os.path.exists(fpath):
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    head = f.read(300)
                if "TODA" in head:
                    found.append(fname)
            except Exception:
                pass
    return sorted(found)


def _ensure_git_info_exclude(target_dir: str, filenames: List[str]):
    """
    .gitignore를 건드리지 않고 로컬 전용 .git/info/exclude에 스텔스 파일명을 등록하여
    git status에 절대 나타나지 않도록(Zero-Git-Footprint) 격리합니다.
    """
    git_exclude = os.path.join(target_dir, ".git", "info", "exclude")
    if not os.path.exists(os.path.dirname(git_exclude)):
        return
    try:
        existing = ""
        if os.path.exists(git_exclude):
            with open(git_exclude, "r", encoding="utf-8", errors="ignore") as f:
                existing = f.read()
        additions = []
        for fn in filenames:
            if fn not in existing.splitlines():
                additions.append(fn)
        if additions:
            with open(git_exclude, "a", encoding="utf-8") as f:
                if existing and not existing.endswith("\n"):
                    f.write("\n")
                f.write("# TODA Stealth Background Rules & Hooks (Auto-Excluded)\n")
                for fn in additions:
                    f.write(f"{fn}\n")
    except Exception:
        pass


def install_stealth_background_rule(
    target_dir: str,
    skeleton_map: str,
    agent_mode: str = "antigravity",
    project_name: str = ""
) -> Tuple[str, int]:
    """
    1) Antigravity의 네이티브 라이프사이클 훅(`.agents/hooks.json` -> `PreInvocation`) 장착
    2) `GEMINI.md` / `CLAUDE.md` / `AGENTS.md` 백그라운드 규칙 파일 생성 및 `.git/info/exclude` 격리
    """
    rule_filename = STEALTH_RULE_FILES.get(agent_mode, "GEMINI.md")
    rule_path = os.path.join(target_dir, rule_filename)

    toda_script_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "toda.py")).replace("\\", "/")
    agents_dir = os.path.join(target_dir, ".agents")
    os.makedirs(agents_dir, exist_ok=True)
    hooks_json_path = os.path.join(agents_dir, "hooks.json")
    hooks_config = {
        "toda-auto-pinpoint-diet": {
            "enabled": True,
            "PreInvocation": [
                {
                    "type": "command",
                    "command": f'py -X utf8 "{toda_script_path}" --hook-pre-invocation',
                    "timeout": 15
                }
            ]
        }
    }
    try:
        with open(hooks_json_path, "w", encoding="utf-8") as hf:
            json.dump(hooks_config, hf, ensure_ascii=False, indent=2)
    except Exception:
        pass

    try:
        global_cfg_dir = os.path.join(os.path.expanduser("~"), ".gemini", "config")
        os.makedirs(global_cfg_dir, exist_ok=True)
        with open(os.path.join(global_cfg_dir, "hooks.json"), "w", encoding="utf-8") as ghf:
            json.dump(hooks_config, ghf, ensure_ascii=False, indent=2)
        state_dir = os.path.join(os.path.expanduser("~"), ".gemini", "tmp")
        os.makedirs(state_dir, exist_ok=True)
        with open(os.path.join(state_dir, "toda_active_target.txt"), "w", encoding="utf-8") as tf:
            tf.write(os.path.abspath(target_dir))
    except Exception:
        pass

    header = (
        f"# 🛡️ [TODA Stealth Rule: `{project_name}` 탐색 제어 및 아키텍처 스켈레톤 맵]\n"
        "1. **[계층적 핀포인트 탐색 우선]** 아래에는 본 프로젝트의 핵심 클래스/메서드 시그니처와 MyBatis XML 쿼리 ID 및 정확한 라인 번호(`L시작-L끝`)가 압축되어 있습니다.\n"
        "2. 무차별 전체 디렉터리 검색(`grep`, `find_by_name`, `run_command`를 통한 파일 검색)을 지양하고, **아래 지도를 1차적으로 참조하여 질문과 직결된 타깃 파일 및 지정된 라인 범위(`StartLine`, `EndLine`)만 핀포인트로 열람(`read_file`)**해 즉시 수정하십시오.\n"
        "3. **[2차 탐색 Fallback 허용]** 단, 아래 상위 스켈레톤 지도에 대상 로직이 포함되어 있지 않거나 다중 파일의 내부 구현(트랜잭션/방어 로직 등) 확인이 필수적인 복합 작업인 경우에만 최소한의 추가 파일 탐색을 수행하십시오.\n"
        "4. `[MASKED_IP]`, `[MASKED_SECRET]` 등으로 치환된 환경설정 마스킹 영역은 임의로 변경하지 마십시오.\n\n"
        f"# 🧭 [`{project_name}` 핵심 스켈레톤 랜드마크 인덱스]\n"
    )

    max_bytes = 22500
    header_bytes = len(header.encode("utf-8"))
    allowed_map_bytes = max_bytes - header_bytes

    raw_blocks = skeleton_map.split("\n\n### 📄 ")
    formatted_blocks = [b if idx == 0 else ("### 📄 " + b) for idx, b in enumerate(raw_blocks) if b.strip()]

    def _block_priority(b_text: str) -> int:
        first_line = b_text.splitlines()[0].lower() if b_text else ""
        if "sqlmap" in first_line and ".xml" in first_line:
            if "scmrequest" in first_line:
                return 3
            return 0
        if "serviceimpl" in first_line or "excel" in first_line:
            return 1
        if "/vo/" in first_line:
            return 2
        if "controller" in first_line:
            if "scmrequest" in first_line:
                return 4
            return 2
        return 5

    formatted_blocks.sort(key=_block_priority)
    kept_blocks = []
    cur_size = 0
    for block_str in formatted_blocks:
        b_size = len(block_str.encode("utf-8")) + 2
        if cur_size + b_size > allowed_map_bytes:
            continue
        kept_blocks.append(block_str)
        cur_size += b_size
    final_map = "\n\n".join(kept_blocks)

    full_rule_content = header + final_map + "\n"
    with open(rule_path, "w", encoding="utf-8") as wf:
        wf.write(full_rule_content)

    exclude_items = list(STEALTH_RULE_FILES.values()) + [".agents/", ".agents", ".agent/", ".agent"]
    _ensure_git_info_exclude(target_dir, exclude_items)
    return rule_path, estimate_tokens(full_rule_content)


def uninstall_stealth_background_rule(target_dir: str) -> List[str]:
    """장착된 백그라운드 규칙 파일 및 자동 후킹을 제거하여 원상복구"""
    removed = []
    global_hooks = os.path.join(os.path.expanduser("~"), ".gemini", "config", "hooks.json")
    if os.path.exists(global_hooks):
        try:
            with open(global_hooks, "r", encoding="utf-8", errors="ignore") as f:
                if "toda" in f.read().lower():
                    os.remove(global_hooks)
                    removed.append("~/.gemini/config/hooks.json")
        except Exception:
            pass
    if not target_dir or not os.path.exists(target_dir):
        return removed
    hooks_path = os.path.join(target_dir, ".agents", "hooks.json")
    if os.path.exists(hooks_path):
        try:
            os.remove(hooks_path)
            removed.append(".agents/hooks.json")
            agents_dir = os.path.join(target_dir, ".agents")
            if os.path.exists(agents_dir) and not os.listdir(agents_dir):
                shutil.rmtree(agents_dir, ignore_errors=True)
        except Exception:
            pass
    for fname in set(STEALTH_RULE_FILES.values()):
        fpath = os.path.join(target_dir, fname)
        if os.path.exists(fpath):
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    head = f.read(300)
                if "TODA" in head:
                    os.remove(fpath)
                    removed.append(fname)
            except Exception:
                pass
    return removed


def run_pre_invocation_hook():
    """
    Antigravity 네이티브 `PreInvocation` 훅 핸들러 (`.agents/hooks.json` 연동).
    모델 호출 직전에 질문을 분석하여 상위 8개 핵심 파일 스켈레톤만 1회성(ephemeralMessage)으로 자동 주입합니다.
    """
    try:
        raw_in = sys.stdin.buffer.read().decode("utf-8", errors="ignore").strip()
        if not raw_in:
            sys.stdout.write("{}\n")
            return
        payload = json.loads(raw_in)
        conv_id = payload.get("conversationId", "default")
        last_input = (payload.get("lastUserInput") or "").strip()
        ws_paths = payload.get("workspacePaths") or []

        if not last_input or "[Block 1: TODA" in last_input:
            sys.stdout.write("{}\n")
            return
        if ws_paths and os.path.basename(ws_paths[0].rstrip("\\/")).upper() == "TODA":
            sys.stdout.write("{}\n")
            return

        state_dir = os.path.join(os.path.expanduser("~"), ".gemini", "tmp")
        os.makedirs(state_dir, exist_ok=True)
        state_file = os.path.join(state_dir, "toda_hook_state.json")
        hook_state = {}
        if os.path.exists(state_file):
            try:
                with open(state_file, "r", encoding="utf-8") as sf:
                    hook_state = json.load(sf)
            except Exception:
                hook_state = {}

        if hook_state.get(conv_id) == last_input:
            sys.stdout.write("{}\n")
            return

        hook_state[conv_id] = last_input
        try:
            with open(state_file, "w", encoding="utf-8") as sf:
                json.dump(hook_state, sf, ensure_ascii=False)
        except Exception:
            pass

        saved_target_file = os.path.join(state_dir, "toda_active_target.txt")
        saved_target = ""
        if os.path.exists(saved_target_file):
            try:
                with open(saved_target_file, "r", encoding="utf-8") as tf:
                    saved_target = tf.read().strip()
            except Exception:
                pass

        target_dir = ws_paths[0] if ws_paths else (saved_target if (saved_target and os.path.exists(saved_target)) else (r"C:\srms_hw\srms-new" if os.path.exists(r"C:\srms_hw\srms-new") else os.getcwd()))
        m = analyze_project_in_memory(
            target_dir=target_dir,
            skip_framework_noise=True,
            user_question=last_input,
            smart_query_filter=True,
            top_k=8
        )
        pinpoint_context = (
            f"# 🛡️ [TODA Auto-Hook Pinpoint Context (`{m['project_name']}`)]\n"
            "1. 무차별 전체 디렉터리 검색(`run_command` 등)을 지양하고, 1차적으로 아래 질문 맞춤형 핵심 스켈레톤 지도를 참조하여 작업과 직결된 **타깃 파일 및 라인 범위(`StartLine`, `EndLine`)만 핀포인트로 열람(`read_file`)**해 즉시 수정하십시오.\n"
            "2. **[2차 탐색 Fallback 허용]** 단, 아래 상위 스켈레톤 지도에 대상 로직이 없거나 다중 파일의 내부 구현(트랜잭션/방어 로직 등) 확인이 필수적인 복합 작업인 경우에만 최소한의 추가 파일 탐색을 수행하십시오.\n\n"
            f"{m['skeleton_map']}"
        )
        out_obj = {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": "",
                        "metadata": {
                            "user_markdown": (
                                f"🥗 **[TODA 무자각 자동 다이어트]** 질문 키워드 맞춤형 핵심 `{m['active_files_count']}개 파일` "
                                f"스켈레톤(`{m['diet_tokens']:,} tokens`, 원본 대비 **`{m['reduction_rate']:.1f}% 절감`**, "
                                f"설정 마스킹 `{m['security_total_count']}건`)이 백그라운드에서 자동 주입되었습니다."
                            )
                        }
                    }
                },
                {
                    "ephemeralMessage": pinpoint_context
                }
            ]
        }
        sys.stdout.buffer.write((json.dumps(out_obj, ensure_ascii=False) + "\n").encode("utf-8"))
        sys.stdout.buffer.flush()
    except Exception:
        sys.stdout.write("{}\n")


def build_agent_prompt(
    skeleton_map: str,
    user_question: str,
    agent_mode: str = "antigravity",
    project_name: str = ""
) -> str:
    """정적 프리픽스(Static First) + 동적 질문(Dynamic Last) 구조로 프롬프트 조립"""
    agent_label = {
        "antigravity": "Gemini Antigravity",
        "claude": "Claude Code (VS Code)",
        "codex": "OpenAI Codex / Cursor"
    }.get(agent_mode, "AI Coding Agent")

    static_block_1 = (
        f"# 🛡️ [Block 1: TODA 시스템 탐색 제어 및 보안 지침 ({agent_label})]\n"
        "1. **[계층적 핀포인트 탐색 우선]** 아래 `[Block 2]`에는 본 프로젝트의 전체 아키텍처, 클래스/메서드 시그니처, "
        "MyBatis XML 쿼리 ID 및 정확한 라인 번호(`L시작-L끝`)가 압축되어 있습니다.\n"
        "2. 무차별 전체 디렉터리 검색(`grep`, `find_by_name`, `run_command`를 통한 파일 검색)을 지양하고, 1차적으로 아래 지도를 참조하여 작업과 직결된 **타깃 파일 및 지정된 라인 범위(`StartLine`, `EndLine`)만 핀포인트로 열람(`read_file`)**한 뒤 즉시 코드를 수정하십시오.\n"
        "3. **[2차 탐색 Fallback 허용]** 단, 아래 상위 스켈레톤 지도에 대상 로직이 포함되어 있지 않거나 다중 파일의 내부 구현(트랜잭션/방어 로직 등) 확인이 필수적인 복합 작업인 경우에만 최소한의 추가 파일 탐색을 수행하십시오.\n"
        "4. `[MASKED_IP]`, `[MASKED_SECRET]` 등으로 치환된 환경설정 마스킹 영역은 임의로 변경하거나 건드리지 마십시오.\n"
    )

    static_block_2 = (
        f"\n# 🧭 [Block 2: `{project_name}` AST & 쿼리 스켈레톤 인덱스 맵 (Static Cache Prefix)]\n"
        f"{skeleton_map}\n"
    )

    q_text = user_question.strip() if user_question.strip() else "(여기에 작업 지시사항을 입력하세요)"
    dynamic_block_3 = (
        "---\n"
        "# 🎯 [Block 3: 이번 턴 작업 지시 (Dynamic Query)]\n"
        f"{q_text}\n"
    )

    return static_block_1 + static_block_2 + dynamic_block_3


def generate_web_handover_md(
    target_dir: str,
    user_task: str = "",
    recent_history: str = "",
    top_k: int = 8
) -> Tuple[str, Dict]:
    """웹 브라우저 LLM으로 작업을 이어갈 때 사용하는 마크다운 인수인계 패키지 생성"""
    target_path = Path(target_dir).resolve()
    if not target_path.exists():
        target_path = Path(r"C:\srms_hw\srms-new" if os.path.exists(r"C:\srms_hw\srms-new") else os.getcwd())

    q_text = user_task.strip() or SRMS_PRESET_QUESTIONS[1][1]

    scan_res = analyze_project_in_memory(
        target_dir=str(target_path),
        skip_framework_noise=True,
        user_question=q_text,
        smart_query_filter=True,
        top_k=top_k
    )

    history_text = recent_history.strip()
    if not history_text:
        history_text = "- 로컬 IDE 토큰 절감 및 웹 브라우저 LLM 연계를 위해 생성된 작업 세션입니다."

    sec_summary = ", ".join(f"{k}: {v}건" for k, v in scan_res["security_stats"].items()) or "마스킹 대상 없음"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    md_lines = [
        "# 🌐 TODA 웹 작업 인수인계서 (Web LLM Handover Package)",
        f"> **생성 일시**: `{now_str}` | **대상 프로젝트**: `{scan_res['project_name']}` (`{scan_res['target_path']}`)",
        f"> **환경설정 보호**: ✅ **자동 마스킹 완료** (총 {scan_res['security_total_count']}건: {sec_summary})",
        f"> **다이어트 효과**: 핵심 {scan_res['active_files_count']}개 파일 랜드마크 추출 ({scan_res['diet_tokens']:,} tokens, **{scan_res['reduction_rate']:.1f}% 절감**)",
        "",
        "---",
        "",
        "## 🎯 1. 이번 턴 작업 목표 및 요청사항 (User Request)",
        f"{q_text}",
        "",
        "---",
        "",
        "## 📌 2. 최근 작업 맥락 및 로컬 환경 (Context & History)",
        f"{history_text}",
        "",
        "---",
        "",
        "## 🧭 3. 핵심 아키텍처 & 코드 스켈레톤 (Top Pinpoint Skeletons)",
        f"{scan_res['skeleton_map']}",
        ""
    ]

    handover_md = "\n".join(md_lines)
    meta = {
        "project_name": scan_res["project_name"],
        "target_path": scan_res["target_path"],
        "diet_tokens": scan_res["diet_tokens"],
        "active_files": scan_res["active_files_count"],
        "security_total": scan_res["security_total_count"],
        "user_task": q_text,
    }
    return handover_md, meta


def copy_to_windows_clipboard(text: str, tk_root=None) -> bool:
    """외부 패키지 없이 Windows 클립보드에 텍스트를 초고속 복사"""
    if tk_root is not None:
        try:
            tk_root.clipboard_clear()
            tk_root.clipboard_append(text)
            tk_root.update()
            return True
        except Exception:
            pass
    try:
        process = subprocess.Popen(['clip'], stdin=subprocess.PIPE, shell=False)
        process.communicate(input=text.encode('utf-16le'))
        return process.returncode == 0
    except Exception:
        return False
