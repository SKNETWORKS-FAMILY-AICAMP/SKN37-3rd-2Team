# **SKN37-3rd-2Team**

> SK네트웍스 Family AI 캠프 37기 · LLM 연동 질의응답 시스템 단위 프로젝트<br>
> 개발기간: 2026.12.10-11 (단위 프로젝트)

<br>

---

# 📚 Contents

1. [팀 소개](#1-팀-소개)
2. [프로젝트 개요](#2-project-overview)
3. [기술 스택 및 사용 모델](#3-technology-stack--models)
4. [시스템 아키텍처 및 플로우차트](#4-시스템-아키텍처-및-플로우차트)
5. [데이터 수집 및 전처리](#5-데이터-수집-및-전처리)
6. [RAG 파이프라인 및 환각 방어 설계](#6-rag-파이프라인-및-환각-방어-설계)
7. [테스트 및 결과](#7-테스트-및-결과)
8. [챗봇 시연 (Streamlit)](#8-챗봇-시연-streamlit)
9. [향후 서비스 방향](#9-향후-서비스-방향)
10. [결론](#10-결론)

<br>

---

# 1. 팀 소개

#### 프로젝트명: OOTD Helper
#### 한 줄 소개: 구매 전 사이즈·코디 추천부터 구매 후 세탁·교환·환불까지!! 패션 RAG 챗봇

<br>

<table align="center" width="100%">
  <tr>
    <td align="center"><b>@서민석</b></td>
    <td align="center"><b>@권승현</b></td>
    <td align="center"><b>@문진호</b></td>
    <td align="center"><b>@한세현</b></td>
  </tr>
  <tr>
    <td align="center">데이터 전처리 및 환각 검사</td>
    <td align="center">챗봇 제작</td>
    <td align="center">스트림릿 UI/UX 구성</td>
    <td align="center">README 제작 및 필수 산출물 작성</td>
  </tr>
</table>

<br>

---

# 2. Project Overview

### ✅ 프로젝트 소개
본 프로젝트에서는 **LangGraph와 벡터 데이터베이스(Qdrant)를 연동한 RAG(Retrieval-Augmented Generation) 기반 의류 라이프사이클 CS & 코디 추천 챗봇(OOTD Helper)**을 개발한다.

단순히 스타일만 제안하는 기존 패션 챗봇과 달리, **구매 전(상황·체형·날씨별 코디 추천, 브랜드별·실측 기반 사이즈 안내)**부터 **구매 후(소재별 세탁·보관법, 교환·환불 규정)**까지 의류 소비 전 주기를 검증된 내외부 문서를 근거로 안내한다.

### ✅ 프로젝트 필요성
- **의류 CS 문의의 높은 반복성과 규정 복잡성:** 단순 변심과 상품 하자에 따른 반품 배송비 부담 주체, 온라인/오프라인 구매 채널 차이, 소재별 세탁·건조 제한 등 정확한 법령과 기준이 필요한 문의가 빈번하다.
- **기존 범용 LLM의 환각 위험:** 근거 문서 없이 LLM이 임의로 쇼핑몰 반품 기간을 지어내거나, 사이즈 표에 없는 하의 사이즈를 추측해 안내할 경우 실제 고객 분쟁으로 이어질 수 있다.
- **계산형 요청과 추천형 상담의 분리 필요:** 인치/cm 실측 비교나 저장된 코디의 일부 아이템 편집은 파이썬 로컬에서 즉시 응답하고, 근거 검색이 필요한 질문만 RAG 파이프라인을 타도록 설계해 정확도와 응답 속도를 모두 확보했다.

### ✅ 프로젝트 목표
- **의류 라이프사이클 5대 핵심 도메인 통합 지원:** `교환·환불`, `세탁·보관`, `사이즈가이드`, `체형별코디`, `상황별코디` 카테고리 자동 분류 및 맞춤형 검색·응답 제공
- **환각 차단 아키텍처 구현:** 문서 근거가 부족하거나 표 범위 밖인 질문에 대해서는 추측성 생성을 차단하고 명확한 기준과 추가 필요 정보를 안내
- **자동화 테스트를 통한 품질 검증:** 전처리 단위(18건) · 오프라인 통합 회귀(7건) · 환각 방어 Mock(23건) 및 실제 OpenAI API 라이브 검증(9건) 총 **nn건의 자동화 테스트**로 신뢰성 입증

### ✅ 기대 효과
- 근거 출처(title, source, 법령 조항)가 명시된 답변 제공으로 CS 신뢰도 향상 및 오답변 리스크 최소화
- 실시간 기상 정보(Open-Meteo)와 착장 후속 수정(아이템 교체·색상 변경)을 결합한 개인화 쇼핑 경험 제공
- 신규 쇼핑몰 정책(`jsonl`)이나 브랜드 사이즈 표(`csv`) 추가만으로 확장 가능한 모듈형 RAG 구조 확보

<br>

---

# 3. Technology Stack & Models

## 🛠️ 기술 스택

| Category | Stack |
|---|---|
| 💻 Language | ![Python](https://img.shields.io/badge/PYTHON-3776AB?style=for-the-badge&logo=python&logoColor=white) |
| 📊 Data Processing | ![Pydantic](https://img.shields.io/badge/PYDANTIC-E92063?style=for-the-badge&logo=pydantic&logoColor=white) ![JSONL / CSV](https://img.shields.io/badge/JSONL_%2F_CSV-334155?style=for-the-badge) |
| 🤖 RAG & Orchestration | ![LangChain](https://img.shields.io/badge/LANGCHAIN-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white) ![LangGraph](https://img.shields.io/badge/LANGGRAPH-0F172A?style=for-the-badge&logo=langchain&logoColor=white) |
| 🧠 AI & Models | ![OpenAI](https://img.shields.io/badge/OPENAI_GPT--6--LUNA-412991?style=for-the-badge&logo=openai&logoColor=white) ![Embedding](https://img.shields.io/badge/TEXT--EMBEDDING--3--SMALL-10A37F?style=for-the-badge&logo=openai&logoColor=white) |
| 🗄️ Vector DB | ![Qdrant](https://img.shields.io/badge/QDRANT-DC244C?style=for-the-badge&logo=qdrant&logoColor=white) ![ChromaDB](https://img.shields.io/badge/CHROMADB-FF9900?style=for-the-badge) |
| 🖥️ Web Framework | ![Streamlit](https://img.shields.io/badge/STREAMLIT-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white) |
| 🌤️ External API & Test | ![Open-Meteo](https://img.shields.io/badge/OPEN--METEO_API-0284C7?style=for-the-badge&logo=icloud&logoColor=white) ![Pytest](https://img.shields.io/badge/PYTEST-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white) |

<br>

---

# 4. 시스템 아키텍처 및 플로우차트

## 아키텍처
📌 **구성 요소**
- **Streamlit (`app.py`, `src/size_compare.py`, `src/outfit_followups.py`)**: 대화형 챗봇 UI, 실측 치수 로컬 비교, 저장 코디 비교 및 일부 아이템 후속 편집
- **LangGraph (`src/rag.py`, `src/prompts.py`)**: 질문 재작성(`condense`)·의도 분류·조건부 라우팅 파이프라인 및 동기/스트리밍 이중 실행 엔진
- **Qdrant Vector DB (`src/build_db_qdrant.py`, `FlatPayloadQdrantVectorStore`)**: `text-embedding-3-small` 기반 카테고리·브랜드·문서유형 필터링 검색
- **공식 교환·환불 필터 (`src/official_returns.py`)**: 벡터 DB와 분리된 `data/official_returns.jsonl`의 구매 경로(온라인/오프라인) 및 판매처 격리 조회
- **Open-Meteo API (`src/weather.py`)**: 사용자 위·경도 기준 실시간 기온·날씨 조회 및 계절 우선순위 반영

```text
[데이터 계층] 원본 TXT·사이즈 CSV·팀 작성 코디 JSON ──▶ 정제·분할 ──▶ chunks.jsonl ──▶ Qdrant DB
              공식 법령·판매처 JSONL (official_returns.jsonl) ─────────────────────────┐
                                                                                       ▼
[질의 처리]   Streamlit 채팅 ──▶ 로컬 처리 (실측 비교 · 저장 코디 비교 · 일부 편집) ──▶ UI 출력
                             └─▶ 추천·상담 ──▶ 후속 질문 재작성 ──▶ 날씨/의도 분류
                                               ├─▶ 날씨 전용 ──▶ Open-Meteo 조회 ──────┤
                                               ├─▶ 교환·환불 ──▶ 공식 JSONL 필터 ──────┤
                                               └─▶ 코디·세탁·사이즈 ──▶ Qdrant 검색 ───▶ 근거 기반 답변
```

<br>

## 플로우차트
📌 **처리 흐름**
1. **요청 분기 (`로컬 처리` vs `추천·상담`)**: 계산이나 편집으로 결정되는 실측 비교·저장 코디 비교·일부 편집 요청은 파이썬 로컬 로직에서 즉시 처리한다.
2. **후속 질문 재작성**: 추천·상담 질의는 이전 대화 문맥을 반영해 독립적인 질의로 재작성한다.
3. **의도 분류 및 경로 라우팅**:
   - `날씨 전용`: Open-Meteo 기상 API만 조회해 즉시 응답
   - `교환·환불`: 공식 JSONL(`official_returns.jsonl`)에서 구매 경로(온라인/오프라인) 및 판매처 필터링 조회
   - `코디·세탁·사이즈`: 질문 임베딩 후 로컬 Qdrant 벡터 DB 검색, 날씨 연계 코디 시 Open-Meteo와 병행
4. **가드레일 검증 및 응답 생성**: 근거 부재 시 답변 생성 차단, 미입력 치수 품목 추천 제거 후 텍스트 답변 또는 코디 카드로 출력

<br>

---

# 5. 데이터 수집 및 전처리

### ✅ 수집 데이터 구성 및 청킹 전략
원천 데이터의 특성에 따라 분할 전략과 저장 경로를 이원화하여 구축했다.

| 파일명 | 유형 | 내용 및 분할(Chunking) 전략 |
|--------|------|-----------------------------|
| `data/data_01~05_*.txt` | 일반 텍스트 (5종) | 교환·환불, 소재별 세탁·보관, 사이즈 가이드, 체형별·상황별 코디 가이드. 문장과 표 행의 경계를 고려해 의미 단위로 분할 |
| `data/size_female.csv`<br>`data/size_male.csv` | 정형 치수 CSV (2종) | 성인 남녀 의류 치수표. 검색 시 문맥 유실을 막기 위해 헤더와 치수 행을 같은 청크에 묶어 브랜드·성별·항목 단위로 그룹 청킹 |
| `data/project_authored_tpo_guides.json` | 자체 작성 JSON | 팀이 직접 작성한 상황별 코디 가이드. 상황(`tpo_id`)·계절(`season`) 메타데이터를 부여해 상황별로 1청크씩 저장 |
| `data/official_returns.jsonl` | 공식 법령·정책 JSONL | 전자상거래법 제17조(1·2·3·6항)·제18조, 소비자분쟁해결기준, 한국소비자원 오프라인 사례, 무신사 공식 FAQ 등 7건 (벡터 DB와 별도 관리) |
| `data/processed/chunks.jsonl`<br>`preprocessing_report.md` | 전처리 산출물 | 정제·청킹이 완료된 통합 청크 데이터셋(2.78 MB) 및 단계별 전처리 통계·정제·해시 검증 기록 리포트 |

### ✅ 전처리 전·후 레코드 및 청크 개수 비교 (`preprocessing_report.md` 기준)
- **1단계 — 초기 통합 실행 기록 (총 553 레코드):** 기존 TXT 4개(원본 문서 126개), 공식 PDF 4개, 기존 JSON·JSONL·CSV 파생본 9개를 통합해 노이즈·중복 **128건 제외**, 원문 대조 대기 **425건 보류**로 분류했다.
- **2단계 — 2026-12-09 `LOCAL_POC` 재실행 (`108문서 / 108청크` 생성):** 환불 보류 173건 중 공식 법률·고시 본문 23쪽, 공공데이터포털 개방 자료 출처 사례 후보 79건, FAQ 6건을 청킹해 **108개 `LOCAL_POC` 청크**를 생성했다(현재 보류 317건, 제외 128건).

| 영역 | 초기 통합 레코드 | 제외 | 1단계 보류 | LOCAL_POC 문서 / 청크 | STRICT 문서 / 청크 | 현재 보류 |
|------|-----------------:|-----:|-----------:|----------------------:|-------------------:|----------:|
| 코디 | 53 | 0 | 53 | 0 / 0 | 0 / 0 | 53 |
| 사이즈 | 25 | 0 | 25 | 0 / 0 | 0 / 0 | 25 |
| 세탁 | 177 | 3 | 174 | 0 / 0 | 0 / 0 | 174 |
| 환불 | 298 | 125 | 173 | **108 / 108** | 0 / 0 | 65 |
| **합계** | **553** | **128** | **425** | **108 / 108** | **0 / 0** | **317** |

### ✅ 법적·윤리적 검토 및 데이터 위생 실측
- **정제 및 PII 마스킹 실측:** 댓글·스팸 표식 줄 **11개**, 광고 표식 줄 **2개**를 제거하고 개인정보 패턴 **7회**를 마스킹(`[이메일 숨김]`, `[전화번호 숨김]`)했다.
- **미검증 고시 및 제외 출처 통제:** 별표 Ⅱ 본문이 미수록된 소비자분쟁해결기준 청크(`review_status: "appendix_text_pending"`)와 검증 제외 출처(`excluded_source`)는 검색 및 답변 근거에서 자동 차단한다.

<br>

---

# 6. RAG 파이프라인 및 환각 방어 설계

실서비스 수준의 신뢰성을 확보하기 위해 **5가지 핵심 환각 방어 메커니즘**을 구현했다.

1. **근거 부재 시 생성 모델 호출 차단 (`Abstention-First`)**
   - `교환·환불`·`사이즈가이드` 카테고리나 `allow_general_knowledge=False` 모드에서 근거 문서가 없으면 `gpt-6-luna` 생성 호출을 건너뛰고 즉시 안내 문구를 반환한다.
2. **판매처 및 구매채널 스코프 격리 (`src/official_returns.py`)**
   - 질문 내 구매 경로(`online`, `offline`, `혼합`)와 특정 쇼핑몰(`무신사` 등)을 판별하여, 특정 몰 정책은 해당 판매처 단일 온라인 문의일 때만 허용하고 타 쇼핑몰·채널 비교 질문에서는 일반 법령 근거만 제공한다.
3. **치수 입력 사전 검증 및 품목별 미근거 추천 제거**
   - 가슴·허리·엉덩이 실측 치수 추출(`_CHEST_RE`, `_WAIST_RE`, `_HIP_RE`)을 통해 비교할 치수가 없는 키·몸무게 전용 질문은 모델 호출 전 단계에서 차단하고, 응답 후에도 입력 치수가 없는 품목(예: 상의 표만 있을 때 하의 사이즈)의 추천을 제거한다.
4. **일반 상식 허용 범위 제어 (`_allow_general_answer`)**
   - `세탁·보관`과 `코디` 카테고리에서만 옵션에 따라 일반 지식을 보조 활용하며, 법령·치수 규정이 섞인 복합 질의에서는 일반 지식 개입을 차단한다.
5. **동기·스트리밍 일관성 및 안전 자원 관리**
   - `answer_question()`과 `answer_question_stream()`이 동일한 분류·검색·가드레일 노드를 공유하며, `_invoke_with_retry()` 지수 백오프 재시도와 `atexit` 훅(`_close_cached_vectorstores`)으로 안정적인 운영을 보장한다.

<br>

---

# 7. 테스트 및 결과

추후 보충

<br>

---

# 8. 챗봇 시연 (Streamlit)

### ✅ 실행 방법
```bash
streamlit run app.py
```

### ✅ 시연 화면 및 주요 기능
<!-- 아래 빈 문단에 Streamlit 실행 스크린샷과 시연 설명을 추가한다. -->

<br>

<br>

<br>

---

# 9. 향후 서비스 방향

추후 보충

<br>

---

# 10. 결론

결론 및 회고


# 10\. 결론
