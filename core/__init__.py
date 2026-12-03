#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TODA Core Engine Package (6 Single-Responsibility Modules)
1. noise_filter        : 전자정부프레임워크 공통 노이즈(417개) 및 빌드 산출물 배제
2. security_masker     : 환경설정 파일 접속 정보 예방적 정규식 마스킹
3. ast_skeletonizer    : Java / MyBatis XML / SQL / Python 시그니처 및 원본 라인 번호 추출
4. callchain_router    : 한글 주석 인덱싱 + BM25 IDF + Controller~XML 호출 사슬 묶기
5. agent_installer     : GEMINI.md / CLAUDE.md / PreInvocation 훅 장착 및 .git/info/exclude 격리
6. telemetry_analyzer  : transcript.jsonl 시스템 로그 파싱 및 Before/After 토큰 계측
"""

from .noise_filter import (
    IGNORE_DIRS,
    FRAMEWORK_NOISE_KEYWORDS,
    TARGET_EXTENSIONS,
    scan_project_files,
)
from .security_masker import (
    SECURITY_PATTERNS,
    apply_security_masking,
)
from .ast_skeletonizer import (
    clean_whitespace_and_comments,
    extract_python_skeleton,
    extract_java_skeleton,
    extract_xml_skeleton,
    extract_sql_skeleton,
    reduce_file_content,
    estimate_tokens,
)
from .callchain_router import (
    KOREAN_DOMAIN_MAP,
    KOREAN_STOPWORDS,
    SRMS_PRESET_QUESTIONS,
    extract_query_keywords,
    filter_blocks_by_question,
    analyze_project_in_memory,
)
from .agent_installer import (
    STEALTH_RULE_FILES,
    get_stealth_status,
    install_stealth_background_rule,
    uninstall_stealth_background_rule,
    run_pre_invocation_hook,
    build_agent_prompt,
    generate_web_handover_md,
    copy_to_windows_clipboard,
)
from .telemetry_analyzer import (
    parse_antigravity_telemetry,
)
