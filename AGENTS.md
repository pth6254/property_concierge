# 에이전트 작업 지침 — 부동산 컨시어지

> 이 파일은 Claude Code · Codex 등 **모든 코딩 에이전트가 공유하는 단일 원본**이다.
> `CLAUDE.md` 는 이 파일을 `@AGENTS.md` 로 임포트만 한다 — 내용을 양쪽에 복제하지 말 것.
> 사람이 읽는 셋업·기능 설명은 `README.md` 에 있다. 여기에는 **코드를 고칠 때 알아야 할
> 제약과 함정**만 적는다.

문서 갱신: **2026-12-19**. 9절의 전체 검증 표는 **2026-10-05** 기록이며, 그 뒤 변경은 각 절에 날짜와 함께 적었다.
이어받을 때는 이 파일의 **2-14(현재 AVM 계약) → 8(다음 작업) → 9(최근 검증 범위)**와
[인수인계 문서](docs/project-handoff.md)를 함께 읽는다. 문서 갱신일을 서비스 재검증일로 해석하지 않는다.

---

## 1. 프로젝트 한눈에

서비스 책임 중심 경로는 `services/platform/`, `services/intelligence/`, `web/`다.
내부 명세는 `contracts/v1/`, 실행 인프라는 `infrastructure/`에 있다.
폴더를 되돌리거나 루트에 구현 복제본을 두지 않는다. [구조 안내](docs/architecture.md#repository)를 따른다.
Compose 실행은 `scripts/compose.sh` 또는 `compose.ps1`로 프로젝트 경로·이름을 고정한다.

기능 설명은 `docs/features/`의 매물·의사결정·챗봇·탐색 문서에 통합한다.
작은 변경마다 문서를 새로 만들지 말고 해당 문서의 계약·제약·검증 절을 갱신한다.
구조·운영·과거 실측의 위치는 [문서 안내](docs/README.md)를 따른다.

사용자가 가져온 매물을 매수 케이스에 저장하고 **적합성·가격성·자금성·위험성·실행성**을
검토해 후보 비교·선택·다음 행동으로 이어가는 부동산 의사결정 플랫폼이다.
국토부 실거래 기반 AVM·자금 계산·권리 점검·챗봇·동네 탐색은 이 흐름을 지원한다.

현재 개발 순서는 **아파트 매수 의사결정 기반 완성부터**다. 독립 모바일 앱은 나중에 진행한다.
포털 링크와 비공식 매물 추출 성공을 핵심 흐름의 필수 조건으로 만들지 않는다.
제품 단계는 [제품 전략](docs/product-strategy.md), 구현 상태와 다음 작업은
[인수인계 문서](docs/project-handoff.md)를 따른다.

```
웹 호스트 :3002 → Caddy → Next.js 16 (App Router) 내부 :3000
   │ /api · JWT 쿠키 (Caddy가 Spring으로 전달)
Kotlin Spring 내부 :8080 / 기본 API 호스트 :8002
   ├── services/platform/ 회원·매물·케이스·거래 상태·분석 이력·작업 저장·자금/세금 계산
   │ 내부 REST (서비스 인증)
FastAPI 내부 :8000 (공개 포트 없음, uvicorn --workers 4)
   ├── services/intelligence/api/          내부 AI·데이터 계약 · AI 작업 실행기
   ├── services/intelligence/backend/      LangGraph 파이프라인 + 도메인 로직
   ├── services/intelligence/db/           SQLAlchemy 모델 + Alembic + Redis 클라이언트
   └── services/intelligence/schemas/      Pydantic 스키마 (단위: 원 · ㎡)
        │
PostgreSQL(+pgvector) · Redis
```

시세추정의 `주거 / 상업 / 업무 / 산업 / 토지` 에이전트 매핑은
`services/intelligence/backend/graphs/appraisal_graph.py`의 `CATEGORY_TO_AGENT`에 있다.
공개 실행은 **공통 자료 점검·방법 선택 정책**을 먼저 거친다. 산업용 에이전트가 남아 있어도 현재 공개 정책에서는
실행을 차단한다. 신규 유형은 매핑만 추가해서 공개하지 말고 입력 계약·적용 조건·검증·결과 표시까지 연결한다.
현재 유형별 지원 범위와 되돌리면 안 되는 조건은 **2-14**에 모았다. 전체 기준의 모델 구현·전국 정확도 검증 완료는 아니다.

기획안의 `Property` 유형별 모델·Buyer Decision Graph·Listing Time Machine·Marketplace는
후속 설계다. 현재의 `ImportedListing`·관측/변경 이력·`PurchaseCase`·후보·거래 준비 모델을
우선 연결하고, 새 저장소나 테이블은 기존 데이터와 권한을 유지하는 이관 계획과 함께 추가한다.

---

## 2. 절대 되돌리면 안 되는 결정

**백엔드 전환:** 언어는 사용자 결정에 따라 Kotlin이다. `services/platform/`의 Spring은 저장·소유자 확인·트랜잭션을,
고정 수식의 금융·세금 계산도 담당한다. Python은 모델 추정·입력 해석·AI 분석을 담당한다.
기본 API 8002는 Spring이며 Python은 내부 전용이다.
`CORE_STORAGE_URL`은 필수이며 전환된 영역은 `services/intelligence/api/core_bridge.py`를 통해 Spring에 저장한다. 중복 Python SQL 구현은 제거했다. 실패 시 Python SQL로
폴백하거나 양쪽 저장소에 이중 저장하지 않는다. AI 원격 호출을 DB 트랜잭션 안에 추가하지 않는다.
Kotlin에서 `!!`로 필수 값을 강제하지 말고, 외부 JSON의 null·목록 원소·소수 금액을 검증한다.
Alembic은 전환 중에도 스키마의 단일 관리 도구다. Hibernate 자동 DDL을 켜지 않는다.
Compose는 API·실행기 모두 Spring 저장 계약으로 고정한다. 한쪽만 이전 저장소로 바꾸지 않는다.
Caddy가 웹 3002의 `/api/*`를 Spring에 직접 전달한다. Spring은 Caddy 172.30.92.2,
Python은 Spring 172.31.244.2만 IP 헤더를 신뢰한다. Next나 사설망 전체를 신뢰 목록에 추가하지 않는다.
계약·실행·검증 경계는 [백엔드 전환 안내](docs/architecture.md#backend)를 확인한다.
일반 공개 API·OAuth·재설정·메일·탈퇴·주소·운영·작업 접수는 Spring이다.
대체된 Python 일반 API·인증·주소·레이트 리밋 파일 16개를 삭제했다.
Python은 `/internal/v1/ai/*`·`/internal/v1/data/*`와 순수 분석 계약만 제공하며 항상 서비스 키를 검증한다.
`X-AI-User-Id`는 Spring이 세션 검증 후 설정한다. 브라우저 쿠키·JWT를 Python에서 처리하지 않는다.
`scripts/audit_python_routes.py`는 중복 경로가 생기면 실패한다. 기존 HTTP 회귀 테스트는
`tests/service_client.py`를 통해 이전된 경로를 실제 격리 Spring에 보낸다. Python 핸들러를 테스트용으로 복구하지 않는다.
챗봇 자금 분석은 `funding_execution_client.py` → `/internal/v1/simulation`으로 계산·소유자 확인·저장을 함께 실행한다.
자금 입력 계약은 `services/intelligence/schemas/funding_request.py`다. 제거된 `api.routes.simulation.SimulationRequest`를 다시 추가하지 않는다.
Spring 검증도 `real_estate_test`·Redis 15만 사용한다. Python 회귀와 `run_spring_tests.py`를 동시에 실행하면
같은 테스트 DB를 비우는 작업이 충돌하므로 두 실행기는 순서대로 실행한다.
Kotlin 도메인 통합 `*IT`는 `scripts/run_platform_tests.sh`가 Testcontainers 전용 저장소에서 실행한다.
실제 연결이 생성한 호스트·포트·DB·사용자와 일치하는지 확인한 뒤 초기화한다. 외부 DB 설정·서비스 `.env`를
전달하거나 Docker 실패를 건너뜀으로 바꾸지 않는다. 스키마는 기존 Alembic 이미지로 적용하며 중복 DDL을 만들지 않는다.
Spring 도메인의 새 단위·저장·권한·롤백 검사는 Kotlin에 추가하고 Python은 AI/데이터·서비스 계약 회귀를 유지한다.
Kotlin에서 대역을 쓰는 분석 경계의 실제 연결은 기존 Python·브라우저 검사로 함께 확인한다.

**계산 책임:** `services/platform/.../calculations/`의 `FinanceCalculator`·`TaxRules`가 자금·세금 수치의 실행 원본이다.
Python 시뮬레이션·챗봇 세금 도구는 `core_calculations.py`로 같은 계산기를 호출한다.
연결 실패 시 Python 수식·LLM 계산으로 대체하지 않는다. 중복 수식은 제거했고 기존 54개 결과는 고정 회귀 자료로 보존한다.
Python 테스트도 격리 Spring에 연결한다. `TEST_CORE_URL` 일치와 실제 DB 이름·Redis 15 확인을 우회하지 않는다.
금액은 BigDecimal로 중간 계산하고 원 단위 HALF_EVEN, 대출 비율의 원 단위 변환만 버림을 적용한다.
금액 범위 초과는 422로 거부하며 결과에 엔진·계산 버전·세율 기준일을 보존한다.
`2026-01-01` 간이 정책을 이관한 것이며 최신 법령·대출 심사를 검증했다는 뜻으로 설명하지 않는다.
AVM 통계 보정·추천 점수·다섯 판단 축 등의 기존 Python 규칙까지 전부 이전했다고 말하지 않는다.
계산 경계·검증은 [계산 책임 문서](docs/architecture.md#calculations)를 따른다.

아래는 모두 **문제를 겪고 내린 결정**이다. "단순화"하려다 되돌리기 쉬우니 주의할 것.

### 2-1. SQLite · 인프로세스 메모리 폴백을 두지 않는다

`DATABASE_URL` / `REDIS_URL` 이 없으면 **기동을 막는다**(`services/intelligence/db/base.py`, `services/intelligence/db/redis_client.py`).
"로컬은 SQLite, 운영은 Postgres"로 갈라지면 로컬에서 검증되지 않은 쿼리가 운영에서만
깨진다. 로컬 개발도 `sh scripts/compose.sh dev up -d pgvector redis` 를 전제로 한다.

작업 큐 · 레이트 리밋 · 로그인 잠금 상태도 **전부 Redis**다. 프로세스 메모리로 되돌리면
멀티 워커에서 상태가 갈려 다음이 조용히 깨진다:
- 워커 A가 만든 job을 워커 B가 못 찾음 → 폴링 404
- 레이트 리밋 · 로그인 잠금 한도가 워커 수만큼 실질 증가 → 브루트포스 방어 무력화

### 2-2. Alembic 은 워커 기동 "전에" 단일 프로세스로 실행한다

`infrastructure/docker/Dockerfile.intelligence` 의 `CMD` 가 `alembic -c services/intelligence/alembic.ini upgrade head && uvicorn ... --workers N` 인 것은
의도된 순서다. 스키마를 먼저 확정해야 여러 워커가 동시에 DDL을 치는 경합이 아예 생기지 않는다.

`services/intelligence/db/base.py` 의 `init_db()`(create_all)는 alembic 없이 `uvicorn` 을 직접 띄우는
로컬·테스트 경로용 **안전망**이다. 지우지 말 것. 단, create_all 은 컬럼 삭제·타입 변경을
반영하지 못하므로 그런 변경은 반드시 마이그레이션을 만들어야 한다.

```bash
alembic -c services/intelligence/alembic.ini revision --autogenerate -m "설명"   # 생성 후 파일을 반드시 검토
alembic -c services/intelligence/alembic.ini upgrade head
```

**autogenerate 결과에서 아래 세 테이블의 `drop_table` 은 반드시 지울 것:**
`real_estate_docs` · `langchain_pg_collection` · `langchain_pg_embedding`

이 셋은 `infrastructure/database/init.sql` 이 만드는 RAG 벡터스토어 테이블로 `services/intelligence/db/models.py` 에 없다.
autogenerate 는 모델에 없으면 "삭제된 것"으로 간주해 **매번 drop 구문을 끼워 넣는다.**
그대로 적용하면 RAG 데이터가 전부 사라진다 (실제로 겪어서 `b7e42562ca36` 에서 제거함).

### 2-3. 소유자 검증 없이 레코드를 조회하지 않는다

`history` · `activity` 의 id는 순차 정수다. 사용자 요청 경로에서 소유자 필터 없이 조회하면
id를 훑어 타인 데이터를 전량 읽을 수 있다(실제로 있었던 취약점).

- 조회 함수에 `user_id` 를 넘긴다 (`history_db.load_one(record_id, user_id=...)`)
- 타인 레코드는 403이 아니라 **404** — 403은 "그 id에 무언가 있다"를 노출한다
- 회귀 테스트: `tests/test_access_control.py` (이 파일을 지우거나 약화시키지 말 것)

### 2-4. 시크릿을 저장소에 넣지 않는다

`infrastructure/compose/compose.yml` 은 `${POSTGRES_PASSWORD:?...}` 로 **미설정 시 기동 실패**하게 되어 있다.
편의를 위해 기본값을 넣으면 그 값이 그대로 운영에 올라간다.

`.github/workflows/ci.yml` 의 postgres 비밀번호는 예외다 — 워크플로 실행 중에만 존재하는
휘발성 컨테이너라 유출 리스크가 없다(주석에 명시되어 있음).

### 2-5. 리버스 프록시 뒤에 배포하면 FORWARDED_ALLOW_IPS 를 반드시 지정한다

현재 일반 API의 레이트 리밋(`RedisLimits`)과 로그인 잠금은 **Spring의 클라이언트 IP 기준**이다.
신뢰 경계는 Caddy → Spring → 내부 Python 순서다. Spring은 지정 Caddy IP에서 온 헤더만,
Python은 지정 Spring IP에서 온 헤더만 신뢰한다. 구체적인 현재 주소는 2절 백엔드 전환 지침을 따른다.
아래 uvicorn 설명·실측은 **Python이 공개 API를 담당하던 당시의 회귀 사례**이며 일반 인증을 Python에 복구할 근거가 아니다.

uvicorn 은 `proxy_headers=True` 가 기본이지만 `forwarded_allow_ips` 기본값이
`"127.0.0.1"` 이라 **같은 기계의 프록시만** 신뢰한다. sh scripts/compose.sh dev 처럼 프록시가
별도 컨테이너면 기본값으로는 동작하지 않는다 — `FORWARDED_ALLOW_IPS` 환경변수에
프록시 IP/대역을 넣으면 uvicorn 이 자동으로 읽는다(코드 변경 불필요).

**실측 결과** (register 분당 5회 제한, 7회 연속 요청):

| 조건 | 6번째 요청 |
|---|---|
| 기본값 + `X-Forwarded-For` 위조 | **201** ← 위조가 통해 레이트 리밋 무력화 |
| 기본값 + 헤더 없음 | 429 (정상) |
| `FORWARDED_ALLOW_IPS=<프록시IP>` + 위조 | 429 (정상) |

⚠️ `"*"` 로 열어두고 앱이 외부에 직접 노출되면 누구나 헤더를 위조해 우회할 수 있다.
프록시 주소를 정확히 지정할 것.

**Vercel 웹 배포(2026-11-01):** Vercel을 거치면 Spring에는 Vercel 서버 IP만 보인다. `web/src/proxy.ts`가 공유 비밀(`EDGE_PROXY_SECRET`)과
실제 접속 IP를 붙이고, 백엔드 `infrastructure/proxy/Caddyfile.api`가 비밀이 맞을 때만 그 IP를 `X-Forwarded-For`로 넘긴다.
비밀 없는 `/api` 직접 접속은 403이다. 이 검사를 빼거나 Vercel IP 대역 전체를 신뢰하지 않는다. 검증은 `scripts/verify_edge_gateway.sh`.

### 2-6. LLM 수치 가드레일을 우회하지 않는다

`services/intelligence/backend/opinion_guard.py` 는 LLM 출력에서 **컨텍스트로 주입한 수치 외의 숫자가 든 문장을
자동 삭제**한다. 부동산 가격에서 환각은 치명적이라 프롬프트 부탁이 아니라 출력 검증으로
막는다. 위반 시 1회 재생성 → 결정론적 폴백.

### 2-7. 비밀번호가 바뀌면 기존 JWT 를 전부 무효화한다

JWT 는 stateless 라 발급 후에는 서버가 취소할 방법이 원래 없다. 그래서 "비밀번호를 바꿨는데
탈취당한 세션이 만료(7일)까지 살아 있는" 상태가 된다 — 재설정 기능의 목적 자체가 무너진다.

세션 테이블을 만드는 대신 **버전 클레임**으로 해결했다:

- `users.password_changed_at` (ISO8601 문자열) 을 비밀번호 변경 시 갱신
- 토큰 발급 시 그 값을 `pwd_at` 클레임으로 심는다 (`SessionService.issue`)
- 요청마다 `SessionService.validate`로 대조 → 불일치면 401
  (`SessionService.required`·`optional` **양쪽 모두**)

`optional` 검증을 빼먹으면 비로그인도 되는 경로에서 옛 토큰이 계속 통한다. 둘 다 고칠 것.
`password_changed_at` 이 `None` 인 계정(재설정 이력 없음)은 무조건 유효 — 기존 사용자가
마이그레이션 직후 전원 로그아웃되지 않게 한 의도적 처리다.

회귀 테스트: `tests/test_password_reset.py`.

### 2-8. 쿠키 SameSite 는 배포 형태에 맞춰 환경변수로 고른다

증상이 항상 **"로그인이 그냥 안 됨"** 이라 원인 추적이 특히 어려운 영역이다.
브라우저는 잘못된 조합을 오류 없이 **조용히 버린다**.

| 배포 형태 | `COOKIE_SAMESITE` |
|---|---|
| 프론트·API 가 같은 출처 (**현재 Docker** — Caddy가 `/api/*`를 Spring으로 중계; 개발 서버는 Next rewrites 사용) | `lax` (기본) |
| 서로 다른 사이트 (예: `app.vercel.app` ↔ `api.fly.dev`) | `none` — HTTPS 필수 |

- `none` 이면 `APP_ENV` 와 무관하게 `secure` 가 자동으로 켜진다. Secure 없는 `SameSite=None`
  은 브라우저가 무시하기 때문 (`SessionService.secure`).
- 오타는 **기동 시점에 RuntimeError** 로 죽인다. 런타임에 잘못된 값이 조용히 나가면
  증상만 보고는 절대 못 찾는다.
- **로그아웃 시 삭제 쿠키도 같은 속성으로 내려야 한다.** 속성이 다르면 브라우저가 다른
  쿠키로 보고 지우지 않는다 (`AuthController.logout`·`AccountLifecycleController` 삭제 쿠키).

회귀 테스트: Kotlin `CookieContractTest`(환경 조합·잘못된 설정·삭제 헤더)와
`tests/test_cookie_config.py`(실제 Spring 발급·삭제 HTTP 헤더). OAuth state 쿠키는 외부 콜백을 위해 Lax를 사용한다.

### 2-9. 오래 걸리는 작업은 별도 실행기에서 처리한다

공개 AVM·수집·채팅 접수는 Spring `AiWorkController` → `AiJobStore`가 JSON 입력을 Redis Stream에
기록한다. AI 도구의 하위 작업은 `services/intelligence/api/jobs.py`의 내부 Spring 계약을 호출한다.
`services/intelligence/api/job_worker.py`가 별도 컨테이너에서 실행한다. API 내부 스레드 실행으로
되돌리면 서버 재시작 때 진행 중 작업이 사라진다. 운영 Redis의 AOF 설정과
`job-worker` 서비스도 함께 유지할 것. AVM 이력·수집 기록은 `job_id`로 중복 저장을 막는다.

실행 도중 죽은 채팅·종합 컨시어지 작업은 대화 중복을 피하려고 자동 재실행하지 않고
사용자 재질문을 안내한다. 정확한 경계는 `docs/operations.md#job-recovery`를 따른다.

### 2-10. pytest는 서비스 DB·Redis에 절대 연결하지 않는다

일부 통합 테스트는 `users`·`transactions`·`legal_regions` 등을 비운다. 2026-09-27에
테스트 기본 접속 주소가 실행 중인 서비스 DB를 가리켜 실데이터가 지워졌고 백업으로
복구했다. `tests/conftest.py`는 명시적인 `TEST_DATABASE_URL`의 DB 이름이
`real_estate_test`, `TEST_REDIS_URL`의 DB 번호가 `15`인지 확인하고, 아니면 테스트를
시작하지 않는다. 로컬에서는 `scripts/run_isolated_tests.py`를 사용한다. 이 보호를
우회하거나 테스트 파일에 서비스 DB 주소를 기본값으로 넣지 말 것.

### 2-11. 다섯 판단 축과 후보 비교는 같은 검토 기준을 쓴다

`services/intelligence/schemas/decision_assessment.py`와 `services/intelligence/backend/services/case_decision_assessment.py`가
후보별 상태·근거·기준일·누락 정보·다음 행동의 공통 계약이다.
`GET /api/cases/{id}/summary`의 `decision`과 `comparison`은 같은 평가 결과를 사용한다.
화면이나 비교 서비스에 별도의 완료 기준·점수·매수 결론을 만들지 않는다.

- 미입력·판독 실패·낮은 신뢰도·유효하지 않은 기준일은 확인된 값이나 안전으로 바꾸지 않는다.
- 만료·원본 변경으로 사용할 수 없는 분석은 현재 비교 금액에서 제외한다. 과거 근거는 구분해 표시한다.
- 권리 PDF의 **업로드 여부와 판독 성공 여부를 구분**한다. 기존 결과에 판독 기록이 없으면 미확인이다.
- 판독 실패·부분 판독을 안전 또는 0점으로 만들지 않는다. 최소 근거는 페이지·명시 발급일·문서 지문·키워드/금액만 보존하며 원문·이름·주민번호 주변 문장을 저장하지 않는다.
- 비교사례 표시와 신뢰도는 `comparable_matching.py`의 같은 기준을 사용한다. 구 대체 사례의 첫 단지를 동일 단지로 간주하거나 동 이름만 있다는 이유로 동일 동으로 분류하지 않는다.
- `review_ready`는 등록 자료와 검토 항목의 확인 상태이며 거래 안전성이나 매수 승인이 아니다.
- 조회 중 LLM·외부 API·새 작업을 실행하거나 후보 선택 상태를 변경하지 않는다. 선택은 사용자가 한다.

회귀 테스트는 `tests/test_case_decision_assessment.py`, 화면 검증은
`scripts/verify_decision_assessment_browser.cjs`다. 기준은 [의사결정 검토 문서](docs/features/decision.md#decision-assessment)를 따른다.

### 2-12. 자금 입력 의미와 후보별 저장 조건을 유지한다

`owned_homes`는 **이번 취득 후 주택 수**다. 첫 주택은 1이며 결과 입력에
`home_count_basis="after_purchase"`를 기록한다. 표시 문구만 바꾸고 계산기의 의미를 다르게 두지 않는다.
화면·채팅·케이스 시나리오는 `services/intelligence/schemas/simulation.py`의 공통 변환을 사용한다.

공통 프로필의 비상자금은 가용 현금에서 한 번만 제외한다. 후보별 저장 입력은 이미 반영된
가용 현금이므로 재계산 화면에서 다시 빼지 않는다. 저장된 개별 조건은 공통 조건과 다를 수 있다.
공통 조건으로 조용히 덮어쓰거나 다르다는 이유만으로 분석을 만료시키지 않는다.
후보의 현재 가격과 분석에 사용한 가격은 일치해야 한다.

회귀 테스트는 `tests/test_funding_consistency.py`, 화면 검증은
`scripts/verify_candidate_funding_browser.cjs`다. [자금 입력 기준](docs/features/decision.md#funding-input)을 따른다.

**후보 한 번에 검토**(`candidate_quick_review.py`, 2026-11-11)도 이 규칙을 따른다. 유효한 분석(저장 상태 `completed`, 자금은 분석 매수가 = 현재 희망가)은
다시 실행하지 않고, 자금을 다시 계산할 때는 저장된 개별 조건 + 현재 희망가를 쓴다. 계산 기본값으로 빈 조건을 채우지 않는다.
컨시어지와 공유하는 필수 조건·물건 종류 판정은 `candidate_funding.missing_funding_inputs`·`funding_property_type` 한 곳에 둔다.
조회 경로에서 호출하지 않는다. 회귀는 `tests/test_candidate_quick_review.py`, 화면은 `scripts/verify_candidate_quick_review_browser.cjs`다.

**변화 알림함**(2026-11-11)은 새 판단 기준을 만들지 않는다. 분석 만료·원본 변경·매물 7일 재확인·실거래 연결은 각각 기존 `analysis_freshness`·`sourceStatus`·
`needs_confirmation`·`find_trades`를 그대로 쓴다. 조건 계산은 Python `notification_conditions.py`, 저장·읽음·해결은 Spring `NotificationStore`다.
Spring은 넘긴 본인 자료에 없는 ID의 조건을 버리고, 계산 실패를 해결로 처리하지 않는다. 새 실거래는 `first_seen_at` 기준이며 기록 전 거래(`NULL`)를 새 거래로 보지 않는다.
공급·미확인 면적 후보에는 실거래 알림을 만들지 않는다. 메일·푸시 발송은 없다. 회귀는 `tests/test_notification_conditions.py`·Kotlin `NotificationIT`,
화면은 `scripts/verify_notifications_browser.cjs`다. 계약은 [변화 알림함](docs/features/decision.md#notifications)을 따른다.

### 2-13. 매물 거래 상태·자료 시점·확인 출처를 섞지 않는다

사용자 등록 호가·실거래·AVM 추정가는 다른 자료다. 출처와 확인 시각을 유지하고,
원본 관측 실패나 페이지 미노출을 거래 완료로 판단하지 않는다.
변경/관측 이력과 후보의 재검토 상태를 함께 유지한다. 재수집 실패로 마지막 성공 값을 덮어쓰지 않는다.

주소가 같은 광고를 같은 개별 호로 자동 합치지 않는다. 단지 수준 확인과 개별 매물 확인을 구분한다.
권리 원문 PDF는 저장하지 않는다. 후보에는 페이지·문서 지문·명시 발급일과 위험 키워드/금액의 최소 근거만 저장한다.
문서 근거 보관을 확장할 때도 사용자 소유 범위·최소화·보관 정책을 유지하고 원문 자동 영구 저장을 도입하지 않는다.
`identity`의 동·호·층·면적 기준은 기존 매물 payload와 후보 스냅샷에 저장한다. 개별 호는 사용자 입력이며 주소 조회로 확인됐다고 표시하지 않는다.
물건 정보 변경은 이전 분석·선택 이력을 보존하고 재검토한다. 분석의 `expected_inputs`에는 물건 정보도 포함한다.
공급면적을 전용면적으로 AVM에 넘기지 않는다. 선택 필드가 없는 기존 CSV의 면적 기준은 미확인이다.
상태 및 수집 계약은 [매물 등록](docs/features/listings.md#listing-registration)과 [매물 수집](docs/features/listings.md#listing-collection)을 따른다.

주소 기반 등록은 서버가 선택 확인 정보의 서명·사용자·만료와 이름·주소를 대조한다.
`alias`는 선택적인 표시용 별칭이고 AVM 단지 매칭이나 확인된 `name`을 대체하지 않는다.
확인 정보 자체를 DB·이력에 저장하거나 인증 JWT처럼 사용하지 않는다. 기존 JSON에 주소 근거와
별칭을 저장하며 CSV에 새 선택 필드가 없는 입력도 유지한다. [주소 등록 계약](docs/features/listings.md#address-registration)을 따른다.

건축물대장 공개 조회는 Spring `BuildingRegisterService`가 수행한다. 단지·건물·층·호실 면적을 구분하고 첫 부속건물이나 다중 동을 임의로 선택하지 않는다.
동·호는 각각 선택이며 필지·동·호·대장번호를 대조한 전유면적만 사용자가 적용한다. 공용면적을 공급면적으로 합산하거나 자료 생성일을 사용승인일로 대체하지 않는다.
`building_token`은 주소 확인과 별도 서명이며 사용자·필지·입력 동호에 묶이고 저장하지 않는다. 공개 근거만 기존 `address_details.building_register`에 보존한다.
유형·주소·동호 변경 후 이전 결과 적용과 저장 근거를 차단하고 조회 실패에도 직접 입력을 유지한다. [건축물 조회 계약](docs/features/listings.md#building-register)을 따른다.
공공데이터 API 키는 원문과 인코딩 형식을 모두 지원한다. 원문 `+`를 URLDecoder로 공백으로 바꾸면 실제 조회가 거절된다.
Spring `decodeDataGoKey`를 통해 정규화하고 쿼리 값은 한 번 인코딩한다. 키·키 포함 요청 URL을 로그나 검증 아티팩트에 출력하지 않는다.

### 2-14. AVM은 공통 정책을 거치고 결과의 용도를 구분한다

설계 기준은 [PC-AVM-1.0](docs/features/decision.md#valuation-standards), 현재 실행 정책은
**`PC-AVM-1.0-runtime-1`**, 응답 계약은 **`valuation-assessment-1.0`**이다.
Python의 `services/intelligence/schemas/valuation.py`와 `backend/valuation/policy.py`가 공통 원본이다.
공개 `run_appraisal`, 자연어 그래프, `price_analysis_service.analyze_price` 직접 호출에 같은 제한을 유지한다.

| 유형 | 현재 결과와 실행 조건 |
|---|---|
| 아파트 | 개별 호실 범위·전용면적·단지명·주소·기준일 입력 조건 확인 후, 최근 6개월·동일 단지·면적 ±10% 유효 거래 5건 이상이면 비교 엔진 실행(A1). manifest가 A1 혼합을 승인하면 혼합 가격을 쓴다. `market_reference` 또는 `withheld` |
| 아파트 5건 미만 (2026-10-12) | 같은 단지 12개월(A2)·같은 단지 다른 면적 또는 같은 동 유사 단지(A3) 근거로 혼합 AVM의 `model_estimate`(ML 참고 추정). `comparison_eligible=false`. 근거 없음(A4)은 `withheld` |
| 오피스텔·연립다세대·단독/다가구 | 별도 기준·자료 검증 전 `withheld`. 아파트 모델로 대체하지 않음 |
| 상가·업무용 | 현재 월세·운영비·환원율 가정에 따른 `conditional_scenario` 또는 `withheld`. Kotlin `IncomeValuationCalculator`가 계산 |
| 토지 | 주소→PNU→VWorld 4종 자료를 Spring `LandInformationService`가 대조. 공개자료 참고와 누락을 표시하고 시장가격은 산출하지 않음 |
| 공장·창고·미확인 유형·지원 밖 목적 | `unsupported`. 공장·창고 고도화는 사용자 결정으로 보류 |

`partial_reference`는 구성 부분 참고용 계약이며 완성된 별도 가격 엔진이 있다는 뜻이 아니다.
거래일 누락·미래 거래·기간 밖 거래·다른 단지/동/구·면적 불일치·해제·중복은 아파트 사례에서 제외한다.
5건 기준은 초기 서비스 출력 정책이다. 정확도 보장이나 법정 기준으로 설명하지 않는다.
동·호는 선택이며 사용자 입력을 공식 호실 확인으로 승격하지 않는다. 단지·면적형 참고와 개별 호 식별을 구분한다.

- `valuation_context`는 범위·면적 기준·거래 유형·동·호를 전달한다. 기존 `area_sqm`의 전용면적 계약은 유지하되
  명시된 `unknown`·`supply`를 전용으로 덮어쓰지 않는다. 원본/후보의 `building_dong`·`unit_number`를 분석의 `dong`·`ho`로 매핑한다.
- `valuation`에는 대상·기준일·입력 지문·자료 점검·선택/미사용 방법·버전·제약·다음 행동을 저장한다.
  기존 이력·후보 JSON을 사용하며 새 테이블이나 Python 중복 저장 경로를 만들지 않는다.
- `CaseStore.linkAnalysis`의 후보 소유자·주소/면적·지원하는 세부 유형·저장된 동호 대조와
  `expected_inputs` 동시 변경 검사를 유지한다. 원본/후보 변경 시 분석을 `stale`로 바꾸고 이전 근거·선택 이력을 보존한다.
- `comparison_eligible=false` 또는 조건부·공개자료·부분 참고·보류·미지원 결과는 시장가격 차이와 가격 체크리스트 완료에 쓰지 않는다.
  `market_reference`도 케이스의 유효기간·신뢰도·자료 기준을 따로 통과해야 한다. 기준 버전 없는 이전 기록은 보존하며 새 기준 통과로 변경하지 않는다.
- 환원율은 사용자 가정이다. 운영비 미입력을 0으로 처리하거나 NOI가 0 이하일 때 자산 가치를 0원으로 확정하지 않는다.
  토지대장의 현재 면적과 특성 기준연도의 면적을 섞지 않는다. 동일 연도 특성 면적×공시지가는 **공시 참고 총액**이다.
  제거한 고정 임대료·운영비 15%·상업/업무 건물 30/40% 가산·토지 배수·개발 키워드 가산을 복구하지 않는다.
- 가격 범위는 기존 규칙의 참고 구간, 수익 범위는 가정별 시나리오다. 보정된 통계적 예측구간이라고 표시하지 않는다.
  LLM은 입력 해석·설명에 사용하고 근거 없는 가격을 만들게 하지 않는다.
- **ML(CatBoost)은 아파트 혼합 AVM(R-APT)에만 쓴다** (2026-10-12 사용자 결정으로 이전 "운영 연결 금지" 규칙을 바꿈).
  `backend/valuation/apartment_avm.py`는 시간 분할 평가 후 `avm-segment --final`로 만든 `data/models/r-apt`
  (manifest `deployment=service`, 파일 해시 검증)만 읽고, 없거나 실패하면 기존 규칙으로 처리한다. 다른 유형·A4의 대체로 쓰지 않는다.
  A1(공개 기준 충족)에는 manifest `a1_hybrid_approved=true`일 때만 혼합 가격을 쓴다. 처음 산출물은 두 기간 평가에서 기존 규칙보다
  일관되게 낫지 않아 `false`였으나, 시점 보정 V4 반영 후 12개월 롤링 평가(운영 규칙 대비 MAPE 5.48%→4.91%, 사전 기준 전부 통과)로 `true`가 됐다(2026-10-12).
  이후 공시가격 변수 산출물(2026-10-24)과 매달 재학습(2026-11-01 볼륨 모델)도 `true`다. 승인 여부는 매달 판정이 바꿀 수 있으므로 현재 값은 manifest로 확인한다. `model_estimate`는 시장가격 비교·가격 체크리스트 완료에 쓰지 않는다(Kotlin `limitedValuation` 포함).
  혼합 AVM 구간은 검증 구간 잔차의 분위수로 정한 참고 구간이다(`interval_basis=calibrated_holdout_quantiles`). 재학습·교체 시 같은 평가를 다시 통과한다.
- **아파트 혼합 AVM은 매달 재학습한다** (2026-10-12, `backend/tools/retrain_apartment_avm.py`, Compose `avm-retrain` 유지보수 서비스).
  새 완결월이 생기면 12개월 롤링 평가 → `rolling_avm.ACCEPTANCE` 판정 → ML 참고 추정 기준 통과 시에만 교체하고, A1 승인은 그 달 판정을 따른다.
  완결월은 신고 기한(계약 후 30일) 때문에 **2개월 전 달**이며 `transaction_store`의 완결 월과 같다. 직전 달로 되돌리지 않는다(2026-11-01 재학습이 덜 찬 10월을 썼다).
  교체 모델은 볼륨 `avm_models`(`AVM_APARTMENT_LIVE_DIR`)에 두고 이전 모델은 `history/`, 판정 보고서는 `reports/`에 남긴다.
  볼륨이 비면 이미지의 `data/models/r-apt`를 쓴다. 판정 기준을 바꾸려면 결과를 보기 전에 바꾸고 그 사실을 문서에 남긴다.
- **아파트 비교사례 시점 보정은 단지·면적대 고정효과 지수 + 최근 3개월 추세 연장(V4)이다** (2026-10-12, `backend/valuation/time_index.py`).
  사전 기준 비교에서 이전 운영 방식(부동산원 지수 + 미공표 구간 월 0.3%)보다 MAPE·편향이 낮았다. 지수를 만들 수 없으면 부동산원 방식으로 처리한다.
  혼합 모델의 비교사례 변수도 같은 지수를 쓴다. 지수를 바꾸면 모델을 다시 학습해야 한다(학습·운영 변수 불일치 방지).
- **아파트 혼합 AVM은 공동주택 공시가격(호별) 상대값 변수를 쓴다** (2026-10-24, `backend/valuation/official_price.py`).
  공표 시점(4월 말)을 지켜 이미 공표된 연도만 쓰고, 공시가격으로 가격을 직접 만들지 않는다. 운영 조회는 지번을 읽어야 PNU를 만들 수 있다
  (빠지면 변수가 전부 결측이 되어 학습과 다른 입력이 된다 — 실제 결함). 층을 모르면 입력 호수에서 읽고, 없으면 비교사례 중앙 층을 가정해 근거에 남긴다.
  사용자 입력 동·호는 공시가격 호실 조회에만 쓰며 공식 호실 확인으로 표시하지 않는다.
- **실거래 기반 가격은 과거 거래 근거다.** 화면 명칭은 "최근 실거래 기준 참고가"이며 "추정 시장가치"·현재 시세처럼 표시하지 않는다.
  가격 결과에는 `valuation.evidence_window`(근거 거래 수·기간·기준일까지 경과일·시점 보정 평균 %)와 신고 지연·시장 변동 경고
  (`PastTradeNotice`)를 가격 바로 아래에 함께 보여준다.

화면의 `ValuationAssessmentCard`·`ValuationSupportReport`·`DecisionAxisCard`는 이 저장 계약을 표시한다.
API 변경 시 `web/src/lib/valuation.ts`·`api.ts`·`types.ts`와 `contracts/v1/`를 함께 갱신한다.
회귀는 `tests/test_valuation_policy.py`·`tests/test_valuation_support.py`, Kotlin 저장 검사는
`services/platform/src/test/kotlin/kr/propertyconcierge/core/store/ValuationEvidenceIT.kt`, 화면 검사는
`scripts/verify_valuation_support_browser.cjs`다. 상세 입력·제약은 [적용 계약](docs/features/decision.md#valuation-implementation)을 따른다.

### 2-15. 오류 보고와 보안 헤더의 경계를 유지한다 (2026-11-11, 2026-12-19 갱신)

`SENTRY_DSN` 하나로 Spring·Python API·작업 실행기·웹 화면 오류를 보고하며, 비어 있으면 어디서도 초기화하지 않는다.
- Spring `ErrorReportingResolver`는 응답을 바꾸지 않고(null 반환) 5xx·예상 밖 예외만 보고한다. 4xx(입력·권한·없는 자료)는 보고하지 않는다.
  자동 설정 `sentry-spring-boot-starter`로 바꾸지 않는다 — 기본값이 4xx `ApiFailure`까지 오류로 보낸다. `isSendDefaultPii = false`를 유지한다.
- Python(API·작업 실행기)은 `api/error_tracking.py` 한 곳에서 초기화한다. **sentry-sdk 3은 `send_default_pii`를 없애고 `data_collection`으로 바꿨다**
  (옛 옵션을 넘기면 TypeError로 기동 실패 — 2026-12-19 PR #42에서 발견). 3의 기본값은 요청 본문·헤더·쿠키·질의 문자열·사용자 정보·LLM 입출력·DB 쿼리·
  스택 변수를 모으므로 `data_collection`에서 모두 끈다. 항목을 켜거나 옛 옵션으로 되돌리지 않는다.
  CI에는 DSN이 없어 기동 경로가 실행되지 않으므로 가짜 DSN으로 실제 init을 하는 `tests/test_error_tracking.py`를 지우지 않는다. sentry 주 버전을 올리면 이 테스트로 먼저 확인한다.
- 화면 오류는 `/api/client-errors`(Spring)로 보낸다. 브라우저에 Sentry SDK·DSN(`NEXT_PUBLIC_*`)을 두지 않는다. 경로의 ID·질의 문자열과 문구의 이메일을 가리는
  `ErrorReporter.clientRoute`·`clientMessage`를 우회하지 않으며, 요청 본문·쿠키·IP를 보고에 넣지 않는다.
- 화면 CSP는 `web/next.config.ts`에서 외부 출처를 모두 막는다. 외부 스크립트·이미지·API를 쓰려면 출처를 명시적으로 추가하고, `*`·`https:` 전체 허용을 넣지 않는다.
  nonce 방식으로 바꾸면 모든 화면이 동적 렌더링이 되므로(3-4 영역) 별도 결정 없이 바꾸지 않는다. HSTS는 HTTPS인 운영 Caddy에만 둔다.
- 운영 알림(`operations-monitor` → `OPS_ALERT_WEBHOOK_URL`)은 연속 확인·마지막 알림 기록으로 중복을 막는다. 웹훅 주소(토큰 포함)를 로그에 남기지 않는다.

회귀는 Kotlin `ErrorReportingTest`·`ClientErrorIT`, Python `tests/test_error_tracking.py`·`tests/test_operational_alerts.py`다. 운영 절차는 [오류 추적·운영 알림](docs/operations.md#administration-오류-추적운영-알림보안-헤더)을 따른다.

### 2-16. 공개 전 운영 기본값을 되돌리지 않는다 (2026-11-14)

- **AI·분석 요청은 로그인 필수이고 사용자별 하루 한도가 있다.** Spring `AiQuota`가 기능별(상담·컨시어지 50, 시세추정 30(한 번에 검토 포함), 추천·비교 30, 권리 20)
  접수 건수를 한국 날짜 기준 Redis에 센다(`AI_DAILY_LIMIT_<기능>`로 조정). 비로그인 허용이나 IP 제한만으로 되돌리면 유료 모델 비용을 막을 수 없다. 회귀는 Kotlin `AiQuotaIT`.
- **가상 매물 도구는 운영 빌드에서 숨긴다**(`web/src/lib/features.ts`, `/comparison`은 `/cases`로 이동). 개발 서버·CI에서는 보인다. 가상 매물을 실제 후보처럼 보이게 하지 않는다.
- **작업 실패 문구는 `api/user_errors.py`를 거친다.** 노드 이름·예외 원문을 화면에 보내지 않고 오류 로그에 남긴다. 회귀는 `tests/test_user_errors.py`.
- **서비스 컨테이너는 `TZ=Asia/Seoul`로 실행한다**(Compose). 저장 시각 문자열과 `date.today()` 기준일이 한국 날짜가 된다. 이전 기록은 UTC 문자열로 남아 있다.
  알림 시각은 시간대 포함 ISO라 영향이 없다. 테스트 실행기(`run_spring_tests`·Testcontainers)는 Compose를 쓰지 않아 기존과 같다.
- **개인정보처리방침(`web/src/app/privacy/page.tsx`)은 실제 수집·외부 전송과 맞춘다.** 새 수집 항목·외부 서비스를 추가하면 방침부터 고친다.
  2026-11-14 개정안은 법률 검토 전 초안이며, 설정한 AI 제공자·백업 보관 기간(`BACKUP_RETENTION_DAYS=14`)과 일치해야 한다.
- **운영에서는 LangSmith 추적을 끈다(2026-11-15).** 추적은 LLM 입력·출력(상담 질문·대화 맥락)을 국외로 보내는데 방침에 없다.
  `compose.production.yml`·`compose.vercel.yml`이 Python 서비스 전체에서 라이브러리가 읽는 네 이름(`LANGSMITH_TRACING_V2`·`LANGCHAIN_TRACING_V2`·`LANGSMITH_TRACING`·`LANGCHAIN_TRACING`)을
  `LANGSMITH_PRODUCTION_TRACING`(기본 `false`)으로 고정한다. 한 이름만 고정하면 `.env`의 다른 이름으로 켜진다. 값을 코드에서 바꾸지 않는다 — 라이브러리가 환경변수를 캐시한다.
  운영에서 켜려면 방침 5·6항부터 고친다. 회귀는 `scripts/check_compose_contract.py`(기본 꺼짐·켜기 선택). Tavily 웹 검색(주소 검색어)은 방침에 적었다.
- **DB 이미지는 버전·OS를 고정하고 테스트와 같게 둔다(2026-11-15).** `pgvector/pgvector:0.8.7-pg15-bookworm`을 서비스 DB·정기 백업·Kotlin `PlatformTestRuntime`이 함께 쓴다.
  `latest` 태그로 되돌리지 않는다(이전 `ankane/pgvector:latest`는 2023-10 빌드에서 멈춰 있었다). PG 주 버전이나 Debian 계열을 바꾸면 기존 볼륨을 그대로 쓸 수 없거나
  문자 정렬 인덱스를 다시 만들어야 하므로 덤프·복원 계획과 함께 바꾼다. 절차는 [DB 이미지 교체](docs/operations.md#db-image-upgrade).
- **정기 백업은 시작할 때마다 뜨지 않는다(2026-11-15).** `run_scheduled_backup.sh`는 시작 시 남은 `.partial`을 지우고, `backup-status.json`의 마지막 성공이 주기 안이면 기다린다.
  시작 즉시 백업으로 되돌리면 Docker 재시작마다 전체 백업이 쌓인다(2026-11-14 40분에 24회). 유지보수 프로필 서비스도 업데이트 때 함께 다시 만든다(운영 문서 배포 절차 9).

---

## 3. 실측으로 확인한 함정

여기 적힌 것들은 전부 **실제로 재현해서 확인한 것**이다. 추측이 아니다.

### 3-1. pydantic 은 모르는 필드를 조용히 무시한다

```python
AppraisalResult(judgement="저평가")   # judgement 는 존재하지 않는 필드 — 오류 없이 버려짐
```

`AppraisalResult` 에서 제거된 `judgement` · `gap_rate` 를 테스트가 계속 넘기고 있었고,
**아무것도 검증하지 않으면서 통과하는 상태**였다. 스키마를 바꾸면 테스트도 함께 갱신할 것.

주거용 `report_node`의 `report_output`은 `AppraisalReport` 객체다. 원시 dict로 인덱싱하지 말고
속성이나 `model_dump(mode="json")` 직렬화 경계에서 검사한다. 참고자료 경로의 dict 응답과 구분한다.

### 3-2. `create_all` 은 멀티 프로세스에서 경합한다

빈 DB에 4개 워커를 동시에 붙이면 **매번** 3개가 죽는다. 예상과 달리 테이블
(`ProgrammingError` / DuplicateTable)뿐 아니라 **SERIAL 컬럼의 시퀀스에서도
`IntegrityError` / UniqueViolation** 이 난다. 두 예외를 모두 잡아야 한다
(`services/intelligence/db/base.py` 의 `init_db()` 참고).

### 3-3. Next.js 16 · React 19

- **`middleware.ts` 가 아니라 `proxy.ts`** 다. Next 16에서 이름이 바뀌었다(`src/proxy.ts`).
- `web/AGENTS.md` 의 경고대로, 코드 작성 전 `web/node_modules/next/dist/docs/` 를
  확인할 것. 학습 데이터와 다르다.
- **effect 안에서 동기 `setState` 금지** (`react-hooks/set-state-in-effect`). CI 린트가 잡는다.
  - sessionStorage 읽기는 반드시 `web/src/lib/sessionStore.ts` 의
    `useSessionValue` / `setSessionValue` / `removeSessionValue` 를 쓴다.
    raw `sessionStorage.setItem` 으로 쓰면 구독자가 갱신되지 않는다.
  - 마운트 시 fetch는 `await` 이후에 setState 하고 취소 플래그를 둔다.
  - 경로 변경 시 상태 초기화는 `key` 기반 재마운트로 한다 (`Navbar.tsx` 참고).

### 3-4. 클라이언트 전용 값 때문에 페이지 전체를 비우지 말 것

`if (value === undefined) return null` 로 페이지를 통째로 막으면 **SSR이 빈 셸로 내려간다**
(`/appraisal` 이 20.6KB → 16.5KB 로 줄고 본문이 사라졌던 실제 회귀).

대신:
- 파생 값으로 처리 (`typed ?? seed ?? ""`) — `appraisal/page.tsx`
- 또는 `key` 로 재마운트 — `simulation/page.tsx`

`/report` · `/comparison` 은 예외적으로 게이트를 쓴다 — 이전에 "결과 없음"이 한 번 그려졌다
사라지는 깜빡임이 있었고, 빈 화면이 잘못된 내용보다 낫다고 판단했다.

### 3-5. 시드 값 삭제는 언마운트에서

프리필 값(`heroQuery`, `simFromListing`)을 마운트 시점에 지우면, 파생 값/`key` 가 즉시
바뀌어 **입력이 스스로 비워진다**. 반드시 `useEffect` cleanup 에서 지울 것.

---

## 4. 개발 환경 (이 저장소 특이사항)

WSL과 Windows가 섞여 있다. 툴별로 위치가 다르니 주의.

| 대상 | 위치 | 비고 |
|---|---|---|
| Python venv | `venv-wsl/` (WSL 전용) | `bin/pip` 의 shebang이 깨져 있음 → **`./venv-wsl/bin/python -m pip`** 로 실행 |
| node · npm | **Windows 쪽만** 존재 | WSL 에는 없다. `npx next build` 는 WSL에서 되지만 `node script.js` 는 PowerShell로 |
| docker | WSL에서 사용 가능 | 컨테이너: `property_concierge_pgvector`, `property_concierge_redis` |

WSL의 `127.0.0.1` 과 Windows의 `127.0.0.1` 은 **다른 네트워크 네임스페이스**다.
Windows에서 띄운 서버를 WSL curl로 때리면 연결되지 않는다.

---

## 5. 명령어

```bash
# ── 백엔드 ──────────────────────────────────────────────
sh scripts/compose.sh local build api                   # 테스트 스키마용 Alembic 이미지
sh scripts/run_platform_tests.sh                       # Kotlin 단위 + 전용 저장소 통합
sh scripts/compose.sh dev up -d pgvector redis          # DB·캐시 먼저

./venv-wsl/bin/python scripts/run_isolated_tests.py tests/ -q

# 위 Python 회귀와 순서대로 실행 (동일 테스트 DB/Redis를 초기화함)
./venv-wsl/bin/python scripts/run_spring_tests.py --browser --browser-script verify_valuation_support_browser.cjs

# API/응답 계약 변경 후 생성 → 차이 검토 → 일치 검사
./venv-wsl/bin/python scripts/export_service_contracts.py
./venv-wsl/bin/python scripts/export_service_contracts.py --check

alembic -c services/intelligence/alembic.ini upgrade head                          # 마이그레이션 적용

# ── 프론트엔드 ──────────────────────────────────────────
cd web
npx tsc --noEmit    # 타입 체크
npm run lint        # ESLint (set-state-in-effect 등)
npm run build       # 프로덕션 빌드

# ── 전체 실행 ───────────────────────────────────────────
sh scripts/compose.sh dev up --build                     # 개발 (override 명시 병합)
sh scripts/compose.sh local up -d --build   # 운영 (override 배제)

# ── 백업 ────────────────────────────────────────────────
./scripts/backup_db.sh
./scripts/restore_db.sh backups/property_concierge_<타임스탬프>.dump
```

**CI**(`.github/workflows/ci.yml`)는 세 job을 병렬 실행한다:
- `test` — PostgreSQL·Redis 서비스 컨테이너 + `alembic -c services/intelligence/alembic.ini upgrade head` + `pytest` + 오프라인 평가.
- `frontend` — `tsc --noEmit` + `npm run lint` + `npm run build`
- `spring` — 먼저 Kotlin의 단위·전용 Testcontainers 저장/권한/롤백 검사를 실행한다. 이어서 별도 API·작업 실행기를
  띄우고 서비스 계약·계산·프록시와 브라우저 흐름 12종(2026-11-11 후보 한 번에 검토·변화 알림함 추가)을 검증한다. Kotlin JUnit XML·로그도 아티팩트로 보관한다.
  주소 등록·선택 별칭·매물 변경 재검토를 포함하며 결과 JSON과 화면 이미지를 아티팩트로 보관한다.

**동작·API 변경 후에는 양쪽을 모두 돌려볼 것.** 백엔드만 고쳤다고 프론트가 안전한 게 아니다
(API 응답 형태가 바뀌면 `web/src/lib/api.ts` 의 타입도 함께 고쳐야 한다).
문서만 바꾼 경우에는 참조 경로·계약 이름·검증 기록·diff를 확인하고 서비스 실행 검증을 새로 했다고 기록하지 않는다.

WSL에서 테스트 인프라 주소가 필요하면 현재 컨테이너 연결 정보를 확인해 `TEST_POSTGRES_HOST`·
`TEST_REDIS_URL`(DB 15)을 지정한다. 이전 세션의 Docker IP를 영구 설정으로 복사하지 않는다.
로컬 기동 확인은 웹 `http://localhost:3002`, Spring `http://localhost:8002/health`·`/ready`다.
`/health`만으로 의존성 정상 여부를 단정하지 않는다. `/ready`와 작업 실행기 상태도 확인한다.

현재 실행 중인 로컬 서비스의 후보 흐름 확인은 저장소 루트의 **PowerShell**에서 실행한다:

```powershell
node scripts/verify_candidate_funding_browser.cjs
node scripts/verify_decision_assessment_browser.cjs
```

이 브라우저 검증은 연결한 API에 임시 계정과 데이터를 만들고 종료 시 삭제한다.
격리 DB 보호가 적용되는 pytest와 구분할 것. 명령 뒤에 API 주소를 주면 개발 프론트엔드를
따로 띄우는 모드로 실행한다. 로컬 통과와 원격 GitHub Actions 완료는 별도로 기록한다.

---

## 6. 코드 컨벤션

- **주석·문서는 한국어.** 기존 코드 톤을 따를 것.
- **주석은 "무엇"이 아니라 "왜"를 적는다.** 특히 되돌리기 쉬운 결정에는 이유를 남긴다.
- 프론트엔드에 `any` · `@ts-ignore` 를 쓰지 않는다 (현재 0건).
- 금액 단위는 **원(int)**, 면적은 **㎡(float)**.
  예외: `services/intelligence/backend/models.py` 의 `ValuationResult` 는 만원 단위 — 리포트 생성 시 변환한다.
- 파일명은 구체적으로. `report.py` · `utils.py` 같은 흔한 이름은 외부 패키지와 충돌한다
  (실제로 겪어서 `appraisal_report.py` 로 바꾼 이력이 있음).

---

## 7. 제품상 알아둘 것

기능을 고칠 때 **사실과 다르게 말하지 않도록** 알아둬야 하는 것들.

- **샘플 매물추천·비교 도구는 개발용 가상 데이터**(`data/sample_listings.csv`, 43건)를 쓴다.
  매물 보관함과 매수 케이스는 사용자 제공 매물과 저장된 분석을 사용한다. 출처·확인 시각을
  표시하지만 실호가를 서비스가 독립 검증한 것은 아니다. **시세추정은 국토부 실거래가 실데이터**를 쓴다.
  동네 탐색의 실거래 기반 단지 추천은 현재 거래 가능한 개별 매물 목록이 아니다.
- 다섯 판단 축의 `등록 자료 확인`은 기록된 기준을 비교할 수 있다는 뜻이다. 통근·학군·소음·주차,
  문서 발급일·페이지 근거·개별 호의 동일성을 확인하지 못했다면 그 한계를 표시한다.
  거래 준비 작업을 완료해도 실제 계약·잔금·등기까지 완료된 것으로 설명하지 않는다.
- **AVM 신뢰도 편차가 크다.** 백테스트(서초구 434건) 실측 기준 동일 단지 매칭은
  ±10% 적중률 69~84%지만 **동일동·구 매칭은 8~33%** 다.
  신뢰도는 이 실측치를 블렌딩해 하향 보정된다(`services/intelligence/backend/confidence.py`).
  이 과거 기록을 현재 `PC-AVM-1.0-runtime-1`의 정확도나 전국 성능으로 인용하지 않는다.
- **아파트 혼합 AVM(R-APT)의 현재 평가 기록**은 `services/intelligence/evaluation/README.md`의 R-APT 절이다. 서울 25개 구 12개월 롤링 평가로
  A1 혼합이 승인됐고 A2·A3는 ML 참고 추정(`model_estimate`)으로 쓴다(2-14). 아래 `avm-compare` 기록은 그 이전의 단독 CatBoost 비교다.
- **CatBoost 단독 모델은 오프라인 후보 모델이다.** `evaluation avm-compare`는 시간 분리한 아파트 거래에서 기존
  `residential_agent` 재생과 비교한다. 정답 가격·단가를 특성에 넣거나 최종 평가를 early stopping에 사용하지 않는다.
  서비스 기준선을 자동 교체하지 않는다. 첫 비교는 기준 미달이며 결과를 보고 튜닝하면 이후 기간으로 다시 검증한다.
  학습용 `requirements-ml.txt`는 평가/CI에 설치하고 모델·거래별 보고서는 `evaluation-results/`에 보관한다.
  `production_avm.py`는 공통 출력 제한 이전 주거 에이전트 기준선을 재생한다. 새 정책의 보류율·오차 평가는 후속이다.
- **기존 비교 엔진의 주거·토지 시점수정 코드는 R-ONE 지수를 사용한다.** 현재 토지 공개정보와 상업·업무
  입력 임대료 시나리오는 이 시점수정으로 시장가격을 계산하지 않는다. 산업용 공개 실행은 차단돼 있다.
- **LLM 제공자와 모델은 역할별 설정을 따른다.** `.env.example`·실행 코드와 현재 설정을 확인한다.
  과거 대화의 free 모델 전용 요청 이후 유료 크레딧 사용으로 변경됐으므로 free 전용 제한을 임의 복구하지 않는다.
  키 값은 문서·로그에 기록하지 않는다. LLM 제공자를 바꾸는 일과 CatBoost 가격 모델을 운영 승인하는 일은 별개다.
- **의도분석의 `clarification_question` 은 사용자에게 노출되지 않는다.**
  내부 재분석 루프(최대 2회)에만 쓰이고, 그래도 부족하면 오류로 끝난다.
  "사용자에게 보완 질문을 던진다"고 설명하면 사실과 다르다.
- 시세추정은 **AVM 기반 참고용 분석**이며 「감정평가 및 감정평가사에 관한 법률」에 따른
  감정평가가 아니다. UI·문서에서 이 고지를 빼지 말 것.
- **비밀번호 재설정 메일은 아직 실제로 발송되지 않는다.** `RESEND_API_KEY` 가 비어 있으면
  Spring `PasswordResetMail`이 **서버 로그에 재설정 링크를 출력**한다(의도적 폴백 — 로컬·CI가
  외부 메일 서비스에 의존하지 않게 함). 실발송하려면 Resend 계정 + 도메인 인증(SPF/DKIM)이
  필요하고 아직 하지 않았다. "메일이 나간다"고 설명하면 사실과 다르다.
- **재설정 요청 응답은 계정 존재 여부와 무관하게 항상 동일하다**(`_RESET_GENERIC_RESPONSE`).
  가입 여부를 알려주면 계정 열거(account enumeration)가 된다. "없는 메일입니다" 같은
  친절한 안내로 바꾸지 말 것.

---

## 8. 다음 작업과 현재 알려진 부채

**직전 합의에서 이어갈 순서**

1. 새 `PC-AVM-1.0-runtime-1`을 실제 아파트 거래로 평가한다. 기존 기준선·후보 모델과 같은 시점 분할에서
   가격 산출률/보류율, 산출된 표본의 MAPE·±10% 적중률, 지역·가격대별 편차를 함께 기록한다.
   보류를 정답·0원으로 처리하거나 산출 성공 건만으로 전체 품질을 높게 보고하지 않는다.
   (2026-10-12~24: **서울 25개 구 아파트**는 12개월 롤링 평가로 수행했다. 다른 지역·유형과 신고 지연을 재현한 시점 기준 평가는 남아 있다.)
2. 오차·보류 원인을 단지 식별·주소·면적·거래 신선도·표본 부족으로 나눠 데이터와 비교 기준을 개선한다.
   CatBoost는 기존 기준선을 넘는 별도 검증을 통과한 뒤 적용 범위를 결정한다. 평가를 보고 튜닝했으면 이후 기간으로 다시 확인한다.
   (2026-10-12: A2·A3 ML 참고 추정 연결, V4 시점 보정 후 A1 혼합 승인. 2026-10-24: 공시가격 변수 채택. 이후 판정은 매달 재학습이 한다.)
3. 대표 아파트의 등록 → 실제 AVM → 자금 → 비교 → 선택 → 변경 재검토 → 복원을 연결하고,
   연결 성공과 시장가격 정확도를 별도로 평가한다. 비아파트는 유형별 자료·정답셋·평가 기준을 확보한 순서로 확대한다.

공장·창고의 설비/원가 확대, 독립 모바일 앱, Marketplace는 이번 구현 완료 범위가 아니다.
새 사용자가 다른 작업을 지시하면 그 범위를 따르고, 위 목록을 이미 실행한 작업으로 설명하지 않는다.

**코드 쪽**
- **프론트엔드 단위 테스트 0건.** CI에는 타입체크·린트·빌드와 브라우저 흐름 12종이 있다.
- 후보 → 자금 화면의 입력 전달·저장·새로고침과 판단 축 표시는 브라우저로 검증했다.
  홈 → `/appraisal`, 샘플 추천 → `/simulation`의 프리필은 별도 브라우저 검증이 필요하다.
- 실제 AVM과 권리 PDF까지 연결한 전체 흐름의 품질 검증은 아직 별도 작업이다.
  가상 텍스트 PDF의 실제 판독·페이지 근거·후보 저장은 `verify_property_evidence_browser.cjs`로 검증하지만 실제 발급 문서의 정확도 실적은 아니다.
  현재 검증 범위와 최신 기록은 [의사결정 검토 문서](docs/features/decision.md#decision-assessment-검증-범위)를 따른다.

**운영 쪽 (배포 전에 해야 하는 것)**
- **공개 서버·도메인의 HTTPS 운영은 미적용.** Caddy·운영 배포 설정은 준비했지만 실제 도메인
  인증서·외부 접속·프록시 IP 신뢰 설정을 확인해야 한다(2-5, `docs/operations.md#administration`).
- **Resend 도메인 인증 미완료** — 위 7절 참고. 그 전까지 재설정은 운영자가 로그의 링크를
  수동 전달하는 방식으로만 가능하다.
- **Google OAuth 리다이렉트 URI 가 localhost 로만 등록**되어 있다. 실도메인 등록 필요.
- **오류 추적·외부 알림은 코드만 준비됐다(2026-11-11).** 실제 Sentry 프로젝트 DSN과 알림 웹훅을 운영 `.env`에 넣고 수신을 확인해야 한다.
  백업의 서버 밖 보관(다른 저장소 복사)은 아직 없다.
- **국토부 API 지역 시딩은 서울 25개 구 매매 거래에 적용했다.** 매물 원문은 정기 수집하지 않는다. 로컬 Docker의 실거래 갱신은 2026-09-27에 `transaction-refresh` 유지보수 프로필을 활성화했다. 다른 배포 환경에서는 별도로 활성화해야 한다.

**제품 쪽**
- 자체 대규모 활성 매물 DB·공식 공급 제휴는 없다. 초기 핵심 흐름은 사용자 직접 등록을 기반으로 하며,
  샘플 추천과 실제 사용자 후보를 구분한다. 비공식 포털 수집에 제품 전체를 의존하지 않는다.
- 주소·부동산 객체 연결, 원자료 근거, 실제 아파트 전체 흐름 평가가 1단계의 남은 우선 작업이다.
  모바일 앱·Marketplace·자동 개인화·실제 거래 당사자 연결은 후속 계획이다.

---

## 9. 작업 이력 — 지금 구조가 된 이유

새로 합류한 사람이 "왜 이렇게 복잡한가"를 되묻지 않도록 남긴다. **각 항목은 위 2·3절의
어느 규칙이 왜 생겼는지**를 가리킨다.

### 초기 → 현재

1. **n8n 워크플로 프로토타입**으로 가설을 검증한 뒤, 분기·재시도·상태 관리가 노드 그래프에서
   감당이 안 되어 **LangGraph 파이프라인 4종**으로 재작성했다.
2. 인증을 붙이면서 **SQLite** 로 시작 → 멀티 워커 배포를 전제하자 상태 공유가 깨져
   **PostgreSQL + Redis 로 전면 이전**했다 (2-1).
3. 실서비스 준비 점검을 하며 보안·운영 항목을 순차 처리: 시크릿 분리(2-4) → 백업 스크립트 →
   멀티 워커(3-2) → 운영/개발 compose 분리 → Sentry → Alembic(2-2).
4. 계정 관리로 **비밀번호 재설정 + 세션 무효화**(2-7), 외부 도메인 배포를 위해
   **프록시 헤더**(2-5) 와 **쿠키 SameSite**(2-8) 를 정리했다.
5. 2026-10-01, **사용자 매물의 의사결정 지원**을 첫 개발 범위로 확정했다. 취득 후 주택 수와
   비상자금 적용을 통일하고 후보별 저장 조건을 유지했다(2-12). 미확인 자료가 검토 완료로 보이지 않도록
   다섯 판단 축의 공통 계약을 도입해 후보 비교와 매수 검토 요약에 함께 적용했다(2-11).
   기존 매물·케이스 모델을 재사용하고, 모바일 앱 개발은 후속 단계로 남겼다.
6. 일반 백엔드·저장·고정 계산을 **Kotlin + Spring Boot**, AI·데이터를 **Python**으로 분리하고
   폴더를 서비스 책임 중심으로 정리했다. 언어별 루트 폴더나 대체된 Python 저장/인증 코드를 복구하지 않는다(2절).
7. 2026-10-04, 유형별 가치평가 기준을 정리하고 **상업·업무 입력 임대료 시나리오와 토지 공개정보**를 연결했다.
   고정 임대료·토지 배수 등의 근거 없는 대체를 제거했으며 공장·창고 고도화는 보류했다(2-14).
8. 2026-10-05, 공통 AVM 대상·자료 점검·방법 선택·결과 종류·보류·다음 행동을 작업/이력/후보/화면까지 연결했다.
   분석의 범위 불일치와 후보 변경을 검증하며 기존 근거를 보존한다. 새 가격 모델의 운영 배포는 아니다(2-14).

### 최근 인수인계 시점의 검증과 반영 상태

아래는 **2026-10-05에 실행한 결과**다. 2026-10-06에는 지침 문서를 최신화했으며 이 검사를 다시 실행한 것은 아니다.

| 범위 | 확인 기록 |
|---|---|
| Python | 마지막 전체 실행 1,180건 통과·1건 생략·신규 테스트의 객체 접근 오류 1건. 테스트 직렬화 수정 후 정책 검사 25건 통과. 수정 후 전체 재실행 기록은 없음 |
| Kotlin | 단위 48건·Testcontainers 저장/권한/롤백 통합 21건 통과 |
| 서비스 연결 | Spring 계약 18항목·계산 연결 6항목/54조건·프록시 2항목 통과 |
| 격리 브라우저 | 임대료·토지·보류·저장/복원·후보 호실 변경 재검토 7항목 통과. 공공 API는 대역, 계산·작업·저장은 실제 실행 |
| 프론트·계약 | 타입·린트·프로덕션 빌드·내부 명세 일치 검사 통과 |
| 로컬 Docker | API·Spring·작업 실행기·프론트 재빌드/교체. 웹 3002와 Spring 8002 `/ready` 확인. 실제 화면의 보류/저장/복원·비교 제외·모바일 3항목 통과, 임시 계정 삭제 200 |

근거는 `evaluation-results/platform/`, `valuation-support-browser.json`, `valuation-policy-live.json`과
해당 화면 이미지다(뒤의 두 파일도 `evaluation-results/` 아래). 이 폴더는 로컬 생성물이므로 새 체크아웃에 없을 수 있다.
전체 기록은 [검증 상태와 경계](docs/project-handoff.md#검증-상태와-경계)를 따른다.
위 표 자체는 원격 GitHub Actions 결과, 새 정책의 실거래 정확도·보류율, LLM 대화 품질, 전국 데이터 제공률을 검증한 기록이 아니다.
원격 CI는 이후 실행되고 있다(예: 2026-11-08 `00ca6b1` push의 `CI` 워크플로 성공). 원격 결과는 `gh run list`로 확인하고 로컬 통과와 구분해 적는다.
2026-10-03 아파트 300건 비교의 기존 AVM MAPE 12.70%·CatBoost 19.82%도 **이전 기준선의 오프라인 기록**이다.
2026-10-04 VWorld 실제 필지 1건 확인은 별도 기록이며 키 상태·전국 제공률이 현재도 같다고 단정하지 않는다.

### 실제로 잡은 결함 (전부 재현 → 수정 → 검증 순으로 처리)

| 결함 | 어떻게 확인했나 | 규칙 |
|---|---|---|
| IDOR — 남의 이력 전량 조회 가능 | 수정을 되돌려 테스트가 실패하는지 확인 | 2-3 |
| 멀티 워커 `create_all` 경합 | 4워커 기동 시 3개 사망을 3회 재현, 수정 후 5회 검증 | 3-2 |
| 레이트 리밋 XFF 위조 우회 | 3조건 대조 실험 (201 / 429 / 429) | 2-5 |
| 프론트 무한 폴링 | Node 로 4시나리오 검증 후 `AbortController` + 데드라인 도입 | — |
| Alembic 이 RAG 테이블을 drop | 마이그레이션 파일 육안 검토 중 발견 | 2-2 |
| SSR 빈 셸 회귀 (**작업 중 스스로 만든 것**) | 서버 응답 HTML 바이트 수 실측 (20,592 → 16,503) | 3-4 |

### 검증 원칙

이 저장소에서 "고쳤다"는 **재현 → 수정 → 재현 안 됨 확인**까지 끝난 상태를 말한다.
2·3절 수치가 전부 실측인 것도 같은 이유다. 추측을 사실처럼 적지 말 것 — 특히
포트폴리오·이력서용 문서를 만들 때 위 수치를 각색하면 그대로 거짓이 된다.

### 포트폴리오와 외부 참고 자료

포트폴리오 HTML은 사용자 요청에 따라 `docs/portfolio/`에서 원본·이미지·생성기·산출물을 함께 관리한다.
수정·생성 방법은 `docs/portfolio/README.md`를 따른다. `index.html` 직접 수정 대신 `src/`를 수정하고 재생성한다.
기존 바탕화면 문서(`부동산컨시어지_포트폴리오.md`, `포트폴리오_Gamma_프롬프트.md`)는 별도 참고 자료다.

> ⚠️ **`sh scripts/compose.sh dev config` 출력에는 실제 API 키가 그대로 찍힌다.** 로그·이슈·스크린샷에
> 붙여넣지 말 것. 과거 세션 로그에 노출된 적이 있어 해당 키들은 교체 대상이다.
