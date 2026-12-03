# 🥗 TODA (Token Diet Agent)

> **자율형 AI 코딩 에이전트(Antigravity, Claude Code, Codex)의 무차별 파일 탐색을 차단하여 토큰 소모량을 최대 93.6% 절감하고 응답 속도를 4.8배 가속하는 무자각(Zero-Friction) 컨텍스트 최적화 솔루션**
>
> **2026 대교씨엔에스 AX Champion 공모전 출품작** | 비즈니스플랫폼팀 박하운

---

## 📌 1. 해결하려는 문제 (Why TODA?)

자율형 AI 에이전트는 프로젝트 아키텍처를 사전 인지하지 못하므로, 단 3줄짜리 쿼리 수정 질문에도 **전체 폴더 재귀 검색(`grep`)과 기능과 무관한 파일 열람을 15~20회 이상 연쇄 실행**합니다.
이로 인해 질문 1건당 수십만 토큰이 복리로 누적 소모되어 **주간 토큰 쿼터가 주중에 조기 고갈(주 2~3일 AI 사용 불가)**되는 문제를 해결합니다.

### 📊 사내 `SRMS` 프로젝트 공식 로그(`transcript.jsonl`) A/B 실측 결과

| 실측 지표 | 🔴 Before (TODA 미적용) | 🟢 After (TODA 적용) | 🚀 개선 효과 |
| :--- | :---: | :---: | :---: |
| **파일/도구 호출 횟수** | 20 회 (무관한 XML 6개 연쇄 열람) | **2 회 (`1 Read + 1 Edit`)** | **도구 탐색 90.0% 감소** |
| **응답 소요 시간** | 167.4 초 | **35.1 초** | **4.8배 가속 (79.0% 단축)** |
| **신규 Input 토큰** | 81,366 tokens | **16,709 tokens** | **79.5% 절감 (4.9배 감축)** |
| **총 과금 토큰 합계** | 575,711 tokens | **36,564 tokens** | **93.6% 절감 (15.7배 감축)** |

---

## 🏗️ 2. 시스템 아키텍처 및 모듈 구조 (`core/` 6대 SRP 모듈)

TODA는 외부 패키지 설치가 필요 없는 **100% Python 표준 라이브러리**로 구현되었으며, 단일 책임 원칙(SRP)에 따라 6개의 코어 모듈로 설계되어 있습니다.

```mermaid
flowchart LR
    subgraph Input["1. 입력 계층"]
        D["🖥️ TODA Studio<br/>(최초 1회 폴더 지정)"]
        U["👨‍💻 개발자 질문<br/>(평소와 동일)"]
    end

    subgraph Core["2. TODA Core Engine (core/ 6대 모듈)"]
        direction TB
        M1["① noise_filter.py<br/>공통 노이즈 417개 배제"] --> M2["② security_masker.py<br/>환경설정 접속정보 마스킹"]
        M2 --> M3["③ ast_skeletonizer.py<br/>시그니처 & 줄번호(L시작-L끝) 추출"]
        M3 --> M4["④ callchain_router.py<br/>BM25 & Controller~XML 사슬 묶기"]
        M4 --> M5["⑤ agent_installer.py<br/>GEMINI.md · CLAUDE.md · Hook 주입"]
    end

    subgraph Agent["3. AI 에이전트 핀포인트 실행"]
        A["🤖 Antigravity / Claude Code<br/>타깃 파일 지정 라인만 즉시 Read & Edit"]
    end

    subgraph Metric["4. 텔레메트리 실측"]
        M6["⑥ telemetry_analyzer.py<br/>transcript.jsonl 파싱 · 절감률 시각화"]
    end

    D --> M1
    U --> M4
    M5 --> A
    A --> M6
    M6 --> D
```

### 📂 프로젝트 폴더 구조

```text
TODA/
├── README.md                          # 프로젝트 소개 및 아키텍처 가이드
├── TODA_Studio_실행.bat               # 🚀 원클릭 대시보드 실행기
├── toda.py                            # CLI & PreInvocation 훅 통합 진입점 (Facade)
├── toda_dashboard.py                  # TODA Studio 웹 대시보드 서버 & UI
├── core/                              # ⚙️ 단일 책임 원칙(SRP) 기반 6대 코어 엔진 패키지
│   ├── __init__.py
│   ├── noise_filter.py                # [1] 전자정부프레임워크 공통 노이즈(417개) 및 빌드 산출물 배제
│   ├── security_masker.py             # [2] 환경설정 파일 접속 정보 예방적 정규식 마스킹
│   ├── ast_skeletonizer.py            # [3] Java · MyBatis XML · SQL · Python 시그니처 및 줄 번호 추출
│   ├── callchain_router.py            # [4] 한글 주석 인덱싱 + BM25 IDF + Controller~XML 호출 사슬 라우터
│   ├── agent_installer.py             # [5] GEMINI.md · CLAUDE.md · Hook 자동 장착 및 .git/info/exclude 격리
│   └── telemetry_analyzer.py          # [6] transcript.jsonl 시스템 로그 파싱 및 Before/After 토큰 계측
├── docs/                              # 📄 공모전 출품 문서 및 아키텍처 명세서
│   ├── SYSTEM_ARCHITECTURE.md         # 상세 시스템 구성도 및 시퀀스 다이어그램
│   ├── TODA_2026_AX_Champion_출품신청서_Confluence등록용.md
│   └── TODA_AX챔피언십_발표자료_및_SRMS실측리포트.md
└── assets/                            # 🖼️ 이미지 리소스
```

---

## 🚀 3. 실행 및 사용 방법 (Quick Start)

### 방법 1: `TODA Studio` 대시보드 실행 (권장)
1. **`TODA_Studio_실행.bat`** 파일을 더블클릭합니다.
2. 대시보드 우측 상단의 **`[폴더 지정 · 변경]`** 버튼을 눌러 작업할 사내 프로젝트 폴더를 선택합니다.
   - 선택 즉시 해당 프로젝트에 `GEMINI.md`, `CLAUDE.md`, `.agents/hooks.json`이 자동 세팅됩니다.
   - `.git/info/exclude`에 자동 등록되어 **`git status`를 전혀 오염시키지 않습니다.**
3. 대시보드 창을 닫고(백그라운드 서버 자동 종료), IDE(Antigravity / VS Code)에서 **평소처럼 질문만 입력**하면 자동으로 토큰 다이어트가 적용됩니다.

### 방법 2: 터미널 CLI 실행
```powershell
# 대시보드 실행
py toda.py

# 특정 프로젝트 폴더에 무자각 자동 후킹 ON / OFF
py toda.py hook on "C:\srms_hw\srms-new"
py toda.py hook off "C:\srms_hw\srms-new"
```

---

## 📚 4. 관련 문서
- [📐 상세 시스템 구성도 및 아키텍처 명세서 (`docs/SYSTEM_ARCHITECTURE.md`)](docs/SYSTEM_ARCHITECTURE.md)
- [📄 2026 AX Champion 공모전 출품 신청서 (`docs/TODA_2026_AX_Champion_출품신청서_Confluence등록용.md`)](docs/TODA_2026_AX_Champion_출품신청서_Confluence등록용.md)
- [📊 SRMS 공식 텔레메트리 실측 리포트 (`docs/TODA_AX챔피언십_발표자료_및_SRMS실측리포트.md`)](docs/TODA_AX챔피언십_발표자료_및_SRMS실측리포트.md)
