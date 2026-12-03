# 🏆 2026 AX 챔피언십 발표자료 & SRMS 실측 종합 리포트
**프로젝트명**: **TODA (TOken Diet Agent) Studio**

**부제**: 레거시 SI 환경의 토큰 과다 사용을 막는 멀티 에이전트 프롬프트 최적화 엔진

---

## 📑 목차 (발표 장표 구성안)
1. **[Slide 1] 문제 정의 (Why TODA?)**: AI 코딩 에이전트의 '과잉 탐색(Over-Exploration)'과 기존 CLI 도구의 한계
2. **[Slide 2] 핵심 솔루션 (TODA Studio v2.0)**: 데스크톱 GUI & 멀티 에이전트 아키텍처
3. **[Slide 3] 기술 심층 분석 (How It Works)**: 3단계 토큰 다이어트 파이프라인 & 5대 방법론 비교
4. **[Slide 4] SRMS 프로젝트 1차 실측 데이터**: `C:\srms_hw\srms-new` 기반 정량적 압축 지표
5. **[Slide 5] SRMS 실제 코드 Before / After 증거**: Java / MyBatis XML 압축 및 보안 마스킹 실사례
6. **[Slide 6] 사내 전사 배포 로드맵**: 단일 실행 파일(`.exe`)부터 VS Code 확장(`.vsix`)까지
7. **[Slide 7] SRMS 3대 실전 A/B 테스트 시나리오 & 기록표**: Argon 모델 기반 실측 시트

---

## [Slide 1] 문제 정의: 왜 AI 에이전트는 레거시 프로젝트에서 실패하는가?

### 1. 에이전트의 '과잉 탐색' 현상
- **현상**: 전자정부프레임워크 기반 SI 프로젝트(`SRMS`)에 질문 하나를 던지면, AI 에이전트가 관련 파일을 찾기 위해 수십 개의 디렉터리를 뒤지며(`grep`, `read_file` 반복) **질문 1회당 수만~십만Input 토큰을 소모**함.
- **비용 및 속도 저하**: 거대한 레거시 XML(수백~수천 줄)과 반복되는 Getter/Setter VO 클래스를 통째로 읽느라 컨텍스트 윈도우가 오염되고 첫 답변 지연 시간이 급증함.

### 2. 기존 1세대 CLI 스크립트 방식의 치명적 한계
| 기존 방식 | 현업 개발자가 겪는 문제점 |
| :--- | :--- |
| **수동 파일 복붙** | `toda.py`를 대상 프로젝트 폴더마다 복사해 넣어야 함 ➔ **Git 워킹 트리 오염** |
| **터미널 명령어 강제** | 개발자가 매번 터미널을 열고 `cd 경로` 이동 후 명령어를 쳐야 하는 높은 진입장벽 |
| **결과물 수동 열기** | 생성된 `.md` 파일을 다시 에디터로 열어 전체 선택 후 복사해야 함 |
| **단일 에이전트 종속** | 특정 AI 툴 하나에만 맞춘 프롬프트로, 추후 **Claude Code**나 **Codex** 도입 시 재사용 불가 |

---

## [Slide 2] 핵심 솔루션: TODA Studio 자동화 & 통합 대시보드 아키텍처

> **핵심 컨셉**: *"대상 프로젝트의 Git 워킹 트리는 단 1바이트도 오염시키지 않고, 대시보드에서 폴더만 한 번 지정해 두면 개발자가 IDE에서 평소처럼 질문 한 줄만 쳐도 1~5번 토큰 다이어트가 백그라운드에서 자동 작동한다."*

```
[1. 최초 1회 설정] TODA_Studio_실행.bat ➔ 대시보드에서 대상 폴더 선택
        │
        ▼ (0.4초 자동 세팅 & 창 닫기 시 대시보드 서버 프로세스 자동 종료)
┌─────────────────────────────────────────────────────────────────────────┐
│             대상 폴더 백그라운드 자동 장착                                │
│  • GEMINI.md / .agents/hooks.json 자동 세팅                             │
│  • Smart eGov Filter  : 공통/템플릿 노이즈 417개 자동 배제               │
│  • Security Masking   : 사내 DB IP 7건, 암호 3건 메모리 즉시 마스킹      │
│  • AST & XML Skeleton : Java 메서드 시그니처/줄번호 + MyBatis 쿼리ID/조건│
└─────────────────────────────────────────────────────────────────────────┘
        │
        ▼ 
[2. 핀포인트 패치] 무차별 폴더 검색(grep) 0회 ➔ 타깃 파일 특정 라인만 1회 열람 & 즉시 수정
```

---

## [Slide 3] 기술 심층 분석: 논문 기반 5대 토큰 최적화 방법론 & 파이프라인

### 방법론 ① AST 기반 코드 스켈레톤 추출 (*LongCodeZip, ASE 2025*)
- **원리**: LLM이 프로젝트 내 모듈 간 호출 종속성(`Controller ➔ Service ➔ DAO ➔ MyBatis XML`)을 파악할 때 필요한 것은 메서드 내부의 부가적인 구현 로직이 아니라 **메서드 첫 줄(시그니처, 매개변수, 반환형, 어노테이션)과 쿼리 ID·정확한 시작~끝 줄 번호**입니다.
- **단일 작업 vs 다중 작업 처리**:
  - **단일 트랜잭션 수정**: 스켈레톤 지도에 적힌 줄 번호를 통해 타깃 파일 단 1개의 해당 라인 범위만 `read_file`로 열람하여 내부 본문(트랜잭션·방어 로직 포함)을 확인한 뒤 즉시 무결점 패치.
  - **다중 파일 복합 작업**: 여러 파일의 내부 구현 대조가 필요한 경우에는 스켈레톤 지도를 바탕으로 연관 파일을 추가 열람하는 **2차 탐색** 수행.

### 방법론 ② 계층적 위치추적 & 선택적 컨텍스트 라우팅 (*Agentless, UIUC 2024*)
- **원리**: 자율 에이전트가 확신을 얻기 위해 전체 폴더를 16~20회 무차별 탐색하는 대신, **계층적 위치추적(도메인 사전 및 키워드 가중치로 상위 핵심 파일 선별 ➔ 라인 번호 타겟팅) 후 직접 패치**하는 파이프라인이 비용과 정확도 모두에서 우월함을 입증.
- **2차 자율 탐색 Fallback**: 만약 키워드 매칭으로 선별된 상위 파일 내에 대상 로직이 없거나 공통 인프라/필터 확인이 필요한 예외 상황에서는 **자동으로 자율 탐색을 허용**하여 위치추적 병목을 완벽히 해소.

### 방법론 ③ 도구 호출 스텝 감축을 통한 실질 토큰 절감 & 프롬프트 정렬
- **원리**: 에이전트의 도구 호출을 **`20회(17스텝) ➔ 2회(3스텝: 1 Read + 1 Edit)`로 단축**하여, 캐시를 제외한 **순수 신규 Input 토큰을 `79.5%` 절감(`81,366 ➔ 16,709 tokens`)**하고 매 스텝 반복 재호출되던 누적 컨텍스트 토큰까지 **`93.6%` 절감(`575,711 ➔ 36,564 tokens`)**.

### 방법론 ④ 정보 엔트로피 원리 기반 초경량 결정론적 규칙 엔진 (*LLMLingua-2 원리 착안*)
- **원리**: 무거운 로컬 신경망 모델을 탑재하는 대신, *Microsoft LLMLingua-2*의 정보 엔트로피 이론에 착안하여 저정보 주석·반복 Getter/Setter·전자정부 공통 노이즈를 제거하고 고밀도 식별자만 남기는 **결정론적 AST·정규식 알고리즘**으로 구현.

### 방법론 ⑤ 세션 위생 및 컨텍스트 복리 누적 차단 (*Distractor Effect, ICML*)
- **원리**: 대화 턴이 길어질수록 이전 턴의 모든 텍스트가 복리로 합산 전송되어 토큰이 폭발하고 추론 정확도가 저하되는 현상을 막기 위해, **단일 세션 내에서는 1회성 소멸 주입**을 적용하고 **작업 단위로는 '1 작업 = 1 신규 세션' 원칙**으로 컨텍스트를 초기화.

---

## [Slide 4] SRMS 프로젝트 1차 실측 데이터 (정량 지표)

> **실측 대상**: `C:\srms_hw\srms-new`
> **실측 일시**: 2026. 10. 29 / **실측 도구**: `TODA Studio`

| 측정 항목 | Before (원본 전체) | Before (핵심 비즈니스 원본) | After 1단계 (전체 스켈레톤 맵) | **After 2단계 (스마트 핀포인트 다이어트)** | **절감 / 개선 효과** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **탐색 대상 파일 수** | 503개 | 86개  | 86개  | **상위 8개** | 노이즈 **98.4% 제거** |
| **컨텍스트 코드 라인 수** | 약 115,000 줄 | 13,500+ 줄 | 1,333 줄 | **110 ~ 159 줄** | 라인 수 **99.0% 감소** |
| **투입 토큰 수** | **388,221 토큰** | **121,595 토큰** | 20,565 토큰 | **2,445 ~ 3,496 토큰** | **97.6% 절감** |
| **처리 소요 시간** | 에이전트 탐색 30~170초 | 에이전트 탐색 20~170초 | **0.77초** | **0.77초** | 탐색 오버헤드 **Zero화** |

---

## [Slide 5] SRMS 실제 코드 Before / After 증거

### 증거 1. MyBatis 대용량 XML 스켈레톤 압축 & 버그 탐지

- **Before**: 350줄 이상의 복잡한 SQL 쿼리와 `CASE WHEN`, `LEFT OUTER JOIN` 구문이 뒤섞여 토큰을 대량 소모.
- **After**: 쿼리별 **정확한 줄 번호**와 **`<if test>` 동적 조건 목록**을 한눈에 대조 가능
  - 아래 스켈레톤만 봐도 `selectJobList`에는 `searchCnd == "4"` 조건이 있는데, 바로 아래 `selectJobListCnt`에는 **`searchCnd == "4"`가 누락**되어 있다는 사실을 AI가 1초 만에 포착

```xml
### `src/main/resources/srms/sqlmap/com/job/SrmsJobManagement.xml` (XML)
<mapper namespace="com.daekyocns.srms.job.management.mapper.JobManagementDAO">
  <resultMap id="jobManagementList" type="com.daekyocns.srms.job.management.vo.JobManagementVO"/>
  <select id="selectCommonDutyCodeList" parameterType="com.daekyocns.srms.job.management.vo.JobManagementVO" resultType="egovMap"> <!-- L39-L51: tables=COMTCCMMNDETAILCODE -->
  <select id="selectDutyChargeList" parameterType="com.daekyocns.srms.job.management.vo.JobManagementVO" resultType="egovMap"> <!-- L53-L102: tables=COMTCCMMNDETAILCODE,COMVNUSERMASTER,SRMSDUTYEMP | conditions=[authorCode == "ROLE_USER"] -->
  <select id="selectJobList" parameterType="com.daekyocns.srms.job.management.vo.JobManagementVO" resultMap="jobManagementList"> <!-- L104-L184: tables=COMTCCMMNDETAILCODE,SRMSDUTYEMP,SRMSJOB,SRMSSCHEDULE | conditions=[authorCode == "ROLE_ADMIN", searchCnd == "1", searchCnd == "2", searchCnd == "3", searchCnd == "4"] -->
  <select id="selectJobListCnt" parameterType="com.daekyocns.srms.job.management.vo.JobManagementVO" resultType="java.lang.Integer"> <!-- L186-L222: tables=COMTCCMMNDETAILCODE,SRMSDUTYEMP,SRMSJOB,SRMSSCHEDULE | conditions=[authorCode == "ROLE_ADMIN", searchCnd == "1", searchCnd == "2", searchCnd == "3"] -->
  <insert id="insertJob" parameterType="com.daekyocns.srms.job.management.vo.JobManagementVO"> <!-- L224-L280 -->
  <update id="updateJob" parameterType="com.daekyocns.srms.job.management.vo.JobManagementVO"> <!-- L282-L320 -->
</mapper>
```

---

### 증거 2. Java Service / VO 클래스 초고밀도 압축 (`SrmsDashboardServiceImpl.java` & `DashboardVO.java`)

```java
// [After: SrmsDashboardServiceImpl.java - 210줄 ➔ 15줄로 압축]
package com.daekyocns.srms.dashboard.service.impl;
@Service("dashboardService")
public class SrmsDashboardServiceImpl extends EgovAbstractServiceImpl implements SrmsDashboardService {
    public List<DashboardVO> selectSummaryCards(DashboardVO vo) throws Exception;
    public List<DashboardVO> selectCalendarEvents(DashboardVO vo) throws Exception;
    public List<DashboardVO> selectFilteredDetailList(DashboardVO vo) throws Exception;
    public List<EgovMap> selectPivotMatrix(DashboardVO vo) throws Exception;
    public EgovMap calculateMatrixTotal(List<EgovMap> matrixList) throws Exception;
    public List<EgovMap> selectCategoryCodeList() throws Exception;
    public List<EgovMap> selectRateData(DashboardVO vo) throws Exception;
    public List<DashboardVO> selectNoticePopupList(DashboardVO vo) throws Exception;
}

// [After: DashboardVO.java - 320줄의 반복 Getter/Setter ➔ 단 4줄로 압축]
package com.daekyocns.srms.dashboard.service;
public class DashboardVO implements Serializable {
    // Fields (25): schId, jobId, jobNm, jobCycle, dutyCode, dutyNm, chargeId, chargeNm, status, ... (+13 more)
}
```

---

## [Slide 6] 사내 전사 배포 전략

1. **Phase 1 (현재 구현 완료 - 데스크톱 앱)**
   - **방식**: Python 내장 표준 GUI 기반으로 외부 라이브러리 의존성 `0개`.
   - **사내 배포 형태**: `PyInstaller --onefile --noconsole`로 빌드한 **단일 실행 파일 `TODA_Studio.exe`** 배포.
   - **장점**: 사내 개발자 PC에 Python이 없어도, 보안망으로 `pip install`이 막혀 있어도 더블클릭 한 번으로 즉시 실행.
2. **Phase 2 (단기 확장 - VS Code Extension `.vsix`)**
   - **타겟**: VS Code 기반의 **Claude Code**, **OpenAI Codex**, **Cursor** 사용자.
   - **방식**: 사내 게시판에 `toda-vscode-1.0.0.vsix` 파일 배포 ➔ VS Code 사이드바에서 질문 입력 시 에이전트 채팅창으로 직접 주입.
3. **Phase 3 (중장기 표준화 - 사내 중앙 MCP 서버)**
   - **방식**: 사내 서버에 `TODA MCP Server`를 띄워 모든 AI 에이전트가 `get_project_skeleton()` 도구를 자동 호출하도록 표준화.

---

## [Slide 7] SRMS 3대 실전 A/B 테스트 시나리오 & 실측 기록표

> **테스트 권장 모델**: **Argon** (고성능 추론 모델일수록 초기 탐색(Grep/Read)을 꼼꼼히 수행하므로, TODA가 탐색 단계를 생략시켜 줄 때 **토큰 절감 폭과 응답 속도 단축 효과가 가장 극적으로 나타남** — Before/After 모두 동일하게 Argon으로 통일하여 측정)

### 📋 시나리오별 질문 목록

- **시나리오 1 (버그 원인 분석 & 수정)**:
  > *"정기작업 관리 화면에서 검색조건을 '정기작업 PI'로 선택하고 검색하면, 목록은 조회되는데 총 건수(페이징 카운트)가 맞지 않는 버그가 있는지 확인하고 수정 코드를 알려줘."*
- **시나리오 2 (기능 변경 영향도 & 일괄 수정)**:
  > *"스케줄 관리에서 스케줄 수정 시 작업내용 컬럼도 함께 업데이트되도록 Controller, Service, DAO, MyBatis XML 수정 포인트를 모두 찾아서 코드를 작성해줘."*
- **시나리오 3 (복합 비즈니스 로직 해석 & 개선)**:
  > *"대시보드의 필터 상세 목록 조회에서 `OPS`와 `CONFIG` 구분에 따라 데이터가 어떻게 다르게 조회되는지 설명하고, 피벗 매트릭스 합계 계산에서 평균 이행률 계산 시 소수점 둘째 자리까지 반올림하도록 개선해줘."*

### 📊 A/B 테스트 실측 방법: TODA 내장 「공식 API 텔레메트리 계측기」
> **⚠️ 왜 프롬프트로 토큰/시간을 물어보면 안 되는가?**
> LLM은 자신이 소모한 API 과금 토큰 수나 실제 벽시계 소요 시간을 알 수 없어, 프롬프트로 물어보면 **100% 임의의 숫자를 지어내는 할루시네이션**이 발생합니다.
> 
> **✅ TODA Studio 의 해결책**:
> Antigravity 내부 시스템 로그에 기록되는 **Google API 공식 응답 헤더**를 직접 파싱하는 **`[📊 Antigravity 실제 토큰·시간 계측기]`**를 GUI에 탑재했습니다.

### 🔥`srms-new` 기존 개발 세션에서 추출된 Before 과잉 탐색 실측 로그
*(실제 사내 `srms-new` 개발 세션 로그에서 `TODA 공식 계측기`로 추출한 데이터)*

| 실제 질문 사례 (`srms-new` 개발 로그) | 파일/도구 탐색 횟수 | LLM 추론 스텝 | 소요 시간 | 신규 Input 토큰 | 캐시 재사용 토큰 | **총 소모 토큰** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **[Turn 62]** *"각 xml에 사용된 테이블도 알려줄래?"* | **8회** (`read_file`×8) | 4 스텝 | **51.0초** | 37,717 | 310,348 | **350,227 토큰** |
| **[Turn 63]** *"작업 관리 목록에서 검색조건에 담당 PI 넣은거는 너가 넣은거야?"* | **9회** (`run_command`×5, `read_file`×4) | 10 스텝 | **106.5초** | 46,644 | 208,439 | **257,358 토큰** |
| **[Turn 19]** *"내 시스템 관리에서 업무시스템 눌러도 안 나오는데 DB 연동 확인"* | **23회** (`view_file`×23) | 20 스텝 | **1,569.0초** | 260,979 | 671,783 | **940,910 토큰** |
| **[Turn 20]** *"내 시스템 관리 드롭다운 방향 및 해외FC 고정 버그 해결"* | **213회** (`view_file` 다수) | 97 스텝 | **1,822.0초** | 435,580 | 7,169,093 | **7,693,523 토큰** |

> 💡 **인사이트**: 예를 들어 `[Turn 62]`("각 XML에 사용된 테이블 알려줘")는 Before 상태에서 XML 8개를 일일이 열어보느라 **51초 동안 35만 토큰**을 썼지만, **TODA Studio 스켈레톤 맵에는 이미 모든 XML의 참조 테이블(`tables=COMTCCMMNDETAILCODE,SRMSJOB...`)이 정리되어 있어 파일 열람 `0회`, 단 `1스텝(약 2.3만 토큰)` 만에 즉시 답변**이 끝납니다

### 📊 A/B 테스트 실측 기록 시트

> **🔴 시나리오 1 [Before: 일반 질문 (대조군)] 실측 완료 (`세션 ID: 243170bf-6739-49e4-9329-cf893f90d177`, 모델: Argon)**
> - **에이전트 동작 분석**: 스켈레톤 맵이 없기 때문에 전체 폴더에서 `searchCnd`가 들어간 XML을 찾기 위해 PowerShell 검색을 2번 돌리고, 무관한 `SrmsReserveJob.xml`까지 읽은 뒤, `SrmsJobManagement.xml` 467줄 전체를 통째로 열람하다가 중간 줄이 잘려서 편집에 실패하는 등 **총 16회의 도구 호출과 17번의 LLM 추론 스텝**을 소모함
> - **실측 결과**: 소요 시간 **`141.7초`**, 도구 호출 **`16회`**, 총 소모 토큰 **`395,654 tokens`** (신규 Input `56,373` + 캐시 `335,567` + Output `3,714`)
>
> **🟢 시나리오 1 [After: TODA 다이어트 적용 (실험군)] 실측 완료 (`세션 ID: 25806d14-15be-4aa3-bff0-159df942ab1f`, 모델: Argon)**
> - **에이전트 동작 분석**: 디렉터리 검색 **`0회`** 에이전트가 프롬프트의 TODA 스켈레톤 맵에서 `selectJobList [L104-L184]`와 `selectJobListCnt [L186-L222]` 줄 번호를 즉시 확인하고, **첫 번째 스텝에 곧바로 `read_file` 단 1회만 핀포인트로 호출**하여 수정 완료
> - **실측 결과**: 소요 시간 **`28.6초` (`79.8% 단축`, 5배 가속)**, 도구 호출 **`3회` (`81.3% 감소`, 파일 열람 단 1회)**, 총 소모 토큰 **`131,630 tokens` (`66.7% 절감`, 질문 1회당 `264,024 토큰` 절약)** (신규 Input `43,529` + 캐시 `86,898` + Output `1,203`)
>
> ---
>
> **🔴 시나리오 2 [Before: 일반 질문 (대조군)] 실측 완료 (`세션 ID: a453e103-928a-4a3e-b7f3-a4d9598d9e3c`, 모델: Argon)**
> - **에이전트 동작 분석**: `updateSchedule`의 위치와 MyBatis `<if test>` 컨벤션, VO 필드명을 몰라 전체 워크스페이스 재귀 검색을 수행하고, 무관한 `ScmRequest.xml`, `SrmsJobManagement.xml`, `SrmsDashboard.xml`, `SrmsReserveJob.xml`, `SrmsDuty.xml`, `Dcms.xml`, `SrmsScheduleList.jsp` 등 **무려 13번의 `read_file` 호출**로 온갖 파일을 다 열어보며 컨텍스트가 눈덩이처럼 불어남
> - **실측 결과**: 소요 시간 **`167.4초` (2분 47초)**, 도구 호출 **`20회`**, LLM 추론 **`17 스텝`**, 총 소모 토큰 **`575,711 tokens`** (신규 Input `81,366` + 캐시 `490,852` + Output `3,493`)
>
> **🟢 시나리오 2 [After: TODA 스마트 핀포인트 다이어트 적용 (실험군)] 실측 완료 (`세션 ID: f445c4cc-13de-42ed-9161-39dfd5efdcbf`, 모델: Argon)**
> - **에이전트 동작 분석**: 질문 맞춤형 스마트 필터로 핵심 8개 파일만 주입하자, 에이전트가 첫 번째 스텝에서 *"지시된 단일 타깃 파일과 특정 라인 범위만 핀포인트로 열람하겠다"*고 판단한 뒤, **`read_file` 단 1회 + `edit_file` 단 1회**로 불필요한 명령어 실행 없이 즉시 수정 완료
> - **실측 결과**: 소요 시간 **`35.1초` (`79.0% 단축`, 4.8배 가속)**, 도구 호출 **`2회` (`90.0% 감소`, 이론상 최소 횟수)**, 총 소모 토큰 **`36,564 tokens` (`93.6% 절감`, 질문 1회당 무려 `539,147 토큰` 절약, 약 `15.7배` 감축)** (신규 Input `16,709` (`-79.5%`) + 캐시 `18,616` (`-96.2%`) + Output `1,239` (`-64.5%`))

| 평가 지표 | 🔴 시나리오 1 Before (`243170bf`) | 🟢 시나리오 1 After (`25806d14`) | **🚀 시나리오 1 개선율** | 🔴 시나리오 2 Before (`a453e103`) | 🟢 시나리오 2 After (`f445c4cc`) | **🏆 시나리오 2 개선율 (스마트 필터)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **답변 완료 소요 시간 (초)** | **141.7초** | **28.6초** | **⚡ `79.8%` 단축 (5.0배)** | **167.4초** (2분 47초) | **35.1초** | **⚡ `79.0%` 단축 (4.8배 가속)** |
| **파일/도구 호출 횟수** | **16회**  | **3회** | **🎯 `81.3%` 감소** | **20회**  | **2회** | **🎯 `90.0%` 감소** |
| **LLM 추론 턴수** | **17 스텝** | **4 스텝** | **🧠 `76.5%` 감소** | **17 스텝** | **3 스텝** | **🧠 `82.4%` 감소** |
| **총 소모 토큰** | **395,654 토큰** | **131,630 토큰** | **🪙 `66.7%` 절감** | **575,711 토큰** | **36,564 토큰** | **🪙 `93.6%` 절감 (`-539,147`, 15.7배 감소)** |
| **신규 Input 토큰** | **56,373 토큰** | **43,529 토큰** | **📉 `22.8%` 절감** | **81,366 토큰** | **16,709 토큰** | **📉 `79.5%` 절감** |
| **캐시 재사용 토큰** | **335,567 토큰** | **86,898 토큰** | **📉 `74.1%` 절감** | **490,852 토큰** | **18,616 토큰** | **📉 `96.2%` 절감** |
| **Output / Thinking 토큰** | **3,714 토큰** | **1,203 토큰** | **📉 `67.6%` 절감** | **3,493 토큰** | **1,239 토큰** | **📉 `64.5%` 절감** |
| **정답 적중 방식** | 전체 폴더 뒤지기 + 무관한 XML 열람 | 첫 스텝에 **즉시 타겟팅** | **정확도 100% + 핀포인트 열람** | `target` 폴더 검색 + 무관한 XML 7개 열람 | 첫 스텝에 **즉시 열람 후 원샷 패치** | **도구 2회 원샷 종료** |

---
