# Property Concierge

**관심 있는 아파트를 등록하면 가격·자금·권리·미확인 사항을 근거와 함께 검토하고, 후보를 비교해 매수 여부를 스스로 결정하도록 돕는 부동산 의사결정 플랫폼**

[![CI](https://github.com/pth6254/property_concierge/actions/workflows/ci.yml/badge.svg)](https://github.com/pth6254/property_concierge/actions/workflows/ci.yml)
![Kotlin Spring Boot](https://img.shields.io/badge/Kotlin-Spring_Boot-7F52FF?logo=kotlin&logoColor=white)
![Python FastAPI](https://img.shields.io/badge/Python-FastAPI-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white)
![Next.js 16](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![PostgreSQL + pgvector](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?logo=postgresql&logoColor=white)

집을 살 때 필요한 정보는 실거래 사이트, 대출 계산기, 등기부, 중개사 설명에 흩어져 있다. 일반 챗봇에 물으면 근거 없는 시세나
틀린 대출 한도가 그럴듯하게 나온다. 이 프로젝트는 **AI가 대신 결정하지 않고, 확인된 것과 확인되지 않은 것을 구분해 보여 주는 것**에 집중했다.

- **가격은 근거가 있을 때만**: 국토부 실거래 기반 AVM이 같은 단지·면적의 거래가 충분할 때만 참고가를 내고, 부족하면 보류한다.
  LLM 답변에서 주입하지 않은 숫자가 든 문장은 코드가 자동으로 지운다.
- **돈 계산은 계산기가**: 대출·취득세·LTV/DSR은 Kotlin 계산 엔진 하나가 화면·챗봇·비교에 같은 값을 낸다. LLM은 계산하지 않는다.
- **모르는 것은 안전이 아니다**: 미입력·판독 실패·만료된 분석을 0원이나 "문제 없음"으로 바꾸지 않고 "미확인"과 다음 행동으로 남긴다.

> 시세추정은 자동가치산정(AVM) 기반 참고용 분석이며 「감정평가 및 감정평가사에 관한 법률」에 따른 감정평가가 아니다.
> 자금·세금 계산은 입력 가정에 따른 예상값이며 대출 승인·확정 세액이 아니다. AI는 사용자를 대신해 매수나 계약을 결정하지 않는다.

| 후보별 검토 진행과 다음 행동 | 자금 계산과 시나리오 비교 |
|---|---|
| ![후보 검토 화면](docs/portfolio/assets/appraisal-candidate.png) | ![자금 계산 화면](docs/portfolio/assets/simulation.png) |

<sub>화면은 2026-09-08 포트폴리오 검증 때 찍은 것이다. 이후 추가된 기능(변화 알림함, 후보 한 번에 검토 등)은 포함하지 않는다.</sub>

[문서 목록](docs/README.md) · [현재 구현과 다음 작업](docs/project-handoff.md) · [제품 전략](docs/product-strategy.md) · [포트폴리오 발표 자료](docs/portfolio/index.html)

## 현재 사용자 흐름

```mermaid
flowchart LR
    A[관심 매물 등록] --> B[케이스·후보 저장]
    B --> C[필요한 가격·자금·권리 분석]
    C --> D[다섯 판단 축·근거·누락 정보]
    D --> E[후보 비교·사용자 선택]
    E --> F[다음 행동·거래 준비 기록]
    B --> G[가격·상태 변경 또는 분석 만료]
    G --> H[이전 결과 보존·현재 분석 재검토]
    H --> C
```

동네 탐색을 거치지 않아도 직접 등록한 매물로 시작할 수 있다. 주소 검색에서 확인한 이름·도로명·지번과
사용자가 입력한 호가·면적·확인 시각을 구분하고, **별칭은 선택 입력**으로 별도 저장한다.
주소 선택 후 건축물대장의 건물·단지 정보를 확인하고 선택적으로 동·호를 조회한다. 정확한 호실의 전유면적은
사용자가 적용한 뒤 저장하며 전용/공급면적 기준·출처·조회 시각을 보존한다. 공식 호실 기록과 현재 광고의 동일성은 구분한다.
네이버 부동산 링크는 외부 탐색 보조다. 원문을 추출하지 못해도 확인한 값으로 직접 등록할 수 있다.

분석을 모두 자동 실행하는 흐름은 아니다. 사용자가 필요한 분석을 실행하며 미입력·실패·낮은 신뢰도·만료는
안전 또는 0원으로 바꾸지 않는다. 최종 후보 선택 후 계약 전·잔금 전·잔금일·거래 후의 기본 작업 18개를 관리한다.
작업 완료 표시는 실제 계약·대출·등기를 서비스가 완료했다는 뜻이 아니다.

자세한 현재 제품 흐름, 비동기 실행, AVM·RAG·도구 분기는 [최신 파이프라인](docs/architecture.md#pipelines)을 따른다.

## 기능과 현재 범위

| 기능 | 제공 범위 | 상세 설명 |
|---|---|---|
| 매물 보관함 | 주소·URL·직접 입력·CSV 등록, 건축물대장·선택 동/호 조회·전유면적 적용, 별칭·면적 기준·출처·변경 이력 | [매물](docs/features/listings.md) |
| 매수 케이스 | 공통 매수 조건·후보·분석·체크리스트·비교·선택/제외 이유 | [의사결정](docs/features/decision.md) |
| 매수 검토 요약 | 적합성·가격성·자금성·위험성·실행성의 근거·기준일·미확인 정보·다음 행동 | [판단 축](docs/features/decision.md#decision-assessment) |
| AVM | 자료 조건을 만족한 아파트 실거래 추정·상가/업무 임대료 시나리오·토지 공개자료. 공통 근거·보류·다음 행동과 이력 저장. CatBoost는 오프라인 후보 | [AVM 흐름](docs/architecture.md#pipelines-avm) · [모델 평가](services/intelligence/evaluation/README.md#catboost-후보-모델과-실거래-비교-avm) · [유형별 기준](docs/features/decision.md#valuation-standards) |
| 자금·세금 | Kotlin의 대출·취득비용·현금흐름·간이 세금·LTV/DSR 계산; 화면·챗봇·비교의 동일 엔진 | [자금 기준](docs/features/decision.md#funding-input) |
| 권리 위험 점검 | PDF 텍스트·규칙 기반 위험 신호, 판독 실패·미확인, 물건 대조·페이지/최소 발췌 | [분석 근거](docs/features/decision.md#analysis-evidence) |
| AI 컨시어지·법률 챗봇 | 조건 해석·등록 매물 검색·동네/단지 탐색·AVM·자금·비교·법령 RAG, 대화 기억·새로고침 복원 | [챗봇](docs/features/chat.md) |
| 동네 탐색 | 시·도 → 시·군·구 → 법정동, 동일 조건 실거래 통계·아파트 단지 탐색 | [동네 탐색](docs/features/exploration.md) |
| 거래 준비 | 선택 후보의 일정·확인자·결과·근거·문제·외부 대기 기록 | [화면 흐름](docs/features/decision.md#navigation) |
| 변화 알림 | 분석 만료·원본 매물 변경·매물 7일 재확인·같은 단지 새 실거래를 알림함과 메뉴 개수로 안내. 메일·푸시 없음 | [변화 알림함](docs/features/decision.md#notifications) |
| 운영 | 관리자 권한·준비 상태·큐/실행기 감시·재수집·백업·작업 복구 | [운영](docs/operations.md) |


## 설계 원칙

1. **의미 해석은 LLM, 숫자 확정은 코드.** LLM은 사용자 조건 해석·도구 선택·설명만 맡는다. 가격은 AVM, 자금·세금은 Kotlin 계산기가 내고,
   계산기 연결이 실패해도 LLM이나 다른 수식으로 대체하지 않는다. 출력 가드레일은 [opinion_guard.py](services/intelligence/backend/opinion_guard.py).
2. **결과의 용도를 구분한다.** AVM 결과는 `market_reference`(시장 비교 가능)·`model_estimate`(ML 참고)·`conditional_scenario`(가정 기반)·`withheld`(보류)로 나뉜다.
   참고 추정이나 보류 결과는 후보 비교의 시장가격이나 체크리스트 완료에 쓰지 않는다.
3. **판정 기준은 결과를 보기 전에 고정한다.** 모델 교체 기준을 평가 실행 전에 코드로 커밋하고, 기준을 통과할 때만 서비스 모델을 바꾼다.
   아파트 AVM은 매달 재학습하며 같은 판정을 다시 거친다.
4. **자료의 출처와 시점을 섞지 않는다.** 사용자 호가·실거래·AVM 추정·건축물대장 값을 출처와 확인 시각과 함께 저장하고,
   가격이나 물건 정보가 바뀌면 이전 분석을 지우지 않고 "재검토 필요"로 표시한다.

## 검증 현황

| 영역 | 확인한 것 | 아직 하지 않은 것 |
|---|---|---|
| 아파트 AVM | 서울 25개 구, 2025-10~2026-09 월별 롤링 평가 66,762건. 공개 기준(최근 6개월·동일 단지·면적 ±10% 거래 5건 이상) 대상에서 운영 규칙 MAPE **5.48% → CatBoost 혼합 4.91%**, ±10% 적중 88.0% → 91.3%. 판정 기준을 결과 전에 커밋 | 서울 밖 지역, 비아파트 주거 유형, 신고 지연을 재현한 시점 평가 |
| 자금·세금 계산 | Kotlin 계산 엔진의 고정 회귀 54개 조건, 화면·챗봇·비교의 같은 엔진 호출 | 최신 세법·실제 대출 심사와의 대조 |
| 서비스 전체 | Python 테스트 약 1,100개, Kotlin 단위·Testcontainers 통합, CI의 브라우저 흐름 12종(등록 → 분석 → 비교 → 변경 재검토) | 프론트엔드 단위 테스트, 실제 발급 권리 문서의 판독 정확도 |
| 배포 | Docker Compose 운영 구성, 백업·복구·작업 실행기 감시, 운영 오류 보고 코드 | 공개 도메인 HTTPS 상시 운영, 메일 실발송 |

수치의 측정 범위와 원본은 [평가 도구 README](services/intelligence/evaluation/README.md)의 R-APT 절과 [인수인계 문서](docs/project-handoff.md#검증-상태와-경계)에 있다.
AVM 수치는 공개 기준을 통과한 거래에 대한 오차이며, 보류된 거래를 포함한 전체 정확도나 전국 성능이 아니다.

## 시스템 구조

```mermaid
flowchart TB
    Browser[브라우저 :3002] --> Gateway[Caddy]
    Gateway --> Web[web / Next.js 내부 :3000]
    Gateway -->|/api · JWT 쿠키| Platform[services/platform / Kotlin Spring 내부 :8080]
    Platform -->|내부 REST · 서비스 인증| AI[services/intelligence / FastAPI 내부 :8000]
    Platform --> DB[(PostgreSQL · pgvector)]
    Platform --> Redis[(Redis · 작업 입력/상태)]
    Redis --> Worker[별도 Python AI 실행기]
    Worker -->|직접 실행| Analysis[LangGraph · RAG · Python 분석 코드]
    AI --> Analysis
    Worker -->|저장 계약| Platform
    Analysis -->|실거래·RAG·분석 데이터| DB
```

위 실행기는 같은 Intelligence 이미지의 Python 분석 코드를 직접 실행한다. 모든 작업을 FastAPI로 다시 호출한다는 뜻은 아니다.
공개 API **8002**는 Spring이고, Python은 내부 전용이다. 브라우저 JWT는 Spring이 검증하고 Python에는 서비스 키와 확인한 사용자 ID를 전달한다.

| 영역 | 책임 |
|---|---|
| Kotlin + Spring Boot | 회원·OAuth·비밀번호 재설정·인증/인가·주소 조회, 매물·케이스·거래 상태·분석 이력·작업 저장, 고정 금융/세금 수식·운영 API |
| Python + FastAPI / LangGraph | LLM·RAG·임베딩·AVM·조건 추출·랭킹·문서 점검·실거래 수집/분석, 별도 AI 작업 실행 |
| TypeScript + Next.js | 화면·입력·대화·분석 진행·후보 카드·비교·복원; 현재 작업 대기는 폴링 사용 |
| PostgreSQL·Redis | 업무·데이터·벡터 저장과 공유 상태; SQLite·인프로세스 메모리 운영 폴백 없음 |

이전된 저장·권한·고정 계산의 중복 Python 구현은 제거했다. 공유 스키마의 DDL은 현재 **Alembic 하나로 관리**하며 Spring 자동 DDL을 사용하지 않는다.
서비스 간 명세는 [contracts](contracts/README.md), 정확한 저장·계산 경계는 [아키텍처](docs/architecture.md)를 따른다.

## 저장소 구성

```text
property_concierge/
├── services/
│   ├── platform/        인증·매물·케이스·거래·고정 계산·운영 API
│   └── intelligence/    AI·RAG·AVM·추천·공식 데이터 분석·평가
├── web/                 Next.js 사용자 화면
├── contracts/           내부 API 명세·계약 버전
├── infrastructure/      Docker·Caddy·DB 초기화·배포
├── scripts/             통합 검증·운영·Compose 실행 도구
├── tests/               서비스 연결·보안·분석 회귀
├── docs/                기능별 설명·구조·운영·기획·포트폴리오
├── data/                샘플·보정 자료·수집 원문
├── backups/             로컬 백업 (Git 제외)
└── evaluation-results/  로컬 검증 산출물 (Git 제외)
```

데이터와 로컬 `.env`는 루트에 유지한다. 개발 제약은 [AGENTS.md](AGENTS.md)를 따르며 `CLAUDE.md`는 이를 임포트한다.

## 빠른 시작

현재 PC는 Windows의 Node/npm, WSL의 Python·Docker를 사용한다. PostgreSQL·Redis가 필수다.
처음 설정할 때만 `.env.example`을 `.env`로 복사하고 기존 `.env`를 덮어쓰지 않는다.

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
# .env의 POSTGRES_PASSWORD·JWT_SECRET_KEY·INTERNAL_SERVICE_SECRET과 필요한 외부 API 키 입력
./scripts/compose.ps1 local up -d --build
```

Linux/WSL에서는 `sh scripts/compose.sh local up -d --build`를 사용한다.

| 주소·실행 모드 | 의미 |
|---|---|
| http://localhost:3002 | 사용자 웹 |
| http://localhost:8002/health | Spring 프로세스 상태 |
| http://localhost:8002/ready | DB·Redis·실행기 등의 준비 상태 |
| `local` | 베이스 이미지 실행; DB·Redis 호스트 포트 비공개 |
| `dev` | 개발 오버레이: Python 소스 마운트·단일 reload 워커·DB/Redis 포트 공개 |
| `production` | 도메인·HTTPS 오버레이; 공개 운영 서버·도메인 별도 필요 |

실행 도구는 루트 `.env`·프로젝트 경로·`property_concierge` 이름을 고정해 기존 네트워크·볼륨을 유지한다.
루트에서 옵션 없이 `docker compose up`을 실행하는 이전 방식은 사용하지 않는다.
실거래 갱신과 백업 서비스는 `maintenance` 프로필을 명시적으로 활성화한다. [운영 절차](docs/operations.md)를 따른다.

### 외부 API·모델 설정

전체 양식은 [.env.example](.env.example)을 따른다. 키는 Git·로그·브라우저 코드에 넣지 않는다.

| 설정 | 역할 |
|---|---|
| `KAKAO_REST_API_KEY` | 주소·좌표 조회 |
| `MOLIT_API_KEY` | 국토부 실거래·건축물 자료 조회 |
| `LAW_OC_KEY` | 국가법령정보센터 법령 수집 |
| `RBONE_API_KEY` / `ECOS_API_KEY` / `VWORLD_API_KEY` | 지수·금리·토지 보강; 미제공 값의 폴백·미확인 처리 유지 |
| `LLM_PROVIDER` | 기본 LLM 역할 |
| `CHAT_LLM_PROVIDER` / `APPRAISAL_INTENT_LLM_PROVIDER` | 챗봇·컨시어지 / AVM 의도 추출의 역할별 override |
| `OPENROUTER_API_KEY` / `OPENROUTER_MODEL` | OpenRouter 호출 자격·모델 ID |
| `EMBED_PROVIDER` | 일반 임베딩 역할; 법령 코퍼스의 별도 임베딩 설정도 확인 필요 |

현재 로컬 설정은 기본 LLM·임베딩 **Ollama**, 챗봇과 AVM 의도 추출 **OpenRouter**다.
모든 모델 호출이 OpenRouter로 바뀐 것은 아니다. 프로바이더·임베딩 모델 변경은 기존 pgvector 자료와 차원·모델 호환성을 확인한 뒤 적용한다.
Resend 메일·Google OAuth의 실도메인 설정은 [운영 문서](docs/operations.md)의 검증 경계를 따른다.
`docker compose config` 전체 출력에는 실제 시크릿이 포함될 수 있으므로 공유하지 않는다.

## 주요 API

브라우저는 Spring의 `/api/*`를 사용한다. 아래는 대표 경로이며 내부 Python 함수를 공개 HTTP API로 설명하지 않는다.

| 경로 | 역할 |
|---|---|
| `/api/auth/*` | 회원·로그인·OAuth·재설정·로그아웃·탈퇴 |
| `/api/listings/address/search` · `/api/listings/*` | 서명된 주소 선택·등록·검색·관측·후보 연결 |
| `/api/cases/*` | 케이스·후보·요약·비교·선택·거래 준비 |
| `POST /api/appraisal/jobs` · `GET /api/appraisal/jobs/{id}` | AVM 접수·진행·결과 |
| `POST /api/simulation` | Kotlin 고정 계산과 본인 후보 결과 연결 |
| `POST /api/rights/analyze` | 사용자 PDF 위험 점검 |
| `/api/concierge/jobs` · `/api/chat/jobs` | 컨시어지·법률 챗봇 작업 |
| `GET /api/jobs/{id}/events` | 작업 상태 SSE; 현재 웹은 폴링을 사용 |
| `/api/market/*` · `/api/recommendation/complexes` | 실거래 지역 통계·단지 탐색 |
| `/api/history/*` · `/api/activity` · `/api/operations/*` | 본인 이력·활동·관리자 운영 |

작업·케이스·이력은 사용자 소유 범위에서 조회하며 타인 자료는 404로 처리한다.
내부 `/internal/v1/*`는 서비스 키가 필요하다. Spring 전체 공개 OpenAPI는 아직 별도 생성하지 않았다.

## 개발·검증

| 검사 | 위치·실행기 | 검증 책임 |
|---|---|---|
| Kotlin 단위 | `services/platform/src/test/kotlin/` · Maven Surefire | 세션·쿠키·입력 계약·고정 계산·주소 자료 변환 |
| Kotlin 도메인 통합 | 같은 경로의 `*IT.kt` · `scripts/run_platform_tests.sh` | 실제 Spring·PostgreSQL·Redis의 회원·매물·권한·케이스·거래 준비·자금 저장·롤백 |
| Python 분석·서비스 계약 회귀 | `tests/` · `scripts/run_isolated_tests.py` | AI·데이터 분석과 실제 격리 Spring을 통한 내부/공개 HTTP 연결 |
| 서비스·브라우저 흐름 | `scripts/run_spring_tests.py` · Playwright | AI 실행기·작업 큐·프록시·화면·복원 연결 |

Kotlin 도메인 통합 검사는 Testcontainers가 전용 저장소를 생성하고 종료 시 제거한다. 외부 분석 응답과
메일 발송만 대역으로 두며 Spring의 권한·계산·저장은 실제로 실행한다. 스키마는 기존 Alembic으로 적용한다.
Python 회귀와 `run_spring_tests.py`는 **같은 격리 DB를 사용하므로 순서대로** 실행한다.
`real_estate_test`·Redis **15** 보호를 우회하지 않는다. 서비스 DB에는 pytest를 연결하지 않는다.

```bash
# Kotlin: 마이그레이션 이미지 준비 후 단위·전용 저장소 통합 검사
sh scripts/compose.sh local build api
sh scripts/run_platform_tests.sh

# 로컬 격리 테스트에 필요한 DB·Redis 호스트 포트 활성화
sh scripts/compose.sh dev up -d pgvector redis
./venv-wsl/bin/python -m pip install -r services/intelligence/requirements.txt
./venv-wsl/bin/python -m pip install --no-deps -e services/intelligence
./venv-wsl/bin/python scripts/run_isolated_tests.py tests/ -q
./venv-wsl/bin/python scripts/run_spring_tests.py --browser
./venv-wsl/bin/python scripts/run_spring_tests.py --evaluation
./venv-wsl/bin/python scripts/export_service_contracts.py --check
```

Windows PowerShell의 `web/`에서 타입 검사·린트·빌드를 실행한다.

```powershell
cd web
npx tsc --noEmit
npm run lint
npm run build
```

2026-10-02 권리·물건 식별 변경 당시 전체 로컬 검증: Python **1,116 통과·1 건너뜀**, 브라우저 흐름 **7종·63개 항목**,
프론트 타입·린트·빌드와 내부 계약 확인, 고정·가상 입력 평가 **34건** 통과.
Docker 반영 후 새 브라우저 흐름 **7개 항목**과 웹/API 준비 상태 확인. Kotlin 단위 검증의 기록 및
전체 검증 범위는 [인수인계](docs/project-handoff.md#검증-상태와-경계)를 따른다.
이후 건축물대장 조회를 추가해 관련 Python 회귀 **43개**, Kotlin 단위 **35개**, 새 브라우저 **7개 항목**을 통과했다.
총 브라우저 흐름은 **8종·70개 항목**이다. Docker 반영 후 실제 주소·호실 1건의 조회·면적 적용·저장·복원·390px 표시도 확인했다.
당시 영역별 결과와 전국 데이터 정확도 검증을 구분한다.
같은 날 검증 책임을 정리한 뒤 Kotlin 단위 **35개**와 신규 도메인 통합 **19개**를 통과했고,
전체 Python 회귀도 **1,125개 통과·1개 건너뜀**으로 다시 확인했다. 통합 검사에서 발견한 후보/계산 가격
불일치 저장을 수정했다. 프론트 타입·린트·빌드와 내부 계약 확인도 통과했다.
Kotlin 결과는 `evaluation-results/platform/`, Python 결과는 `platform-python-junit.xml`에 남긴다.
서비스 연결·계산·프록시와 후보 자금 브라우저 **13개 항목**도 재검증했다. 이번 변경은 소스와 검증용 Spring
이미지에 반영했으며 실행 중인 서비스 컨테이너 교체는 포함하지 않았다.
이 수치는 실제 매수 성과·전국 AVM 정확도·전체 LLM 대화 성공률이 아니다. 원격 CI 완료와 로컬 성공도 구분한다.
평가 실행·정답셋·보고서는 [평가 도구](services/intelligence/evaluation/README.md)를 따른다.

2026-10-03 기존 실거래 비교 AVM과 CatBoost를 같은 아파트 거래 300건에서 비교했다.
서초·강남·노원 2026-07~08 표본 MAPE는 기존 AVM **12.70%**, CatBoost **19.82%**로 기존 모델을 유지한다.
학습·저장·비교 경로의 관련 회귀 **82개**, 프론트 타입·린트·빌드가 통과했다. 서비스 모델 교체와 전국 정확도 검증은 아니다.

## 데이터·운영 한계와 다음 작업

2026-10-04 [유형별 AVM 기준 PC-AVM-1.0](docs/features/decision.md#valuation-standards)을 정립했다.
유형·평가 단위별 필수 자료, 방법 선택·보류·결과 표시, ML 검증과 기존 코드의 수정 순서를 명시했다.
상업·업무용은 현재 월세·운영비·환원율 가정을 입력해 수익률·조건부 가격 범위를 계산하고,
토지는 주소로 필지·토지특성·공시지가·이용계획을 자동 조회한다.
[사용법과 적용 범위](docs/features/decision.md#valuation-support)를 참고한다.
환원율은 사용자 가정이며 공시지가는 시장가격이 아니다. 2026-10-05 공통 평가 계약과 출력 제한을 연결했다.
아파트도 최근 6개월 동일 단지·전용면적 ±10% 유효 사례 5건 미만은 가격 보류다. 비아파트 주거의
전문 모델과 공장·창고 고도화는 후속이며, 기존 MAPE는 새 제한 정책의 정확도·보류율 검증 수치가 아니다.

- 사용자 호가·조건은 사용자 제공 자료다. 서비스가 모든 실호가·현재 매물 존재·개별 호의 동일성을 독립 검증한 것은 아니다.
- 동네 탐색의 실거래 단지는 현재 광고 매물이 아니다. 샘플 추천·비교는 **가상 CSV 43건**으로 실제 사용자 후보와 구분한다.
- 기존 서초구 434건 AVM 백테스트의 ±10% 적중률은 동일 단지 69~84%, 동일 동·구 8~33%였다. 모든 지역에 일반화하지 않는다.
- 권리 PDF 원문은 무저장이다. 판독 실패·문서 미제공·발급일/페이지 근거 부족을 권리 안전으로 표시하지 않는다.
- 금융·세금은 기존 간이 정책과 입력 가정에 따른 계산이다. 대출 심사·감면·세대/주택 수 예외를 자동 확정하지 않는다.
- 공개 서버·도메인의 HTTPS, Google 실도메인 OAuth·Resend 도메인 인증/실발송은 별도 적용·검증이 필요하다.

동·호 입력 보존과 비교사례·문서의 최소 근거 연결을 반영했다. 다음은 **실제 아파트 전체 흐름·실패 처리 평가 → 공식 객체 식별 보강 → 소규모 사용자 운영** 순서다.
임장·협상·명시적 선호 기록, 자산 유형 확대, Marketplace·거래 당사자 연결은 후속 단계이며 모바일 앱은 나중에 진행한다.
작업별 증빙 원문 보관은 소유권·개인정보·보관 정책을 정한 뒤 검토하며 당장의 선행 조건으로 두지 않는다.
단계별 완료 기준은 [제품 전략](docs/product-strategy.md#단계별-완료-기준)을 따른다.

## 문서·발표 자료

[문서 목록](docs/README.md)에서 기능별 안내를 읽는다. 구조와 최신 파이프라인은 [아키텍처](docs/architecture.md),
진행 상태는 [인수인계](docs/project-handoff.md), 운영·복구는 [운영 문서](docs/operations.md), 과거 근거는 [실측 기록](docs/verification-history.md)에 관리한다.

포트폴리오: [발표 HTML](docs/portfolio/index.html) · [원본·생성·검증](docs/portfolio/README.md).
발표 원본은 **2026-09-08 검증 스냅샷**이며 이번 README·파이프라인 최신화가 발표 슬라이드의 내용까지 갱신한 것은 아니다.
새 자료를 만들 때 현재 구현과 향후 기획, 고정 자료 테스트와 실제 모델·원문 평가를 구분한다.
