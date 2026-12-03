#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[Module 1] core/noise_filter.py
역할: 전자정부프레임워크 공통 컴포넌트(417개) 및 빌드 산출물(target 등) 노이즈를 배제하고
      핵심 비즈니스 소스코드만 식별·정렬하는 정적 파일 필터링 모듈 (단일 책임 원칙: Noise Filtering)
"""

import os
from pathlib import Path
from typing import List, Tuple

IGNORE_DIRS = {
    '.git', '.svn', '.hg', '__pycache__', 'node_modules', 'venv', '.venv',
    'dist', 'build', 'target', '.idea', '.vscode', '.gradle', 'bin', '.settings'
}

# 전자정부 프레임워크 기본 공통 샘플/보일러플레이트 경로 키워드
FRAMEWORK_NOISE_KEYWORDS = [
    'egovframework\\com', 'egovframework/com',
    'egovframework\\rte', 'egovframework/rte',
    'egovframework\\sqlmap\\com', 'egovframework/sqlmap/com',
    'egovframework\\validator', 'egovframework/validator',
    'egovframework\\spring\\com', 'egovframework/spring/com',
    'egovframework\\egovprops\\conf', 'egovframework/egovprops/conf',
    'src\\script\\oracle', 'src/script/oracle',
    '_create_oracle.sql', '_insert_oracle.sql',
    'src\\test', 'src/test',
    'webapp\\js', 'webapp/js',
    'webapp\\css', 'webapp/css',
    'webapp\\images', 'webapp/images',
    'webapp\\resource', 'webapp/resource',
    'webapp\\web-inf\\config\\egovframework', 'webapp/web-inf/config/egovframework',
]

TARGET_EXTENSIONS = {
    '.py', '.sql', '.pls', '.pkb', '.java', '.ts', '.js', '.xml', '.yml', '.yaml', '.properties'
}


def scan_project_files(
    target_dir: str,
    skip_framework_noise: bool = True,
    max_files: int = 150
) -> Tuple[List[str], List[str]]:
    """
    프로젝트 디렉터리를 순회하며 전체 후보 파일(all_candidate_files)과
    프레임워크 공통 노이즈를 제거한 핵심 비즈니스 파일(selected_files) 목록을 반환합니다.
    """
    target_path = Path(target_dir).resolve()
    if not target_path.exists():
        raise FileNotFoundError(f"지정한 경로를 찾을 수 없습니다: {target_dir}")

    all_candidate_files: List[str] = []
    filtered_files: List[str] = []

    for root, dirs, files in os.walk(target_path):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith('.')]
        for f in files:
            ext = Path(f).suffix.lower()
            if ext in TARGET_EXTENSIONS:
                full_p = os.path.join(root, f)
                rel_p = os.path.relpath(full_p, target_path)
                all_candidate_files.append(full_p)

                if skip_framework_noise:
                    rel_lower = rel_p.lower()
                    is_noise = any(kw.lower() in rel_lower for kw in FRAMEWORK_NOISE_KEYWORDS)
                    if is_noise and 'globals.properties' not in rel_lower:
                        continue
                    if 'validator' in rel_lower or 'message-' in rel_lower:
                        continue
                filtered_files.append(full_p)

    def sort_key(fpath: str):
        rel = os.path.relpath(fpath, target_path).lower()
        if 'daekyocns' in rel or 'sqlmap' in rel:
            return (0, rel)
        if 'spring' in rel or 'globals.properties' in rel:
            return (1, rel)
        return (2, rel)

    filtered_files.sort(key=sort_key)
    selected_files = filtered_files[:max_files]
    return all_candidate_files, selected_files
