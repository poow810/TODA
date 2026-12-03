#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[Module 2] core/security_masker.py
역할: 로컬 환경설정 파일(globals.properties, context-datasource.xml 등) 및 소스코드 내
      접속 정보(IP, 시크릿 설정값 등)를 메모리 상에서 예방적으로 자동 마스킹하는 모듈 (단일 책임 원칙: Security Masking)
"""

import re
from typing import Dict, Tuple

SECURITY_PATTERNS = [
    # 1) IPv4 주소
    (
        "IP 주소",
        r'\b(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\b',
        '[MASKED_IP]'
    ),
    # 2) XML 설정 파일 내 password/secret/api_key/token 속성
    (
        "XML 시크릿",
        r'(?i)(<property\s+name=["\'](?:password|passwd|pwd|secret|api_key|token)["\']\s+value=["\'])([^"\']+)(["\'])',
        r'\1[MASKED_SECRET]\3'
    ),
    # 3) Properties / INI 설정 파일 내 시크릿 설정값
    (
        "설정 시크릿",
        r'(?im)^(\s*[^#\n]*?(?:password|passwd|pwd|secret|api_key|token)\s*[=:]\s*)([^\s"\'#\r\n]+)',
        r'\1[MASKED_SECRET]'
    ),
    # 4) 소스코드 내 시크릿 문자열
    (
        "코드 시크릿",
        r'(?i)(password|passwd|pwd|secret|api_key|token)\s*([=:]\s*)["\'][^"\']+["\']',
        r'\1\2"[MASKED_SECRET]"'
    ),
    # 5) 암복호화 및 토큰화 함수 호출
    (
        "암복호화 호출",
        r'(?i)SCP\.DEC_B64\([^)]+\)',
        '[DECRYPT_FUNCTION_CALL]'
    ),
    (
        "암호화 모듈",
        r'(?i)DAMO\.[A-Z0-9_]+\([^)]+\)',
        '[CRYPTO_MODULE_CALL]'
    ),
    # 6) SAP Client ID (MANDT) 고유 식별자 마스킹
    (
        "SAP MANDT",
        r'(?i)\bmandt\s*=\s*[\'"][0-9]{3}[\'"]',
        "mandt='[MANDT]'"
    ),
    # 7) 개인정보 의심 패턴 (주민등록번호 / 휴대폰 번호)
    (
        "주민등록번호",
        r'\b\d{6}-[1-4]\d{6}\b',
        '[MASKED_RRN]'
    ),
    (
        "전화번호",
        r'\b01[016789]-\d{3,4}-\d{4}\b',
        '[MASKED_PHONE]'
    ),
]


def apply_security_masking(text: str) -> Tuple[str, Dict[str, int]]:
    """환경설정 및 코드 내 접속 설정값·식별자를 자동 마스킹하고 항목별 건수를 반환합니다."""
    stats: Dict[str, int] = {}
    for label, pattern, replacement in SECURITY_PATTERNS:
        matches = re.findall(pattern, text)
        if matches:
            stats[label] = stats.get(label, 0) + len(matches)
            text = re.sub(pattern, replacement, text)
    return text, stats
