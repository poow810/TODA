#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[Module 4] core/callchain_router.py
역할: 사용자 질문에서 영문 식별자·도메인 사전·한글 주석 명사를 추출하고,
      BM25 IDF 희소 가중치와 Controller ↔ ServiceImpl ↔ DAO ↔ XML 호출 사슬(Call-Graph)을 결합해
      질문 맞춤형 핵심 파일 세트를 선별하는 라우팅 모듈 (단일 책임 원칙: Call-Chain Routing, Agentless 2024 기반)
"""

import os
import re
import time
from pathlib import Path
from typing import Dict, List, Tuple

from .noise_filter import scan_project_files
from .security_masker import apply_security_masking
from .ast_skeletonizer import reduce_file_content, estimate_tokens

KOREAN_DOMAIN_MAP = {
    "작업": ["job", "jobmanagement", "srmsjob"],
    "작업관리": ["job", "jobmanagement", "srmsjob"],
    "정기작업": ["job", "jobmanagement", "srmsjob"],
    "예약": ["reserve", "reservejob"],
    "일정": ["schedule", "srmsschedule"],
    "공수": ["schedule", "srmsschedule", "dashboard", "schhour"],
    "대시보드": ["dashboard", "srmsdashboard"],
    "집계": ["dashboard", "stat", "matrix"],
    "연간": ["dashboard", "year", "matrix", "annual"],
    "원장": ["excel", "exceldownload", "matrix", "jobmanagement"],
    "엑셀": ["excel", "exceldownload", "poi", "workbook"],
    "다운로드": ["excel", "download", "exceldownload"],
    "지체": ["exceldownload", "job_ex", "job_req_date", "delay"],
    "지체일자": ["exceldownload", "job_ex", "job_req_date"],
    "적시": ["exceldownload", "jobmanagement"],
    "시스템": ["mysystem", "system", "duty"],
    "내시스템": ["mysystem", "duty"],
    "업무시스템": ["duty", "mysystem", "srmsduty"],
    "담당자": ["duty", "charger", "srmsduty", "emp"],
    "권한": ["auth", "role", "author", "authorcode"],
    "결재": ["dcms", "wf_form", "scm", "confirm"],
    "승인": ["confirm", "confirm1_updatejob", "confirm2_updatejob", "scm"],
    "형상": ["scm", "scmrequest"],
    "배포": ["scm", "scmrequest"],
    "만족도": ["dcms", "satisfaction"],
    "게시판": ["board", "bbs"],
    "공지": ["board", "notice"],
    "로그인": ["login", "session", "user"],
    "세션": ["session", "login"],
    "공통코드": ["code", "cmmncode", "common"],
    "쿼리": ["sqlmap", "xml", "mapper", "dao"],
    "매퍼": ["sqlmap", "xml", "mapper"],
    "건수": ["cnt", "count", "sqlmap"],
    "페이징": ["cnt", "count", "page", "firstindex"],
    "반올림": ["round", "calculatematrixtotal", "serviceimpl"],
    "수정": ["update", "edit", "modify"],
    "등록": ["insert", "regist", "add"],
    "삭제": ["delete", "remove"],
    "조회": ["select", "list", "detail"],
}

KOREAN_STOPWORDS = {
    "있어", "없어", "같아", "해줘", "알려줘", "확인", "어떻게", "무엇", "에서", "으로",
    "하는데", "하거든", "그냥", "지금", "기존", "부분", "경우", "전체", "대한", "위해",
}

SRMS_PRESET_QUESTIONS = [
    (
        "🏆 추천 1: 작업관리 PI 검색 시 페이징 건수(Count) 누락 버그 수정",
        "작업 관리(Job Management) 목록 화면에서 검색 조건을 'PI'(searchCnd가 '4'인 경우)로 선택해 검색하면, "
        "목록 조회 쿼리에서는 필터링이 되는데 전체 건수(Count) 조회 쿼리에서는 해당 조건이 누락되어 페이징 건수가 맞지 않는 버그가 있어. "
        "원인이 되는 MyBatis XML 쿼리 파일을 찾아 누락된 조건을 동일하게 추가해줘."
    ),
    (
        "🥈 추천 2: 일정/공수 관리 시간 수정 시 작업 내용(schText) 동시 수정",
        "일정 및 공수 관리(Schedule Management)에서 기등록된 공수를 수정(updateSchedule)할 때, "
        "현재는 작업 시간(schHour)만 업데이트되고 작업 내용(schText)은 수정되지 않고 있어. "
        "schText 값이 비어있지 않을 경우 함께 업데이트되도록 MyBatis 매퍼 쿼리를 수정해줘."
    ),
    (
        "🥉 추천 3: 대시보드 OPS/CONFIG 구분 기준 설명 및 소수점 2자리 반올림 수정",
        "대시보드(Dashboard)의 연간 시스템별 공수 집계에서 보기 모드(viewMode)가 'OPS'일 때와 'CONFIG'일 때 "
        "각각 어떤 테이블의 어떤 컬럼값으로 구분하는지 설명해주고, ServiceImpl에서 연간 총합계(calculateMatrixTotal)를 계산할 때 "
        "소수점 첫째 자리가 아니라 소수점 둘째 자리까지 반올림하도록 코드를 수정해줘."
    ),
]


def extract_query_keywords(user_question: str) -> List[str]:
    """사용자 질문에서 영문 식별자, 한국어 도메인 사전 매핑어, 코드 주석 대조용 한글 명사를 추출"""
    if not user_question or not user_question.strip():
        return []
    keywords = set()

    for w in re.findall(r'[A-Za-z_][A-Za-z0-9_]{1,}', user_question):
        wl = w.lower()
        if wl not in {'the', 'and', 'for', 'with', 'from', 'into', 'when', 'where', 'select', 'java', 'xml'}:
            keywords.add(wl)

    q_nospace = re.sub(r'\s+', '', user_question)
    for kr_key, en_list in KOREAN_DOMAIN_MAP.items():
        if kr_key in user_question or kr_key in q_nospace:
            for en_kw in en_list:
                keywords.add(en_kw.lower())

    for kr_word in re.findall(r'[가-힣]{2,}', user_question):
        stem = re.sub(r'(에서|으로|에게|까지|부터|이랑|하고|이라|에는|에도|은|는|이|가|을|를|도|만|의|에|와|과)$', '', kr_word)
        if len(stem) >= 2 and stem not in KOREAN_STOPWORDS:
            keywords.add(stem)

    return sorted(keywords)


def _extract_module_stem(rel_path: str) -> str:
    """파일명에서 Controller/ServiceImpl/DAO/VO/Excel 접미사를 제거한 핵심 도메인 모듈명 추출"""
    base = os.path.splitext(os.path.basename(rel_path))[0].lower()
    base = re.sub(r'^srms', '', base)
    base = re.sub(r'(restcontroller|controller|serviceimpl|service|dao|mapper|excel|vo|entity)$', '', base)
    return base.strip('_-')


def filter_blocks_by_question(
    file_entries: List[Dict],
    user_question: str,
    top_k: int = 10
) -> Tuple[List[Dict], List[str]]:
    """
    [BM25 IDF 가중치 + 한글 주석 자동 인덱싱 + Call-Graph(Controller-Service-DAO-XML) 연쇄 묶기]
    """
    keywords = extract_query_keywords(user_question)
    if not keywords:
        return file_entries, []

    q_lower = user_question.lower()
    prefer_xml = any(k in q_lower for k in ['xml', 'mybatis', '쿼리', '매퍼', 'sql', '건수', 'count', '테이블', '컬럼'])
    prefer_service = any(k in q_lower for k in ['service', 'serviceimpl', '로직', '계산', '반올림', '엑셀', '다운로드'])

    kw_idf = {}
    for kw in keywords:
        if len(kw) < 2:
            continue
        df = sum(
            1 for e in file_entries
            if (kw in e["rel_path"].lower()) or (kw in e["diet_code"].lower()) or (kw in e["raw_code"].lower())
        )
        if df == 0:
            kw_idf[kw] = 1.0
        elif df <= 3:
            kw_idf[kw] = 1.8
        elif df <= 8:
            kw_idf[kw] = 1.35
        elif df <= 20:
            kw_idf[kw] = 1.0
        else:
            kw_idf[kw] = 0.7

    base_scores = {}
    stem_best_score: Dict[str, float] = {}

    for idx, entry in enumerate(file_entries):
        rel_l = entry["rel_path"].lower()
        diet_l = entry["diet_code"].lower()
        raw_l = entry["raw_code"].lower()
        score = 0.0

        if 'globals.properties' in rel_l:
            score += 15.0

        for kw, idf_w in kw_idf.items():
            if kw in rel_l:
                score += 35.0 * idf_w
            if kw in diet_l:
                score += 45.0 * idf_w
            elif kw in raw_l:
                score += 22.0 * idf_w

        if score > 0:
            if prefer_xml and rel_l.endswith('.xml') and 'sqlmap' in rel_l:
                score += 25.0
            if prefer_service and ('service' in rel_l or 'excel' in rel_l):
                score += 20.0
            base_scores[idx] = score
            stem = _extract_module_stem(rel_l)
            if len(stem) >= 3:
                stem_best_score[stem] = max(stem_best_score.get(stem, 0.0), score)

    if not base_scores:
        return file_entries, keywords

    scored = []
    for idx, entry in enumerate(file_entries):
        sc = base_scores.get(idx, 0.0)
        rel_l = entry["rel_path"].lower()
        stem = _extract_module_stem(rel_l)
        if stem in stem_best_score and stem_best_score[stem] >= 40.0:
            sc += stem_best_score[stem] * 0.28
        if sc > 0:
            scored.append((sc, entry))

    scored.sort(key=lambda x: (-x[0], x[1]["rel_path"]))
    selected = [item[1] for item in scored[:top_k]]
    return selected, keywords


def analyze_project_in_memory(
    target_dir: str,
    skip_framework_noise: bool = True,
    max_files: int = 150,
    user_question: str = "",
    smart_query_filter: bool = False,
    top_k: int = 8
) -> Dict:
    """
    타깃 폴더에 파일을 생성하지 않고 메모리 상에서 노이즈 필터링 -> 환경설정 마스킹 ->
    AST/XML 스켈레톤 추출 -> 호출 사슬 라우팅을 수행하고 토큰 절감 지표를 반환합니다.
    """
    start_time = time.time()
    target_path = Path(target_dir).resolve()

    all_candidate_files, selected_files = scan_project_files(
        target_dir=str(target_path),
        skip_framework_noise=skip_framework_noise,
        max_files=max_files
    )

    total_raw_text_parts = []
    for fpath in all_candidate_files[:300]:
        try:
            with open(fpath, 'r', encoding='utf-8', errors='ignore') as rf:
                total_raw_text_parts.append(rf.read())
        except Exception:
            pass

    selected_raw_text_parts = []
    file_entries: List[Dict] = []
    security_totals: Dict[str, int] = {}
    scanned_count = 0

    for fpath in selected_files:
        rel_path = os.path.relpath(fpath, target_path).replace('\\', '/')
        try:
            with open(fpath, 'r', encoding='utf-8', errors='ignore') as rf:
                raw_code = rf.read()
        except Exception:
            continue

        selected_raw_text_parts.append(raw_code)

        masked_code, sec_stats = apply_security_masking(raw_code)
        for k, v in sec_stats.items():
            security_totals[k] = security_totals.get(k, 0) + v

        diet_code = reduce_file_content(fpath, masked_code)
        if not diet_code.strip():
            continue

        ext_label = Path(fpath).suffix.replace('.', '')
        block_md = f"### 📄 `{rel_path}`\n```{ext_label}\n{diet_code}\n```"
        file_entries.append({
            "rel_path": rel_path,
            "raw_code": raw_code,
            "diet_code": diet_code,
            "block_md": block_md,
        })
        scanned_count += 1

    full_skeleton_map = "\n\n".join(e["block_md"] for e in file_entries)
    full_diet_tokens = estimate_tokens(full_skeleton_map)

    if smart_query_filter and user_question.strip():
        active_entries, matched_keywords = filter_blocks_by_question(file_entries, user_question, top_k=top_k)
    else:
        active_entries, matched_keywords = file_entries, []

    skeleton_map_text = "\n\n".join(e["block_md"] for e in active_entries)
    elapsed = time.time() - start_time

    core_raw_tokens = estimate_tokens("\n".join(selected_raw_text_parts))
    repo_raw_tokens = estimate_tokens("\n".join(total_raw_text_parts))
    diet_tokens = estimate_tokens(skeleton_map_text)

    base_tokens = core_raw_tokens if core_raw_tokens > 0 else 1
    reduction_rate = max(0.0, (base_tokens - diet_tokens) / base_tokens * 100)
    repo_reduction_rate = max(0.0, (repo_raw_tokens - diet_tokens) / (repo_raw_tokens or 1) * 100)

    return {
        "project_name": target_path.name,
        "target_path": str(target_path),
        "total_repo_files": len(all_candidate_files),
        "files_count": scanned_count,
        "active_files_count": len(active_entries),
        "matched_keywords": matched_keywords,
        "file_entries": file_entries,
        "repo_raw_tokens": repo_raw_tokens,
        "raw_tokens": core_raw_tokens,
        "full_diet_tokens": full_diet_tokens,
        "diet_tokens": diet_tokens,
        "reduction_rate": reduction_rate,
        "repo_reduction_rate": repo_reduction_rate,
        "security_stats": security_totals,
        "security_total_count": sum(security_totals.values()),
        "elapsed_sec": elapsed,
        "full_skeleton_map": full_skeleton_map,
        "skeleton_map": skeleton_map_text,
    }
