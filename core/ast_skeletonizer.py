#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
[Module 3] core/ast_skeletonizer.py
역할: Java, MyBatis XML, SQL, Python 소스코드에서 내부 부가 구현을 생략하고
      클래스/메서드 시그니처, 쿼리 ID, 동적 조건(<if test>), 원본 줄 번호(L시작-L끝)만 추출하는 모듈
      (단일 책임 원칙: AST & Syntax Skeletonization, LongCodeZip 2025 기반)
"""

import ast
import re
from pathlib import Path


def clean_whitespace_and_comments(text: str, style: str = 'hash') -> str:
    """기타 설정/프로퍼티 파일 주석 제거 및 공백 축소"""
    if style == 'hash':
        text = re.sub(r'^\s*#.*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'\n\s*\n', '\n', text)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return "\n".join(lines[:40])


def extract_python_skeleton(code: str) -> str:
    """Python AST를 분석하여 클래스, 함수 시그니처, Docstring 첫 줄만 추출"""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return clean_whitespace_and_comments(code, style='hash')

    skeleton_lines = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            doc = ast.get_docstring(node)
            skeleton_lines.append(f"class {node.name}:")
            if doc:
                skeleton_lines.append(f'    """{doc.strip().splitlines()[0]}"""')
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    fn_doc = ast.get_docstring(item)
                    args = [a.arg for a in item.args.args]
                    prefix = "async def" if isinstance(item, ast.AsyncFunctionDef) else "def"
                    skeleton_lines.append(f"    {prefix} {item.name}({', '.join(args)}): ...")
                    if fn_doc:
                        skeleton_lines.append(f'        # {fn_doc.strip().splitlines()[0]}')
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(node)
            args = [a.arg for a in node.args.args]
            prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
            skeleton_lines.append(f"{prefix} {node.name}({', '.join(args)}): ...")
            if doc:
                skeleton_lines.append(f'    # {doc.strip().splitlines()[0]}')

    return "\n".join(skeleton_lines) if skeleton_lines else clean_whitespace_and_comments(code, style='hash')


def extract_java_skeleton(code: str, file_path: str = "") -> str:
    """
    Java / Spring / eGovFramework 클래스 스켈레톤 추출:
    - import 문 및 주석 완전 제거
    - VO/DTO/Entity 파일은 핵심 멤버 변수만 한 줄 요약 (반복적인 getter/setter 제거)
    - Controller/Service/DAO는 어노테이션(@Service, @RequestMapping 등) 및 메서드 시그니처 + 원본 라인번호(// L시작) 보존
    """
    raw_lines = code.splitlines()
    is_vo = any(tag in file_path for tag in ['VO.java', 'Entity.java', 'Id.java', '/vo/', '\\vo\\', '/domain/', '\\domain\\'])

    result = []
    fields = []
    in_block_comment = False
    is_interface = False

    for idx, raw_line in enumerate(raw_lines):
        line_no = idx + 1
        line = raw_line.strip()
        if not line:
            continue
        if in_block_comment:
            if '*/' in line:
                in_block_comment = False
            continue
        if line.startswith('/*'):
            if '*/' not in line:
                in_block_comment = True
            continue
        if line.startswith('//') or line.startswith('*'):
            continue
        line = re.sub(r'//.*$', '', line).strip()
        if not line or line.startswith('import ') or line.startswith('package '):
            continue

        if line.startswith('@'):
            if any(k in line for k in ['@Service', '@Controller', '@RestController', '@Mapper', '@Repository', '@RequestMapping', '@GetMapping', '@PostMapping', '@Entity', '@Table']):
                result.append(line)
            continue
        if re.match(r'^(?:public\s+|protected\s+|private\s+|abstract\s+|final\s+)*(?:class|interface|enum)\s+\w+', line):
            if 'interface ' in line:
                is_interface = True
            header = re.sub(r'\s*\{.*$', '', line)
            result.append(f"{header} {{ // L{line_no}")
            continue
        if line.startswith(('private ', 'protected ', 'public ')) and line.endswith(';') and '(' not in line and '=' not in line:
            fields.append(line.strip())
            continue
        if re.match(r'^(?:public|protected)\s+[\w<>\[\],\s]+\s+\w+\s*\(', line):
            if is_vo and re.search(r'\b(get|set|is|toString|hashCode|equals)[A-Z]?\w*\s*\(', line):
                continue
            sig = re.sub(r'\s*\{.*$', '', line).strip()
            sig = re.sub(r'@(?:ModelAttribute|RequestParam|RequestBody|PathVariable)(?:\([^)]*\))?\s*', '', sig)
            if not sig.endswith(';'):
                sig += f" {{ ... }} // L{line_no}"
            else:
                sig += f" // L{line_no}"
            result.append("  " + sig)
        elif is_interface and '(' in line and line.endswith(';'):
            result.append(f"  {line} // L{line_no}")

    if is_vo and fields:
        field_names = [f.split()[-1].rstrip(';') for f in fields[:20]]
        extra = f" 외 {len(fields) - 20}개" if len(fields) > 20 else ""
        result.append(f"  // VO Fields ({len(fields)}개): {', '.join(field_names)}{extra}")
    elif fields:
        for f in fields[:6]:
            result.append("  " + f)

    result.append("}")
    return "\n".join(result)


def extract_xml_skeleton(code: str, file_path: str = "") -> str:
    """
    MyBatis SQL Mapper XML 및 Spring Context XML 전용 골조 추출기:
    - <mapper namespace="..."> 와 각 <select|insert|update|delete id="..." line="L..."> 추출
    - 쿼리 내부의 주요 대상 테이블(FROM/JOIN/INTO/UPDATE) 및 핵심 동적 조건(<if test="...">) 요약
    """
    out = []

    ns_match = re.search(r'<mapper\s+namespace=["\']([^"\']+)["\']', code)
    if ns_match:
        out.append(f'<mapper namespace="{ns_match.group(1)}">')
        pattern = re.compile(
            r'<(select|insert|update|delete)\s+([^>]+)>(.*?)</\1>',
            re.DOTALL | re.IGNORECASE
        )
        for m in pattern.finditer(code):
            tag = m.group(1).lower()
            attrs = " ".join(m.group(2).split())
            body = m.group(3)
            start_line = code[:m.start()].count('\n') + 1
            end_line = code[:m.end()].count('\n') + 1

            tables = sorted(set(re.findall(
                r'\b(?:FROM|JOIN|INTO|UPDATE)\s+([A-Za-z0-9_.]+)',
                body,
                flags=re.IGNORECASE
            )))
            if_tests = re.findall(r'<if\s+test=["\']([^"\']+)["\']', body)

            summary_parts = []
            if tables:
                summary_parts.append(f"tables={','.join(tables[:5])}")
            if if_tests:
                cond_preview = "; ".join(if_tests[:6])
                if len(if_tests) > 6:
                    cond_preview += f" (+{len(if_tests)-6} more)"
                summary_parts.append(f"conditions=[{cond_preview}]")

            meta_comment = f" <!-- L{start_line}-L{end_line}: {' | '.join(summary_parts)} -->" if summary_parts else f" <!-- L{start_line}-L{end_line} -->"
            out.append(f"  <{tag} {attrs}>{meta_comment}")
        out.append("</mapper>")
        return "\n".join(out)

    cleaned = re.sub(r'<!--.*?-->', '', code, flags=re.DOTALL)
    for line in cleaned.splitlines():
        s = line.strip()
        if any(s.startswith(t) for t in ['<bean ', '<alias ', '<property ', '<context:', '<mvc:']):
            out.append(s)
    if out:
        return "\n".join(out[:35])

    return "\n".join([l.strip() for l in cleaned.splitlines() if l.strip()][:30])


def extract_sql_skeleton(code: str) -> str:
    """
    SQL 및 PL/SQL 프로시저에서 주석/더미 INSERT 덤프를 제거하고
    핵심 CREATE TABLE / PROCEDURE / FUNCTION 시그니처 및 주요 DML 골조만 압축
    """
    cleaned = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
    cleaned = re.sub(r'--.*$', '', cleaned, flags=re.MULTILINE)
    lines = [l.strip() for l in cleaned.splitlines() if l.strip()]

    insert_lines = [l for l in lines if l.upper().startswith('INSERT INTO')]
    if len(insert_lines) > 15:
        tables = sorted(set(re.findall(r'(?i)INSERT\s+INTO\s+([A-Za-z0-9_.]+)', "\n".join(insert_lines))))
        other_lines = [l for l in lines if not l.upper().startswith('INSERT INTO')][:25]
        summary = f"-- [대량 초기 데이터 INSERT 문 {len(insert_lines)}건 생략 (대상 테이블: {', '.join(tables[:8])})]"
        return "\n".join(other_lines + [summary])

    if len(lines) > 60:
        key_lines = [
            l for l in lines
            if any(kw in l.upper() for kw in ['CREATE ', 'ALTER ', 'PROCEDURE ', 'FUNCTION ', 'BEGIN', 'END;', 'SELECT ', 'UPDATE ', 'DELETE ', 'MERGE '])
        ]
        return "\n".join(key_lines[:50])
    return "\n".join(lines)


def reduce_file_content(file_path: str, content: str) -> str:
    """파일 확장자별 최적화 리듀서 매핑"""
    ext = Path(file_path).suffix.lower()

    if ext == '.py':
        return extract_python_skeleton(content)
    elif ext == '.java':
        return extract_java_skeleton(content, file_path)
    elif ext == '.xml':
        return extract_xml_skeleton(content, file_path)
    elif ext in ['.sql', '.pls', '.pkb', '.pks']:
        return extract_sql_skeleton(content)
    elif ext in ['.ts', '.js', '.cs', '.go']:
        return extract_java_skeleton(content, file_path)
    elif ext in ['.properties', '.yml', '.yaml']:
        return clean_whitespace_and_comments(content, style='hash')
    else:
        lines = [l for l in content.splitlines() if l.strip()]
        if len(lines) > 35:
            return "\n".join(lines[:35]) + "\n... (생략)"
        return "\n".join(lines)


def estimate_tokens(text: str) -> int:
    """LLM 토크나이저 평균 코드 토큰 비율 추정 (영문/코드 3.5자당 1토큰, 한글 1.5자당 1토큰)"""
    if not text:
        return 0
    korean_chars = len(re.findall(r'[가-힣]', text))
    other_chars = len(text) - korean_chars
    return int((korean_chars / 1.5) + (other_chars / 3.5))
