#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===================================================================================
Project: TODA (Token Diet Agent) v2.0 - Modular Architecture Entrypoint
Author: 박하운 (대교씨엔에스 비즈니스플랫폼팀)
Description:
    단일 책임 원칙(SRP)에 따라 분리된 `core/` 6대 모듈을 조합하여
    CLI, 백그라운드 훅(`PreInvocation`), 토스 스타일 대시보드(`toda_dashboard.py`)를
    연결하는 통합 진입점(Facade) 모듈입니다.

Core Architecture (`core/`):
    1. core/noise_filter.py       : 전자정부프레임워크 공통 노이즈(417개) 및 빌드 폴더 배제
    2. core/security_masker.py    : 로컬 환경설정 파일 접속 정보 예방적 마스킹
    3. core/ast_skeletonizer.py   : Java / MyBatis XML / SQL / Python 시그니처·줄 번호 추출
    4. core/callchain_router.py   : 한글 주석 인덱싱 + BM25 IDF + Controller~XML 호출 사슬 라우팅
    5. core/agent_installer.py    : GEMINI.md · CLAUDE.md · 훅 자동 세팅 및 Git 오염 격리
    6. core/telemetry_analyzer.py : transcript.jsonl 시스템 로그 파싱 및 실측 토큰 계측
===================================================================================
"""

import argparse
import os
import sys
from typing import Dict

from core import (
    IGNORE_DIRS,
    FRAMEWORK_NOISE_KEYWORDS,
    TARGET_EXTENSIONS,
    scan_project_files,
    SECURITY_PATTERNS,
    apply_security_masking,
    clean_whitespace_and_comments,
    extract_python_skeleton,
    extract_java_skeleton,
    extract_xml_skeleton,
    extract_sql_skeleton,
    reduce_file_content,
    estimate_tokens,
    KOREAN_DOMAIN_MAP,
    KOREAN_STOPWORDS,
    SRMS_PRESET_QUESTIONS,
    extract_query_keywords,
    filter_blocks_by_question,
    analyze_project_in_memory,
    STEALTH_RULE_FILES,
    get_stealth_status,
    install_stealth_background_rule,
    uninstall_stealth_background_rule,
    run_pre_invocation_hook,
    build_agent_prompt,
    generate_web_handover_md,
    copy_to_windows_clipboard,
    parse_antigravity_telemetry,
)


def run_cli_ask(target_dir: str, question: str, agent_mode: str = "antigravity"):
    """터미널에서 toda ask '질문' 실행 시 메모리 압축 후 클립보드에 즉시 복사"""
    m = analyze_project_in_memory(
        target_dir=target_dir,
        skip_framework_noise=True,
        user_question=question,
        smart_query_filter=True,
        top_k=8
    )
    prompt = build_agent_prompt(
        skeleton_map=m["skeleton_map"],
        user_question=question,
        agent_mode=agent_mode,
        project_name=m["project_name"]
    )
    copy_to_windows_clipboard(prompt)

    print("\n" + "=" * 68)
    print(f"🥗 [TODA] 프로젝트 압축 완료! ({m['raw_tokens']:,} tokens ➔ {m['diet_tokens']:,} tokens, {m['reduction_rate']:.1f}% 절감)")
    print(f"🛡️ [환경설정 보호] 접속 설정값 총 {m['security_total_count']}건 자동 마스킹 완료")
    print(f"⏱️ [속도] {m['elapsed_sec']:.2f}초 소요 (Zero Footprint)")
    print("📋 최적화된 프롬프트가 클립보드에 복사되었습니다.")
    print("=" * 68 + "\n")


def run_toda_diet(target_dir: str, output_file: str, max_files: int = 150) -> Dict:
    """파일 출력 호환 모드"""
    m = analyze_project_in_memory(target_dir=target_dir, skip_framework_noise=True, max_files=max_files)
    prompt = build_agent_prompt(
        skeleton_map=m["skeleton_map"],
        user_question="위 인덱스를 바탕으로 지정된 타깃 파일만 핀포인트로 열람하여 수정하라.",
        agent_mode="antigravity",
        project_name=m["project_name"]
    )
    with open(output_file, 'w', encoding='utf-8') as wf:
        wf.write(prompt)

    print("\n" + "=" * 65)
    print("🎉 [TODA] 토큰 다이어트 인덱스 빌드 완료!")
    print("=" * 65)
    print(f"📁 전체 파일 수 / 핵심 선별 : {m['total_repo_files']} 개 중 {m['files_count']} 개 핵심 파일 압축")
    print(f"📦 핵심 파일 원본 토큰     : {m['raw_tokens']:,} tokens")
    print(f"🥗 다이어트 후 토큰        : {m['diet_tokens']:,} tokens")
    print(f"🔥 토큰 절감률             : {m['reduction_rate']:.1f}% 절감")
    print(f"⏱️ 소요 시간               : {m['elapsed_sec']:.2f} 초")
    print(f"👉 생성된 파일 경로        : {os.path.abspath(output_file)}")
    print("=" * 65 + "\n")
    return m


def main():
    # 1. Antigravity PreInvocation 자동 후킹 모드
    if "--hook-pre-invocation" in sys.argv:
        run_pre_invocation_hook()
        return

    # 2. 인자 없이 실행하면 Toss-Style 대시보드(toda_dashboard.py) 즉시 실행
    if len(sys.argv) == 1 or "--dashboard" in sys.argv:
        import toda_dashboard
        toda_dashboard.launch_toss_dashboard(open_browser=True)
        return

    # 3. 'toda hook on/off [경로]' 서브커맨드
    if len(sys.argv) >= 2 and sys.argv[1].lower() == "hook":
        action = sys.argv[2].lower() if len(sys.argv) >= 3 else "on"
        target = sys.argv[3] if len(sys.argv) >= 4 else (r"C:\srms_hw\srms-new" if os.path.exists(r"C:\srms_hw\srms-new") else os.getcwd())
        if action in ["off", "disable", "remove"]:
            removed = uninstall_stealth_background_rule(target)
            print(f"🧹 [TODA] 무자각 자동 후킹 및 스텔스 룰 해제 완료: {removed}")
        else:
            m = analyze_project_in_memory(target_dir=target, skip_framework_noise=True, smart_query_filter=False)
            install_stealth_background_rule(
                target_dir=target,
                skeleton_map=m["full_skeleton_map"],
                agent_mode="antigravity",
                project_name=m["project_name"]
            )
            install_stealth_background_rule(
                target_dir=target,
                skeleton_map=m["full_skeleton_map"],
                agent_mode="claude",
                project_name=m["project_name"]
            )
            print("\n" + "=" * 72)
            print(f"⚡ [TODA 완전 무자각 모드 ON] '{m['project_name']}' 자동 후킹 장착 완료!")
            print("   • 장착 항목: .agents/hooks.json + GEMINI.md + CLAUDE.md")
            print("   • Git 격리 : .git/info/exclude 자동 등록 완료 (git status 오염 0%)")
            print("=" * 72 + "\n")
        return

    # 4. 'toda ask "질문"' 서브커맨드
    if len(sys.argv) >= 2 and sys.argv[1].lower() == "ask":
        q = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else ""
        target = r"C:\srms_hw\srms-new" if os.path.exists(r"C:\srms_hw\srms-new") else "."
        run_cli_ask(target, q)
        return

    # 5. 'toda handover [질문]' 서브커맨드
    is_handover_cmd = (len(sys.argv) >= 2 and sys.argv[1].lower() in ["handover", "web", "--web-handover", "--handover"]) or ("--web-handover" in sys.argv)
    if is_handover_cmd:
        target = r"C:\srms_hw\srms-new" if os.path.exists(r"C:\srms_hw\srms-new") else os.getcwd()
        filtered_args = [a for a in sys.argv[1:] if a.lower() not in ["handover", "web", "--web-handover", "--handover"] and not a.startswith("--")]
        q = " ".join(filtered_args) if filtered_args else ""
        md_text, meta = generate_web_handover_md(target_dir=target, user_task=q)
        out_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "TODA_WEB_HANDOVER.md")
        with open(out_file, "w", encoding="utf-8") as wf:
            wf.write(md_text)
        copy_to_windows_clipboard(md_text)
        print(f"🌐 [TODA 웹 인수인계서 생성 완료] {out_file} ({meta['diet_tokens']:,} tokens)")
        return

    parser = argparse.ArgumentParser(
        description="TODA (Token Diet Agent) v2.0: 모듈형 컨텍스트 압축 솔루션"
    )
    parser.add_argument("target_dir", nargs="?", default=r"C:\srms_hw\srms-new", help="스캔할 소스코드 루트 디렉터리 경로")
    parser.add_argument("-o", "--output", default="toda_context.md", help="출력될 마크다운 파일명")
    parser.add_argument("-m", "--max-files", type=int, default=150, help="최대 스캔 파일 개수")
    parser.add_argument("--cli", action="store_true", help="콘솔 파일 생성 모드로 실행")

    args = parser.parse_args()
    run_toda_diet(args.target_dir, args.output, args.max_files)


if __name__ == "__main__":
    main()
