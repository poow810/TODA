# 🏗️ TODA (Token Diet Agent) 시스템 구성도 및 아키텍처 명세서

> **문서 목적**: 2026 대교씨엔에스 AX Champion 공모전 출품작 **TODA**의 단일 책임 원칙(SRP) 기반 모듈 아키텍처와 데이터 흐름도 정의

---

## 1. 전체 시스템 구성도 (System Architecture Diagram)

```mermaid
flowchart TB
    subgraph Presentation["1. Presentation & Control Layer (무자각 인터페이스)"]
        BAT["🚀 TODA_Studio_실행.bat<br/>(원클릭 실행기)"]
        DASH["🖥️ toda_dashboard.py<br/>(TODA Studio 대시보드 서버 & UI)"]
        CLI["🐍 toda.py<br/>(CLI & Hook 통합 진입점 Facade)"]
    end

    subgraph CoreEngine["2. TODA Core Engine Layer (core/ — 1파일 1책임 SRP 6대 모듈)"]
        direction LR
        M1["① noise_filter.py<br/>전자정부 공통 노이즈(417개)<br/>및 빌드 폴더 배제"]
        M2["② security_masker.py<br/>환경설정 파일 접속 정보<br/>예방적 정규식 마스킹"]
        M3["③ ast_skeletonizer.py<br/>Java · MyBatis XML · SQL<br/>시그니처 & 줄번호(L시작-L끝) 추출"]
        M4["④ callchain_router.py<br/>한글 주석 인덱싱 + BM25 IDF<br/>+ Controller~XML 호출 사슬 묶기"]
        M5["⑤ agent_installer.py<br/>GEMINI.md · CLAUDE.md · Hook 장착<br/>및 .git/info/exclude 격리"]
        M6["⑥ telemetry_analyzer.py<br/>transcript.jsonl 파싱 및<br/>Before/After 토큰·속도 계측"]

        M1 --> M2 --> M3 --> M4 --> M5
    end

    subgraph AgentEnv["3. Multi-AI Agent Execution Layer"]
        AG["🤖 Antigravity / Claude Code / Codex<br/>• 1차: 요약 인덱스에서 타깃 파일 및 줄 번호(L65-L105) 즉시 확인<br/>• 2차: 지정된 라인만 핀포인트 열람(1 Read + 1 Edit)<br/>• 예외: 미포함 복합 이슈 시 2차 자율 탐색(Fallback) 허용"]
    end

    subgraph TargetRepo["4. 사내 레거시 프로젝트 & 텔레메트리"]
        REPO["📂 사내 프로젝트 (예: SRMS 1,115개 파일)<br/>• git status 오염 0% (.git/info/exclude)"]
        LOG["📊 transcript.jsonl 시스템 로그<br/>• 실제 API 과금 토큰 및 소요 시간 기록"]
    end

    BAT --> DASH
    DASH --> CLI
    CLI --> M1
    REPO --> M1
    M5 --> AG
    AG --> REPO
    AG --> LOG
    LOG --> M6
    M6 --> DASH
```

---

## 2. 코어 엔진 6대 모듈 역할 정의 (Single Responsibility Principle)

| 순번 | 모듈 파일명 (`core/`) | 담당 책임 (SRP) | 핵심 알고리즘 및 구현 기술 |
| :---: | :--- | :--- | :--- |
| **①** | `core/noise_filter.py` | **정적 노이즈 필터링** | • `egovframework/com`, `rte`, `target` 등 공통 보일러플레이트 417개 자동 배제<br>• 비즈니스 도메인(`daekyocns`, `sqlmap`) 우선 정렬 스캐닝 |
| **②** | `core/security_masker.py` | **환경설정 보호 가드레일** | • `globals.properties`, `context-datasource.xml` 내 접속 설정값(IP, 시크릿 등)을 로컬 메모리 상에서 `[MASKED_IP]`, `[MASKED_SECRET]`으로 예방적 치환 |
| **③** | `core/ast_skeletonizer.py` | **AST & 쿼리 스켈레톤 추출** | • *LongCodeZip (2025)* 기반 코드 골조 압축<br>• Java 클래스·메서드 시그니처 + 원본 라인 번호(`// L142`) 추출<br>• MyBatis XML `<select\|update>` ID + 라인 범위(`L70-L93`) + `<if test>` 조건 추출 |
| **④** | `core/callchain_router.py` | **호출 사슬 라우팅** | • *Agentless (2024)* 기반 계층적 위치 추적<br>• 영문 식별자 + 한글 주석 명사 인덱싱 + BM25 IDF 희소 가중치 산출<br>• `Controller ↔ ServiceImpl ↔ DAO ↔ XML` 도메인 호출 사슬 자동 결합 |
| **⑤** | `core/agent_installer.py` | **무자각 에이전트 연동** | • `GEMINI.md` / `CLAUDE.md` 백그라운드 룰 및 `.agents/hooks.json`(`PreInvocation`) 자동 장착<br>• 1회성 소멸 컨텍스트(`ephemeralMessage`) 주입 및 `.git/info/exclude` Git 격리 |
| **⑥** | `core/telemetry_analyzer.py` | **공식 텔레메트리 계측** | • Antigravity 내부 `transcript.jsonl` 로그 직접 파싱<br>• Turn별 신규 Input 토큰, 캐시 적중 토큰, 도구 호출 횟수, 소요 시간(초) 정밀 산출 |

---

## 3. 실행 시퀀스 흐름도 (Data & Execution Sequence)

```mermaid
sequenceDiagram
    autonumber
    actor Dev as 👨‍💻 개발자
    participant Studio as 🖥️ TODA Studio (toda_dashboard.py)
    participant Core as ⚙️ TODA Core (core/ 6대 모듈)
    participant Agent as 🤖 AI Agent (Antigravity / Claude)
    participant Repo as 📂 사내 프로젝트 (SRMS)

    Note over Dev,Repo: [최초 1회] 프로젝트 폴더 원클릭 지정
    Dev->>Studio: 프로젝트 폴더 선택 (예: C:\srms_hw\srms-new)
    Studio->>Core: scan_project_files() & apply_security_masking()
    Core->>Core: extract_java/xml_skeleton() (라인 번호 추출)
    Core->>Repo: GEMINI.md + CLAUDE.md + .agents/hooks.json 자동 장착 (.git/info/exclude 격리)
    Studio-->>Dev: 장착 완료 표시 (창 닫기 시 백그라운드 서버 자동 종료)

    Note over Dev,Repo: [평소 개발 시] 복붙 없이 자연어 질문 1줄 입력
    Dev->>Agent: "일정 수정(updateSchedule) 시 schText도 함께 업데이트되게 고쳐줘"
    Agent->>Core: PreInvocation 훅 호출 (질문 키워드 전달)
    Core->>Core: filter_blocks_by_question() (BM25 + 호출 사슬 Top 8 선별)
    Core-->>Agent: 타깃 파일 경로 & 정확한 줄 번호(L70-L93) 1회성 주입(ephemeralMessage)
    Agent->>Repo: 1. read_file (SrmsScheduleManagement.xml L65-L105 핀포인트 열람)
    Agent->>Repo: 2. edit_file (updateSchedule 쿼리 즉시 패치)
    Agent-->>Dev: 35.1초 만에 수정 완료 (총 36,564 tokens, 93.6% 절감!)
```

---

## 4. 디렉터리 구조 (Repository Structure)

```text
TODA/
├── README.md                          # 프로젝트 개요, 아키텍처, 실행 가이드 및 실측 리포트 요약
├── TODA_Studio_실행.bat               # 원클릭 대시보드 실행기
├── toda.py                            # CLI & PreInvocation 훅 통합 진입점 (Facade)
├── toda_dashboard.py                  # TODA Studio 웹 대시보드 서버 & UI
├── core/                              # 단일 책임 원칙(SRP) 기반 6대 코어 엔진 패키지
│   ├── __init__.py
│   ├── noise_filter.py                # [1] 프레임워크 공통 노이즈 필터링
│   ├── security_masker.py             # [2] 환경설정 접속 정보 예방적 마스킹
│   ├── ast_skeletonizer.py            # [3] Java/XML/SQL/Python 스켈레톤 및 줄 번호 추출
│   ├── callchain_router.py            # [4] 한글 주석 인덱싱 & BM25 호출 사슬 라우터
│   ├── agent_installer.py             # [5] GEMINI.md/CLAUDE.md/Hook 장착 및 Git 격리
│   └── telemetry_analyzer.py          # [6] transcript.jsonl 공식 토큰·시간 계측기
├── docs/                              # 공모전 출품 문서 및 아키텍처 자료
│   ├── SYSTEM_ARCHITECTURE.md         # 시스템 구성도 및 아키텍처 명세서 (본 문서)
│   ├── TODA_2026_AX_Champion_출품신청서_Confluence등록용.md
│   └── TODA_AX챔피언십_발표자료_및_SRMS실측리포트.md
└── assets/                            # 문서 첨부용 이미지 리소스
```
