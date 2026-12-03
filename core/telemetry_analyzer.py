#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[Module 6] core/telemetry_analyzer.py
역할: Antigravity 내부 시스템 로그(.system_generated/logs/transcript.jsonl)를 파싱하여
      실제 API 토큰(input_tokens, cache_read_tokens, output_tokens), 도구 호출 횟수, 소요 시간을 정밀 계측하는 모듈
      (단일 책임 원칙: Telemetry & Benchmark Verification)
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Optional


def parse_antigravity_telemetry(max_sessions: int = 10) -> str:
    """
    Antigravity 내부 시스템 로그(transcript.jsonl)를 파싱하여
    각 대화 세션 및 질문(Turn)별 실제 API 토큰 사용량, 도구 호출 횟수, 소요 시간을 반환합니다.
    """
    brain_dir = Path(os.path.expanduser("~")) / ".gemini" / "antigravity" / "brain"
    if not brain_dir.exists():
        return f"❌ Antigravity 로그 경로를 찾을 수 없습니다: {brain_dir}"

    log_files = []
    for conv_dir in brain_dir.iterdir():
        if conv_dir.is_dir():
            t_file = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
            if t_file.exists():
                log_files.append((t_file.stat().st_mtime, conv_dir.name, t_file))

    if not log_files:
        return "❌ 분석할 Antigravity 대화 로그(transcript.jsonl)가 없습니다."

    log_files.sort(key=lambda x: x[0], reverse=True)
    log_files = log_files[:max_sessions]

    def parse_iso_ts(ts_str: str) -> Optional[float]:
        if not ts_str:
            return None
        try:
            if ts_str.endswith("Z"):
                ts_str = ts_str[:-1] + "+00:00"
            return datetime.fromisoformat(ts_str).timestamp()
        except Exception:
            return None

    out_lines = [
        "# 📊 Antigravity 공식 API 텔레메트리 실측 리포트 (TODA Telemetry Analyzer)",
        f"- **계측 시각**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **데이터 출처**: `%USERPROFILE%\\.gemini\\antigravity\\brain\\<Session-ID>\\.system_generated\\logs\\transcript.jsonl`",
        "- **계측 원리**: Antigravity 엔진이 기록한 실제 API 응답 헤더의 토큰 수치(`input_tokens`, `cache_read_tokens`, `output_tokens`)와 타임스탬프를 직접 추출한 공식 실측치입니다.",
        "=" * 95,
        ""
    ]

    for mtime, conv_id, t_file in log_files:
        steps = []
        try:
            with open(t_file, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        steps.append(json.loads(line))
                    except Exception:
                        pass
        except Exception:
            continue

        if not steps:
            continue

        turns = []
        current_turn = None
        for st in steps:
            st_type = st.get("type", "")
            if st_type == "USER_INPUT":
                if current_turn:
                    turns.append(current_turn)
                raw_content = st.get("content", "")
                m_req = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw_content, re.DOTALL)
                user_text = m_req.group(1).strip() if m_req else raw_content.strip()
                is_toda = (
                    ("[Block 1: TODA" in user_text)
                    or ("TODA" in user_text[:120] and "Block 2" in user_text)
                    or ("[TODA-Stealth]" in user_text)
                    or ("TODA Stealth Rule" in raw_content)
                )
                first_line = user_text.splitlines()[-1].strip() if ("[Block 1: TODA" in user_text) else (user_text.splitlines()[0].strip() if user_text else "(빈 질문)")
                current_turn = {
                    "is_toda": is_toda,
                    "question_preview": first_line[:90],
                    "start_ts": parse_iso_ts(st.get("created_at", "")),
                    "end_ts": parse_iso_ts(st.get("created_at", "")),
                    "llm_steps": 0,
                    "input_tokens": 0,
                    "cache_read_tokens": 0,
                    "output_tokens": 0,
                    "tool_calls": [],
                }
            elif current_turn is not None:
                ts = parse_iso_ts(st.get("created_at", ""))
                if ts and (current_turn["end_ts"] is None or ts > current_turn["end_ts"]):
                    current_turn["end_ts"] = ts
                c_text = st.get("content", "")
                if any(kw in c_text for kw in ["TODA Auto-Hook", "TODA 무자각 자동 다이어트", "TODA Stealth Rule"]):
                    current_turn["is_toda"] = True
                m_comp = re.search(r"Completed At:\s*([0-9T:\-\+\.]+)", c_text)
                if m_comp:
                    comp_ts = parse_iso_ts(m_comp.group(1))
                    if comp_ts and (current_turn["end_ts"] is None or comp_ts > current_turn["end_ts"]):
                        current_turn["end_ts"] = comp_ts

                if st_type == "PLANNER_RESPONSE":
                    current_turn["llm_steps"] += 1
                    current_turn["input_tokens"] += int(st.get("input_tokens", 0) or 0)
                    current_turn["cache_read_tokens"] += int(st.get("cache_read_tokens", 0) or 0)
                    current_turn["output_tokens"] += int(st.get("output_tokens", 0) or 0)
                    for tc in st.get("tool_calls", []) or []:
                        t_name = tc.get("name", "unknown")
                        current_turn["tool_calls"].append(t_name)

        if current_turn:
            if current_turn["end_ts"] and mtime >= current_turn["end_ts"] and (mtime - current_turn["end_ts"]) < 300:
                current_turn["end_ts"] = mtime
            turns.append(current_turn)

        if not turns:
            continue

        conv_time_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
        total_conv_in = sum(t["input_tokens"] for t in turns)
        total_conv_cache = sum(t["cache_read_tokens"] for t in turns)
        total_conv_out = sum(t["output_tokens"] for t in turns)
        total_conv_tools = sum(len(t["tool_calls"]) for t in turns)

        out_lines.append(f"## 💬 세션 ID: `{conv_id}` (최근 활동: {conv_time_str})")
        out_lines.append(
            f"   - **세션 누적 합계**: 총 `{total_conv_in + total_conv_cache + total_conv_out:,}` tokens "
            f"(신규 Input: `{total_conv_in:,}` | 캐시 적중: `{total_conv_cache:,}` | Output: `{total_conv_out:,}`) "
            f"| 도구 호출 총 `{total_conv_tools}`회"
        )
        out_lines.append("")

        for idx, t in enumerate(turns, 1):
            badge = "🟢 [After: TODA 다이어트 적용]" if t["is_toda"] else "🔴 [Before: 일반 질문]"
            dur = (t["end_ts"] - t["start_ts"]) if (t["start_ts"] and t["end_ts"] and t["end_ts"] >= t["start_ts"]) else 0.0
            total_t = t["input_tokens"] + t["cache_read_tokens"] + t["output_tokens"]
            tool_summary = ", ".join(t["tool_calls"]) if t["tool_calls"] else "도구 호출 없음 (0회)"
            out_lines.append(f"   ### [Turn {idx}] {badge} \"{t['question_preview']}\"")
            out_lines.append(
                f"   - **⏱️ 소요 시간**: `{dur:.1f} 초`  |  "
                f"**🔍 파일/도구 탐색 횟수**: `{len(t['tool_calls'])} 회` ({tool_summary})  |  "
                f"**🧠 LLM 추론 턴수**: `{t['llm_steps']} 스텝`"
            )
            out_lines.append(
                f"   - **🪙 토큰 상세**: 총 **`{total_t:,}` tokens** "
                f"(신규 Input: `{t['input_tokens']:,}` + 캐시 재사용: `{t['cache_read_tokens']:,}` + Output/Thinking: `{t['output_tokens']:,}`)"
            )
            out_lines.append("")

        out_lines.append("-" * 95)
        out_lines.append("")

    return "\n".join(out_lines)
