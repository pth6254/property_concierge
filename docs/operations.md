# 운영·배포·복구·데이터 갱신

관리자 권한, 준비 상태·알림, 백업·배포, 로컬 접속 유지, 작업 복구와 실거래 갱신 절차를 관리한다. 설정 준비와 실제 운영 적용을 구분한다.

[문서 목록](README.md)

- [관리자 화면·감시·백업·검증](#administration)
- [Windows·WSL 접속 유지](#local-runtime)
- [작업 복구와 실행기](#job-recovery)
- [실거래 주기 갱신](#transaction-refresh)
- [아파트 AVM 매달 재학습](#avm-retrain)

<a id="administration"></a>

## 관리자 화면·감시·백업·검증

`OPERATOR_USER_IDS`에 기존 계정의 ID를 지정하고 API를 재시작한다. 미설정이면 운영 API에 접근할 수 없다.
관리자 승격은 이메일 문자열이나 신규 가입 순서로 결정하지 않는다. `admin@admin.com`의 기존 계정에 권한을 지정했으며
ID는 로컬 `.env`에만 저장한다. 로그인 후 메뉴 하단의 **운영 관리**(`/operations`)에서 확인한다.
모든 운영 API는 서버에서 권한을 검사하며 재처리 작업은 생성한 운영자 본인만 조회한다.

<a id="administration-비교-조건추천-자금사용-안내"></a>

### 비교 조건·추천 자금·사용 안내

동네 탐색에서 면적·준공연도 범위·조회 기간을 선택하면 같은 조건의 거래로 통계를 계산한다.
연식이 미상인 거래는 연식 필터를 적용한 집계에서 제외된다. 표본 수준은 거래 건수 기준이며
예측 정확도가 아니다. 5건 미만 지역은 순위 판단 보류로 표시한다. 가격 범위는 25~75% 분포다.
케이스를 연결하면 저장된 예산·면적·연식·기간을 동네와 단지 추천에 함께 사용한다.
조건을 변경하려면 케이스의 공통 매수 조건에서 저장한 뒤 탐색의 조건 적용을 누른다.

단지 추천은 공통 금융 조건과 기존 계산기로 실거래 평균가 기준 필요 현금·월 상환액을 계산한다.
비상자금을 제외하며 자금 부족·월 상환 한도·계산기의 대출 기준 초과를 경고한다.
현금 또는 월 상환 우선순위에서는 해당 부담을 순위에 적용한다. 이 값은 실제 매물 호가나
대출 승인 결과가 아니며 실제 후보 등록에는 사용자가 확인한 면적과 희망가가 계속 필요하다.
케이스 화면의 6단계 안내는 다음 입력·탐색·분석 화면으로 연결되며 거래 안전 판정이 아니다.
관심 지역을 저장할 때도 케이스의 면적·연식 필터를 적용하며, 저장 당시 조건을 통계 스냅샷에 보관한다.

<a id="administration-운영-품질-지표와-사용자-의견"></a>

### 운영 품질 지표와 사용자 의견

운영 관리에 최근 7일 HTTP·작업 실패, 평균 처리 시간, p95 히스토그램 상한과
단계별 고유 사용자 수를 표시한다. HTTP 실패는 5xx, 작업 실패는 완료 상태의 오류 기준이다.
작업 시간은 접수부터 완료까지이며 큐 대기도 포함한다. 요청 본문·IP·주소·실제 URL ID를
지표 키에 넣지 않고 사용자 식별은 해시로 집계한다. Redis 집계는 35일 뒤 만료된다.
단계 집계는 같은 코호트의 전환율이 아니며 지표 기록 실패가 사용자 작업을 실패시키지 않는다.

로그인 사용자는 화면 아래에서 문제·개선 의견을 보낼 수 있다. 개인정보 입력을 피하도록
안내하며 자기 의견만 조회할 수 있다. 운영자는 최근 100건을 접수·검토 중·처리 완료로 관리한다.
의견은 PostgreSQL에 저장하고 계정 탈퇴 시 함께 삭제한다. 외부 메시지를 자동 발송하지 않는다.

<a id="administration-정기-백업https외부-감시"></a>

### 정기 백업·HTTPS·외부 감시

`maintenance` 프로필에 `database-backup`을 추가했다. 기본 하루 간격(`BACKUP_INTERVAL_SECONDS`)으로
DB custom-format 백업을 생성하고 `pg_restore --list`로 파일을 확인한다. 저장 성공 후에만
완성 파일로 교체하며 운영 화면에 마지막 시각·용량·실패·26시간 경과를 표시한다.
목록 읽기 성공은 실제 복원 성공과 다르다. 기존 격리 복원 절차를 주기적으로 수행하고,
백업을 다른 호스트에도 보관해야 한다. 오래된 백업은 `BACKUP_RETENTION_DAYS`에 따라 지운다(배포 절차 8).

호스트 재시작 직후 DB가 기동 중일 때 백업이 실패하고 하루를 기다리던 결함이 있었다(2026-09-30~10-23 실패 28회,
성공 백업 간격 최대 11일). 이제 `pg_isready`로 DB를 기다린 뒤 백업하고, 실패하면 `BACKUP_RETRY_SECONDS`(기본 10분) 뒤 다시 시도하며
실패한 `.partial` 파일은 지운다.

2026-11-15 시작 동작을 고쳤다. 이전에는 컨테이너가 시작될 때마다 바로 전체 백업을 떠서 Docker가 반복 재시작된
2026-11-14 새벽 40분 동안 24회 시도했고, 덤프 도중 종료된 `.partial` 14개(약 0.85GB)가 지워지지 않고 남았다.
이제 시작할 때 남은 `property_concierge_*.dump.partial`을 지우고, 마지막 정기 백업 기록(`backup-status.json`의 성공 시각)이
주기 안이면 남은 시간만 기다린다. 직전 기록이 실패이거나 덤프 파일이 없으면 바로 백업한다. 기준이 운영 감시와 같은 기록 파일이라
수동 백업(`backup_db.sh`) 때문에 정기 백업이 미뤄져 26시간 경과 알림이 나는 일은 없다. 확인은 실제 백업 이미지에서 가짜 `pg_*`로
8가지 조건(부분 파일 정리·주기 안 대기·실패 직후·오래된 기록·덤프 없음·미래 시각·잘못된 주기·14일 정리)을 실행했다.

**복구 리허설:** `bash scripts/restore_db.sh --check backups/<덤프>.dump`는 서비스 DB를 바꾸지 않고 점검용 DB
`real_estate_restore_check`에 복원해 주요 테이블 건수를 서비스 DB와 나란히 보여주고 지운다. 2026-10-24 로컬 기록:
99MB 덤프 복원 30초, users·transactions(299,304)·legal_regions(20,560) 등 일치(공시가격은 백업 이후 수집분만 차이).
운영 서버에서도 배포 전과 정기적으로 실행한다.

```bash
sh scripts/compose.sh dev --profile maintenance up -d database-backup
# 도메인 DNS와 공개 서버가 준비된 후 development override 없이 실행
sh scripts/compose.sh production --profile maintenance up -d --build
```

운영 파일은 Caddy HTTPS와 같은 출처 API를 제공하고 API 직접 노출을 제거한다.
`SERVICE_DOMAIN`이 필요하다. Spring은 고정 gateway IP만 신뢰하고 Python의 `FORWARDED_ALLOW_IPS`는 고정 Spring IP만 신뢰한다.
로컬 웹 3002도 Caddy를 통과하며 `/api/*`를 Spring으로 전달한다. Next 서버의 내부 요청 대상도 Spring이다.
이 파일 작성만으로 공개 서버·DNS·인증서 발급이 완료되는 것은 아니다.

호스트 밖에서 `python scripts/check_external_readiness.py --url https://실제도메인/ready`를 실행한다.
웹훅을 설정한 경우에만 상태 전환 알림을 보내며 URL과 토큰은 로그에 출력하지 않는다.
GitHub의 별도 readiness workflow는 `EXTERNAL_READINESS_URL` 저장소 secret을 설정한 경우
15분마다 검사한다. URL 미설정은 비활성이며 외부 감시 성공으로 해석하지 않는다.

<a id="db-image-upgrade"></a>

### DB 이미지 교체

서비스 DB·정기 백업·Kotlin 통합 테스트는 같은 고정 이미지(`pgvector/pgvector:<pgvector 버전>-pg15-bookworm`)를 쓴다.
같은 PG 주 버전·Debian 계열 안에서는 기존 데이터 볼륨을 그대로 쓴다. 주 버전(예: 16)이나 OS 계열(예: trixie)을 바꾸려면 덤프·복원과
문자 정렬 인덱스 재생성 계획이 필요하므로 이 절차로 하지 않는다.

1. 새 백업과 복구 리허설: `bash scripts/backup_db.sh` → `bash scripts/restore_db.sh --check backups/<방금 덤프>.dump`(건수 일치 확인).
2. `compose.yml`의 `pgvector`·`database-backup`과 `PlatformTestRuntime.kt`의 태그를 함께 바꾼다.
3. DB 컨테이너만 다시 만든다. 로컬은 테스트 포트를 여는 dev 모드로 실행 중이므로 `sh scripts/compose.sh dev up -d --no-deps pgvector`
   (운영은 `production`). `--no-deps` 없이 다른 모드로 올리면 DB 설정이 달라져 의도하지 않게 다시 만들어질 수 있다.
4. 확장을 쓰는 DB마다 `ALTER EXTENSION vector UPDATE;`(로컬: `real_estate_db`·`real_estate_test`. 2026-09-27 사고 때 남긴 `real_estate_corrupted_20260927`은 2026-11-15에 삭제했다).
5. API → Spring → 실행기·운영 감시를 재시작해 연결을 새로 맺고, 유지보수 프로필(`database-backup` 포함)을 `--no-deps --force-recreate`로 다시 만든다.
6. `/ready`, 법령 벡터 검색, Kotlin `run_platform_tests.sh`, Python `run_isolated_tests.py`, 복구 리허설을 다시 확인한다.

**2026-11-15 로컬 교체 기록:** `ankane/pgvector:latest`(2023-10 빌드, PG 15.4·pgvector 0.5.1) → `pgvector/pgvector:0.8.7-pg15-bookworm`
(PG 15.20·pgvector 0.8.7, Debian 12, 같은 데이터 경로·uid 999). 교체 전 새 백업(116MB)의 복구 리허설에서 users·cases·후보·이력·
실거래 306,611·법정동 20,560·공시가격 6,475,157건이 서비스 DB와 일치했다. 교체 후 기동 로그 경고 없음, 세 DB의 확장 0.8.7,
법령 코퍼스 4,115건(2,560차원) 근접 검색 정상, `/ready` 200. 벡터 인덱스는 비어 있는 `real_estate_docs`의 IVFFlat 1개뿐이라 다시 만들지 않았다.
pgvector 0.6.0의 Docker 안내(병렬 HNSW 생성 시 `--shm-size` ≥ `maintenance_work_mem`)는 HNSW 인덱스가 없고 두 값이 64MB로 같아 해당하지 않는다.
교체 후 Kotlin 단위 61건·Testcontainers 통합 33건(새 이미지로 기동 확인), 격리 Python 전체 1,285건이 통과했고, 실행 중인 서비스에서
후보 자금 브라우저 13항목이 통과했다. 새 백업 컨테이너의 `pg_dump` 15.20 스키마 덤프와, 교체 전 덤프를 새 서버에 복원하는 리허설(건수 일치)도 확인했다.
원격 CI 결과는 이 기록에 포함하지 않는다.

<a id="administration-2026-09-30-적용-검증"></a>

### 2026-09-30 적용 검증

- 격리 DB·Redis에서 백엔드 전체 984개 통과, 1개 건너뜀. 이후 관심 지역 저장 조건을 추가하고 관련 35개 검사를 다시 통과했다.
- 실제 Docker 서비스에서 브라우저 7개 항목 통과: 조건 저장·동네 집계 입력·추천 10개 자금 계산·후보 저장·의견 저장·모바일 표시·새로고침 복원.
- 실제 법령 검색은 30개 사례 통과. 공식 코퍼스 기반 정답 조문을 검색하는 평가이며 독립 전문가의 답변 정확도 평가가 아니다.
- 실제 주거 AVM 계산 경로 재생은 서초·강남·노원 30개 표본, MAPE 8.8%, ±10% 적중률 60%, 추정 범위 적중률 66.7%.
  현재 외부 시설·웹·LLM은 제외했고 시점수정은 근사율이다. 작은 표본의 수치를 전체 서비스 정확도로 일반화하지 않는다.
- 자동 백업 첫 생성과 파일 목록 읽기 성공. Caddy 설정 문법 검증 통과. 공개 DNS·인증서 발급·다른 호스트에서의 감시는 미실행.
- CI와 같은 격리 환경에서도 기존 이동 7개·새 품질 7개 항목 통과. 이 과정에서 조건 저장 후 폼 재생성으로 완료 안내가 사라지는 문제를 수정했다.

```powershell
# 실행 중인 로컬 서비스: 검증용 계정·가상 후보만 만들고 종료 시 삭제한다.
$env:E2E_BASE_URL='http://localhost:3002'
node scripts/verify_service_quality_browser.cjs
```

CI는 보호된 `real_estate_test`에 가상 거래를 준비한 뒤 동일 브라우저 검증을 수행한다.
실제 서비스 데이터로 돌린 결과와 CI 가상 거래 결과는 검증 범위가 다르다.
브라우저 증거는 `evaluation-results/service-quality-browser.json`과 화면 이미지에 저장한다.

<a id="administration-오류-추적운영-알림보안-헤더"></a>

### 오류 추적·운영 알림·보안 헤더 (2026-11-11)

**오류 추적:** `SENTRY_DSN` 하나로 Spring·Python API·작업 실행기·웹 화면 오류를 보고한다. 비어 있으면 어느 곳도 초기화하지 않는다.
- Spring(`ErrorReporting.kt`): 응답을 바꾸지 않는 예외 관찰기가 5xx·예상 밖 예외만 보낸다. 입력 오류·권한·없는 자료 등 4xx는 보내지 않는다.
  외부 공급자·분석 서비스 연결 실패(`ApiFailure` 5xx)는 경고, 그 밖의 예외는 오류 수준이다. 경로는 매핑 패턴(`/api/cases/{caseId}`)만 남긴다.
- Python: API와 작업 실행기가 `api/error_tracking.py`로 같은 설정을 쓴다. 실행기의 작업 실패는 `logger.exception` 기록이 이벤트가 된다.
  sentry-sdk 3부터 개인정보 설정은 `data_collection`이다(2026-12-19). 본문·헤더·쿠키·질의 문자열·사용자 정보·LLM 입출력·DB 쿼리·스택 변수를 모두 끈다.
- 웹: `error.tsx`·`global-error.tsx`와 처리되지 않은 오류·Promise 거부를 `POST /api/client-errors`로 보낸다. 로그인 없이 받고 IP당 10분 30건으로 제한한다.
  브라우저에 Sentry SDK·DSN을 두지 않으므로 CSP를 `'self'`로 유지하고 광고 차단기에 막히지 않는다. 대신 스택은 압축된 번들 기준이다.
  경로의 숫자·긴 ID와 질의 문자열, 문구의 이메일은 가린다. DSN이 없으면 Spring 로그에 `화면 오류 보고` 한 줄로 남는다.
- 요청 본문·쿠키·IP는 보내지 않는다(Spring `isSendDefaultPii = false`, Python `data_collection` 전부 끔). 회귀는 Kotlin `ErrorReportingTest`, Python `tests/test_error_tracking.py`.

**운영 알림:** `operations-monitor`가 `/ready`와 같은 점검(DB·법정동 기준정보·Redis·실행기·대기열·Spring)과 정기 백업 기록
(`backups/backup-status.json`의 실패·26시간 무성공)을 `OPS_ALERT_WEBHOOK_URL`로 보낸다. 같은 문제 조합이 2회(약 30초) 연속돼야 보내고,
마지막으로 알린 조합을 Redis에 둬 재시작해도 같은 장애를 반복해 알리지 않는다. Redis 장애 중에도 메모리 기준으로 알리며, 전달 실패는 다음 점검에서 다시 보낸다.
감시 시작이 정상이면 복구 알림을 보내지 않는다. 본문은 Slack 호환 `{"text": ...}`이고 Discord는 웹훅 주소 끝에 `/slack`을 붙인다.
서버 자체가 꺼지면 이 컨테이너도 멈추므로 호스트 밖 감시(`check_external_readiness.py` 또는 GitHub readiness 워크플로)를 함께 둔다.
백업 서비스를 쓰지 않아 기록 파일이 없으면 백업 알림은 보내지 않는다.

**보안 헤더:** 화면은 Next(`web/next.config.ts`)가 CSP·`X-Frame-Options: DENY`·`nosniff`·Referrer/Permissions-Policy·COOP를 붙인다
(Docker와 Vercel 공통). CSP는 외부 출처를 모두 막는다. 외부 스크립트·이미지·API를 화면에서 쓰려면 이 파일의 출처를 먼저 추가한다.
nonce 방식은 모든 화면을 요청마다 동적 렌더링으로 바꾸므로 쓰지 않고 `script-src`에 `'unsafe-inline'`을 둔다.
Caddy는 API를 포함한 공통 헤더와 서버 이름 제거를 맡고, HTTPS인 `Caddyfile`·`Caddyfile.api`만 HSTS(1년, 하위 도메인 제외)를 붙인다.
의존성 갱신은 `.github/dependabot.yml`이 주 1회(Actions는 월 1회) 묶음 PR로 연다. 가격 모델·임베딩 관련 Python 패키지 PR은 평가를 다시 확인한 뒤 병합한다.
주 버전 PR은 CI 통과만으로 병합하지 않는다 — CI에 없는 설정(예: `SENTRY_DSN`)에서만 실행되는 경로가 있다. 설치 불가능하거나 빌드가 깨지는 버전은
제외 규칙과 사유를 남긴다(현재 `sqlalchemy>=2.1`·`uuid_utils>=1`·`playwright>=1.65`, 이유는 파일 주석).

검증(2026-11-11 로컬): Kotlin 단위 59건·Testcontainers 통합 27건(오류 보고 판정·경로 정규화·접수/거부·기존 응답 상태 유지 포함),
Python 알림·운영 13건, 프론트 타입·린트·빌드, Caddy 설정 3종 `caddy validate`. 로컬 Docker 교체 후 `/ready` 정상, 화면·API 응답 헤더,
없는 경로 404 화면, `/api/client-errors` 204·422와 로그의 이메일·ID 가림, 백업 기록 읽기를 확인했다. 실행 중 서비스에서 후보 자금 13항목·판단 축 13항목
브라우저 흐름과 임시 계정으로 19개 화면의 CSP 위반·런타임 오류 없음도 확인했다. 실제 Sentry 프로젝트 수신과 실제 웹훅(Slack 등) 수신은 DSN·주소가 없어 확인하지 않았다.
오류 화면(`error.tsx`) 자체의 브라우저 표시는 강제 오류를 만들 화면이 없어 빌드까지만 확인했다.

<a id="administration-공개-전-운영-기본값"></a>

### 공개 전 운영 기본값 (2026-11-14)

- **AI 비용 한도:** AI·분석 요청은 로그인이 필요하고, 사용자별 하루 한도(상담·컨시어지 50, 시세추정 30, 추천·비교 30, 권리 20, 한국 날짜 기준)를 넘으면 429로 안내한다.
  `.env`의 `AI_DAILY_LIMIT_<기능>`으로 조정한다. 모델 사용량은 별도로 제공자 대시보드에서 확인한다.
- **가상 매물 도구:** 운영 빌드에서 샘플 매물 추천·비교를 숨긴다. 시연 등으로 필요하면 프론트 빌드 시 `NEXT_PUBLIC_SAMPLE_TOOLS=1`을 준다.
- **시간대:** Compose의 서비스는 `TZ=Asia/Seoul`로 실행한다. 이 변경 전 기록(2026-11-14 이전)은 UTC 시각 문자열이라 9시간 이르게 보인다.
- **백업 보관:** 개인정보처리방침이 백업 14일 보관을 고지하므로 운영 `.env`에 `BACKUP_RETENTION_DAYS=14`를 설정한다(미설정이면 지우지 않는다).
- **LLM 추적(2026-11-15):** LangSmith 추적은 LLM 입력·출력을 국외로 보내지만 방침에 없으므로 `production`·`vercel` Compose가 Python 서비스 전체에서 끈다
  (라이브러리가 읽는 네 이름 `LANGSMITH_TRACING_V2`·`LANGCHAIN_TRACING_V2`·`LANGSMITH_TRACING`·`LANGCHAIN_TRACING`을 모두 고정). 로컬·개발은 `.env`의 `LANGSMITH_TRACING`을 따른다.
  운영에서 켜려면 방침 5·6항에 LangSmith를 먼저 추가하고 `.env`에 `LANGSMITH_PRODUCTION_TRACING=true`를 둔다. 내용 없이 실행 구조만 보내려면
  `LANGSMITH_HIDE_INPUTS=true`·`LANGSMITH_HIDE_OUTPUTS=true`를 함께 둔다. `scripts/check_compose_contract.py`가 기본 꺼짐과 켜기 선택을 함께 검사한다.
- **웹 검색(Tavily):** 시세추정은 대상 주소로 만든 검색어를 Tavily(국외)로 보낸다. 2026-11-15 방침 5·6항에 추가했다. `TAVILY_API_KEY`가 비면 호출하지 않는다.
- **개인정보처리방침:** 2026-11-14 개정안은 초안이다. 게시 전 법률 검토, 운영 주체 표기, 실제 설정한 AI 제공자와의 일치를 확인한다.

<a id="administration-준비-상태와-알림"></a>

### 준비 상태와 알림

- `/health`: API 기동 확인. Docker 시작 순서에 사용한다.
- `/ready`: Spring·Python의 DB·서울 법정동 기준정보·Redis·실행기·큐가 정상일 때 200, 그 외 503. 공개 응답에는 상태만 반환한다.
- 실행기는 5초마다 Redis에 생존 신호를 기록한다. 30초 이상 없으면 중단으로 판단한다.
- 미전달 대기 100건 초과 또는 가장 오래된 대기 작업이 120초 초과이면 지연으로 표시한다.
- 별도 `operations-monitor` 컨테이너가 15초마다 확인하고 상태 전환을 Redis 알림함(최근 200개)과 로그에 남긴다.
  `OPS_ALERT_WEBHOOK_URL`(HTTPS)을 설정하면 같은 전환을 외부 웹훅으로도 보낸다(위 [오류 추적·운영 알림](#administration-오류-추적운영-알림보안-헤더)).
- 호스트 전체 종료는 자체 모니터로 감지할 수 없다. 외부 `/ready` 감시와 HTTPS 배포는 별도 운영 설정이 필요하다.
  `/ready`를 API 기동 의존성으로 바꾸면 실행기 시작과 순환 대기가 생기므로 `/health`를 유지한다.

법정동 기준정보가 누락되면 주소가 있는 매물도 등록·후보 저장에 실패한다. 새 DB나 백업을
적용한 뒤 아래 순서로 전체 목록을 검증하고 동기화한다. 서비스 DB를 쓰는 pytest는
데이터를 지울 수 있으므로 `scripts/run_isolated_tests.py`로만 실행한다.

```bash
docker exec property_concierge_backend python -m backend.tools.sync_legal_regions --dry-run
./scripts/backup_db.sh
docker exec property_concierge_backend python -m backend.tools.sync_legal_regions
```

<a id="administration-단지-기준정보"></a>

### 단지 기준정보

추천된 단지를 `complex_catalog` 고유 ID로 보관한다. 시군구·법정동·정규화한 단지명을 식별 키로 사용하고
별칭·도로명·지번·좌표·주소 출처·외부 장소 ID·확인 시점을 보관한다. 이 ID는 네이버 단지번호가 아니다.
조회 실패 시 이전 근거를 남기되 최신 일치로 표시하지 않는다. 운영 화면에서 단건 재확인을 요청할 수 있다.
기존 캐시 전체를 마이그레이션하지 않고 다음 추천부터 기준정보가 생성된다.

<a id="administration-실거래-수집"></a>

### 실거래 수집

선택한 시군구의 최근 12개월을 원천별로 표시한다. 누락은 로그가 없는 조합까지 계산한다.
최근 24개월의 실패·누락·중단 의심·TTL 만료 항목만 한 월씩 Redis Stream 작업으로 재수집한다.
1시간 넘은 실행 중 기록은 중단 의심으로 표시하며 동일 재수집 요청은 10분 동안 차단한다.
전체 지역 주기 수집은 [transaction-refresh.md](#transaction-refresh)의 maintenance 프로필로 별도 활성화한다.
매물 수집 현황은 사용자 주소·URL 없이 상태별 건수만 제공하며 사람의 정답 대조 성공률과 구분한다.

로컬 Docker 환경에서는 2026-09-27에 `maintenance` 프로필을 활성화했다. 첫 실행은
서울 25개 구·7개 원천·12개월 2,100개 조합 중 348개를 재수집하고 1,752개를
TTL 내 자료로 건너뛰었으며 실패는 0건이었다. 저장된 실거래는 149,746건이다.
이는 해당 실행의 기록이며 다른 배포 환경은 프로필을 별도로 활성화해야 한다.

<a id="administration-실제-매물-대조"></a>

### 실제 매물 대조

동네 탐색의 단지 후보는 국토부 실거래 원문의 지번을 저장하고 카카오 주소 검색의
시군구 법정동코드·동·본번·부번을 대조해 도로명 주소를 확인한다. 두 주소가 모두 확인된
단지만 표시하며 미확인·복수 필지·조회 실패는 별도 확인 대기로 안내한다.
이는 단지 대표 주소 확인이며 개별 매물의 재고·호가·동호수 확인은 아니다.

기존 적재의 지번 누락은 아래 명령으로 보완한다. 거래 행·금액·해제 상태를 바꾸지 않고
확인된 지번 컬럼과 단지 기준정보만 갱신한다. 먼저 `alembic -c services/intelligence/alembic.ini upgrade head`를 적용한다.

```bash
python scripts/backfill_complex_addresses.py
python scripts/verify_complex_addresses.py --api-url http://127.0.0.1:8002
```

```powershell
node scripts/verify_complex_addresses_browser.cjs
```

API 검증은 서울 25개 구의 상위 후보를 대상으로 주소 완전성을 확인한다.
브라우저 검증은 실제 동별 추천·케이스 연결·지도 링크를 대조하며 미확인 주소 두 시나리오는
응답을 대체해 검증한다. 결과는 `evaluation-results/complex-address-*.json`에 저장한다.

사람이 최근 24시간 이내 확인한 정답 목록을 `evaluation-results/` 등에 작성한다. 다음 값은 형식 설명이다.

```json
[{"id":"검증-1","url":"https://fin.land.naver.com/articles/실제번호",
  "reviewed_at":"확인시각 ISO8601 (시간대 포함)",
  "expected":{"asking_price":700000000,"area_sqm":84.9,"address":"실제 원문 주소"}}]
```

```bash
python -m evaluation listing-check --live --dataset evaluation-results/listing-gold.json --max-cases 3
```

한 번에 최대 10건, 조회별 45초 제한. 실패·차단·종료도 분모에 포함한다. 필드별 차이를 JSON에 기록한다.
주소를 자동 유사 판정하거나 페이지가 보인다는 이유로 거래 가능을 판정하지 않는다.
정답 목록이 없으면 성공률을 만들어내지 않는다. 수집 실패 카드의 **이 링크로 수동 등록**은 추측한 값 없이 링크만 전달한다.

<a id="administration-매수-검토-요약과-전체-흐름"></a>

### 매수 검토 요약과 전체 흐름

`/cases/{id}/summary`에서 희망가·필요 현금·첫 달 상환액·시세 차이·위험·다음 행동을 함께 본다.
자금 입력값과 분석일·유효기한을 확인하고 브라우저 인쇄로 저장할 수 있다.
만료되거나 매수가가 달라진 자금 결과는 현재 수치로 표시하지 않는다.

```powershell
node scripts/verify_candidate_avm_browser.cjs --form --decision-flow
```

실행 중 서비스에서 임시 계정을 만들고 실제 AVM·계산기로 분석·비교·선택·요약·새로고침을 검증한 뒤 삭제한다.
실제 모델/API가 필요하므로 기본 CI의 고정 입력 검증과 분리한다. 결과는
`evaluation-results/avm-browser-result-decision.json`과 `decision-live-summary.png`에 기록한다.
실제 매수 성과나 AVM 정확도를 검증하는 것은 아니다.

<a id="administration-2026-09-25-확인-결과"></a>

### 2026-09-25 확인 결과

- 격리 PostgreSQL·Redis에서 전체 회귀 테스트 954개, 고정 입력 평가 33개 통과.
- 프론트 타입 검사·린트·프로덕션 빌드 통과.
- 실제 AVM(모델 대체 없음) → 후보 저장 → 실제 자금 계산 → 두 후보 비교 → 선택 → 새로고침 → 요약 값 대조 통과.
- 운영자 로그인·단지 기준정보·주소 재확인 작업·새로고침 복원·모바일 가로 넘침 검증 통과.
- 서비스 `/ready` HTTP 200, 별도 운영 모니터 기동 확인.
- PostgreSQL custom-format 백업을 격리 DB에 `pg_restore --exit-on-error`로 복원 완료.
- 인터넷 검색으로 발견한 개별 링크 5개를 Chrome과 실제 백엔드 수집기로 확인했으나 모두 원문 없음(`unavailable`)이었다. 현재 가격·면적·주소 정확도는 미측정이다. [조회 기록과 검증 범위](verification-history.md#listing-access)를 참고한다.
- 상시 서버·TLS·외부 장애 알림과 전체 지역 정기 수집 프로필 활성화는 별도 운영 설정이다.


<a id="local-runtime"></a>

## Windows·WSL 접속 유지

이 PC는 Docker Desktop 대신 Ubuntu WSL의 systemd Docker를 사용한다.
Windows에서 실행한 WSL 세션이 끝나면 배포판이 유휴 종료될 수 있다.
Docker의 `restart: unless-stopped`는 Docker 엔진 자체가 종료된 동안에는
서비스를 살리지 못한다. 따라서 재빌드 직후 HTTP 200 확인만으로는 충분하지 않다.

2026-09-25 접속 장애에서 Windows의 3001 연결 거부, 모든 컨테이너의 동시
재기동, 이전 부팅 로그의 `daemonShuttingDown=true`와 WSL의
`InitTerminateInstanceInternal` 종료 기록을 확인했다.

<a id="local-runtime-실행"></a>

### 실행

PowerShell에서 다음 명령으로 숨김 WSL 세션을 유지한다.
이미 실행 중이면 중복 생성하지 않는다.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/keep-docker-wsl-alive.ps1
```

현재 사용자 로그인 때도 시작하려면 `-Action InstallStartup`을 붙인다.
사용자의 시작프로그램 폴더에 `Property Concierge Docker.lnk`를 생성한다.
프로젝트를 이동하면 기존 바로가기를 제거하고 다시 등록한다.
해제는 `-Action RemoveStartup`, 실행 중인 유지 프로세스 종료는 `-Action Stop`이다.
다른 프로젝트 컨테이너를 명시적으로 재시작하거나 종료하지 않는다.
이 세션은 Ubuntu 전체의 유휴 종료를 막으므로 WSL 메모리는 계속 사용한다.
PC 종료·절전·로그아웃 중 서비스 제공을 보장하지 않으며, 상시 운영은 별도 서버가 필요하다.

<a id="local-runtime-서비스-재빌드와-확인"></a>

### 서비스 재빌드와 확인

이 PC의 3000·8000 포트는 다른 프로젝트가 사용하므로 아래 포트를 유지한다.

```powershell
./scripts/compose.ps1 local up -d --build
curl.exe -f http://localhost:3002/login
curl.exe -f http://localhost:8002/health
```

브라우저 접속: http://localhost:3002

검증 시 일회성 WSL 명령을 추가 실행하지 않고 Windows HTTP 요청만 수 분간
반복해 접속이 유지되는지 확인한다. WSL 명령 자체가 종료된 배포판을 다시 깨워
장애를 숨길 수 있기 때문이다.

참고: [Microsoft WSL systemd 문서](https://learn.microsoft.com/en-us/windows/wsl/systemd)는
systemd 서비스가 WSL 인스턴스 수명을 유지하지 않는다고 설명한다.


<a id="job-recovery"></a>

## 작업 복구와 실행기

API는 AVM·챗봇·종합 컨시어지·원문 수집 작업의 JSON 입력과 상태를 Redis Stream에 함께 기록한다. 기본 `job-worker` 한 개가 최대 4개를 실행한다. 실행기가 종료되어 ACK하지 못한 작업은 3분 뒤 다른 실행기가 가져간다. Redis는 AOF를 사용한다. API는 상태 조회 시 기존 소유자 검사를 유지한다. 실행기를 여러 개로 늘리면 상한도 실행기 수만큼 늘어나므로 별도 전역 제한을 두기 전에는 한 개로 운영한다.

AVM 이력과 매물 수집 기록은 `job_id`를 고유 키로 저장한다. 작업을 다시 실행해도 같은 이력 또는 수집 기록을 중복 생성하지 않는다. 후보 연결은 작업 시작 시 후보 버전을 확인하므로, 그 사이 후보가 바뀌었다면 오래된 결과를 연결하지 않고 오류로 돌린다.

법률·종합 챗봇은 답변 저장과 작업 ACK를 하나의 트랜잭션으로 묶을 수 없다. 실행 중 종료된 채팅 작업은 자동 재질문으로 대화를 중복시키지 않고 오류로 끝내며 사용자가 다시 질문할 수 있게 안내한다. 아직 시작되지 않은 채팅 작업은 실행기가 다시 시작되면 처리한다.

시세추정 폼과 원문 수집 화면은 진행 중인 작업 ID를 같은 탭의 `sessionStorage`에 보관한다. 새로고침하면 기존 작업을 조회한다. 작업 결과는 Redis에서 완료 후 1시간 보관한다. 장기 보관이 필요한 AVM 리포트는 PostgreSQL 이력 ID로 조회한다.

격리 DB·Redis에서 `tests/test_durable_job_worker.py`는 pending 작업을 다른 소비자가 가져오는 동작과 저장 중복 방지를 확인한다. 실제 운영에서는 API와 `job-worker`가 모두 기동되어야 한다.


<a id="transaction-refresh"></a>

## 실거래 주기 갱신

국토부 매매 실거래 배치는 완료된 월이라도 마지막 조회 후 일정 시간이 지나면 다시 조회한다. 당월·전월은 12시간, 그 이전 월은 30일을 기준으로 한다. 정정·해제 신고를 반영하기 위한 정책이며 원천 API의 발표 지연까지 완전히 복원하는 것은 아니다.

운영 Compose의 `transaction-refresh` 서비스는 `maintenance` 프로필에서만 실행된다. API의 마이그레이션과 기동이 끝난 뒤 별도 컨테이너에서 서울특별시 최근 12개월을 기본 7일 주기로 검사한다. 완료 월의 TTL이 남았으면 API를 다시 호출하지 않는다.

```bash
sh scripts/compose.sh local --profile maintenance up -d --build
```

`TRANSACTION_REFRESH_INTERVAL_HOURS`, `TRANSACTION_REFRESH_MONTHS`, `TRANSACTION_REFRESH_WORKERS`, `TRANSACTION_REFRESH_SIDO`로 요청량을 조절한다. 처음 활성화할 때는 계획 작업 수와 국토부 API 할당량을 확인한다. 한 번의 배치가 실패하면 오류를 기록하고 다음 주기에 다시 시도하며, 수집 실패를 빈 거래월로 저장하지 않는다. 매물 원문 수집과 법령 코퍼스 갱신은 이 서비스에 포함되지 않는다.

<a id="server-deploy"></a>

## 운영 서버 배포 절차 (VM 한 대, 권장)

비공개 베타·포트폴리오 시연(2026-11-01 기준 목적)은 VM 한 대에 `production` 모드로 전체를 올린다. Caddy가 HTTPS 인증서를 받고
웹·API를 같은 도메인으로 제공하므로 접속 IP 신뢰(Caddy → Spring → Python)·쿠키 `lax`·유지보수 서비스를 로컬 검증 구성 그대로 쓴다.

1. **서버:** Ubuntu LTS, **권장 4 vCPU 이상·16GB RAM·60GB SSD**. 상시 약 3GB + 임베딩 Ollama 약 3.3GB + 월 1회 재학습 최대 약 1.4GB이므로
   8GB는 여유가 없다(스왑을 두면 동작은 가능). arm64도 가능하다 —
   베이스 이미지 전부와 CatBoost(`manylinux2014_aarch64`)가 arm64를 지원한다(2026-11-01 확인). 나머지 Python 패키지는 첫 빌드에서 확인한다.
   방화벽은 22·80·443만 연다. DB·Redis·Spring·Python 포트는 `production` 모드에서 외부에 열리지 않는다.
2. **설치:** Docker Engine·Compose 플러그인, `git clone` 후 저장소 루트에서 작업한다. `.env`는 로컬 파일을 복사하지 말고 `.env.example`로 새로 만든다.
3. **`.env` 필수:** `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`, `INTERNAL_SERVICE_SECRET`(32자 이상), `SERVICE_DOMAIN`, `APP_ENV=production`,
   `MOLIT_API_KEY`, `VWORLD_API_KEY`·`VWORLD_DOMAIN`(키 등록 도메인과 일치), `KAKAO_REST_API_KEY`, `RBONE_API_KEY`(시점 보정 대체 경로),
   LLM 키, `OPERATOR_USER_IDS`, Google 로그인을 쓰면 `GOOGLE_CLIENT_ID`·`GOOGLE_CLIENT_SECRET`
   (콜백 `https://SERVICE_DOMAIN/api/auth/google/callback`은 overlay가 만든다. Google 콘솔에 같은 주소를 등록한다).
   - **LLM:** `LLM_PROVIDER=openrouter`(2026-11-01 변경, 채팅·의도분석과 같은 제공자). `OPENROUTER_API_KEY`·`OPENROUTER_MODEL`이 필요하다.
   - **임베딩:** 실제로 쓰는 것은 법령 검색(`law_retrieval`)이며, 코퍼스(4,115건, 2,560차원)를 만든 `qwen3-embedding:4b`로 질의를 임베딩하고
     DB의 모델 지문이 같을 때만 검색한다. 운영 overlay의 `ollama` 컨테이너가 같은 모델을 받아 서버 안에서 실행한다(외부 포트 없음, 첫 기동에 약 2.5GB 다운로드).
     2026-11-01 실측: 컨테이너에서 받은 모델 지문이 로컬과 동일(`df5bd2e3…`), 같은 문장 코사인 0.995~0.997, `OLLAMA_CONTEXT_LENGTH=4096`으로 메모리 3.3GB
     (법령 조각 최장 1,091자). `.env`의 `OLLAMA_EMBED_MODEL=mxbai-embed-large`는 비어 있는 RAG 문서 테이블용 설정이라 현재 검색에 쓰이지 않는다.
     임베딩 모델을 바꾸면 코퍼스를 `embed_property_laws`로 다시 만들어야 한다.
   - 재설정 메일: `RESEND_API_KEY`가 없으면 링크가 서버 로그에 찍힌다. 베타 동안 운영자 수동 전달로 갈지, Resend 도메인 인증을 할지 정한다.
   - 관측: `SENTRY_DSN`(Spring·Python·웹 오류 공통), `OPS_ALERT_WEBHOOK_URL`(서버 내부 장애·백업 실패 알림). 둘 다 비어 있으면 로그에만 남는다.
4. **DNS:** `SERVICE_DOMAIN`의 A(또는 AAAA) 레코드를 서버 IP로 지정한다. 80/443이 열려 있어야 Caddy가 인증서를 받는다.
5. **데이터 옮기기:** 실거래·공시가격(약 2GB)을 다시 수집하지 않고 로컬 최신 백업을 복원한다.
   로컬 `backups/property_concierge_<시각>.dump`를 서버 `backups/`로 복사 →
   `sh scripts/compose.sh production up -d pgvector` → `bash scripts/restore_db.sh backups/<덤프>.dump`(DB 이름을 입력해 확인).
   로컬 테스트용 계정·이력도 함께 옮겨지므로 공개 전에 정리한다.
6. **기동:** `sh scripts/compose.sh production --profile maintenance up -d --build`. API가 기동 시 Alembic을 먼저 적용한다.
   아파트 모델은 이미지의 `data/models/r-apt`로 시작하고, 다음 완결월부터 `avm-retrain`이 서버에서 재학습한다.
7. **확인:**
   - `https://SERVICE_DOMAIN/ready`, 서버 밖에서 `python scripts/check_external_readiness.py --url https://SERVICE_DOMAIN/ready`
   - `bash scripts/restore_db.sh --check backups/<최신 덤프>.dump` (서버 복구 리허설)
   - PowerShell/로컬에서 `E2E_BASE_URL=https://SERVICE_DOMAIN node scripts/verify_candidate_avm_browser.cjs --form --decision-flow`
     (임시 계정을 만들고 끝나면 지운다. 실제 AVM·자금·비교·선택·새로고침)
   - 로그인·Google 로그인·로그아웃, 레이트 리밋이 사용자 IP 기준인지, `docker logs property_concierge-database-backup-1`
8. **백업 보관:** 정기 백업은 서버의 `backups/`에 쌓인다(1회 약 120MB, 2026-11 기준. 재시작해도 마지막 백업이 주기 안이면 추가로 뜨지 않는다).
   `BACKUP_RETENTION_DAYS`(`.env.example` 14일)가 지나면 새 백업이 검증된 뒤 오래된 `property_concierge_*.dump`를 지운다. 0이거나 미설정이면 지우지 않는다
   (값이 없던 기존 설치는 그대로 보관한다. 로컬 `.env`는 2026-11-15에 14일로 맞췄다). 서버 디스크와 함께 사라지지 않도록 다른 저장소로의 복사는 별도로 정한다.
9. **업데이트:** `git pull` → `sh scripts/compose.sh production build --pull api core frontend`(베이스 이미지 보안 패치 반영) →
   `sh scripts/compose.sh production --profile maintenance up -d --no-deps --force-recreate api core job-worker frontend operations-monitor transaction-refresh avm-retrain database-backup`
   → `/ready` 확인. 이미지만 지정한 서비스(`job-worker`·`avm-retrain` 등)는 `api` 빌드로 만든 이미지를 쓰므로 `api`를 먼저 빌드한다.
   유지보수 프로필 서비스를 목록에서 빼면 이전 이미지·설정으로 계속 돈다(2026-11-15 로컬에서 `avm-retrain`·`transaction-refresh`가 11-11 이미지에
   시간대 설정 없이, `database-backup`은 10-24 설정에 보관 기간 없이 실행 중이었다). `database-backup`은 다시 만들어도 주기 안이면 백업을 새로 뜨지 않는다.
   **되돌리기:** 이전 커밋으로 돌아가 같은 명령을 실행한다. 마이그레이션 문제면 직전 백업을 복원한다.

<a id="vercel-deploy"></a>

## Vercel 웹 + 별도 백엔드 서버 배포

Vercel에는 `web/`(Next.js)만 올린다. Spring·Python·PostgreSQL·Redis·작업 실행기·유지보수 서비스는 백엔드 서버에서
`sh scripts/compose.sh vercel --profile maintenance up -d --build`로 운영한다(웹 컨테이너는 실행하지 않음).

- **요청 경로:** 브라우저 → `https://WEB_DOMAIN/api/*` → Vercel 리라이트(`web/next.config.ts`) → `https://API_DOMAIN`의
  Caddy(`infrastructure/proxy/Caddyfile.api`) → Spring. 브라우저 입장에서 같은 출처라 `COOKIE_SAMESITE=lax`, CORS 불필요.
- **접속 IP:** Vercel을 거치면 Spring에는 Vercel 서버 IP만 보여 로그인 잠금·레이트 리밋이 모든 사용자에게 함께 걸린다.
  `web/src/proxy.ts`가 `/api` 요청에 `X-Edge-Proxy-Secret`과 실제 접속 IP(`X-Client-IP`)를 붙이고(사용자가 보낸 같은 헤더는 덮어씀),
  Caddy는 비밀이 맞을 때만 그 IP를 `X-Forwarded-For`로 Spring에 넘긴다. 비밀이 없거나 틀린 `/api` 직접 접속과 웹 경로는 403이다.
  `/ready`·`/health`는 외부 감시를 위해 비밀 없이 열린다. 검증: `sh scripts/verify_edge_gateway.sh`(격리 네트워크, 6항목).
- **Next 로그인 라우트 제거:** `web/src/app/api/auth/*` 라우트는 리라이트보다 먼저 실행되면서 접속 IP를 넘기지 않았다.
  Docker에서는 Caddy가 `/api`를 Spring으로 바로 보내 쓰이지 않던 경로라 지우고 리라이트로 통일했다.
- **Vercel 프로젝트 설정:** Root Directory `web`, 환경변수 `NEXT_PUBLIC_API_URL=https://API_DOMAIN`(리라이트 대상이라 **빌드 시점**에 필요),
  `EDGE_PROXY_SECRET`(서버 전용, 백엔드 `.env`와 같은 값). 미리보기 배포도 같은 백엔드를 부르므로 미리보기에도 두 값을 넣는다.
  미리보기 도메인에서도 로그인은 되지만 Google 콜백·재설정 링크는 `WEB_DOMAIN`(운영 웹)으로 간다.
- **백엔드 `.env`:** `WEB_DOMAIN`, `API_DOMAIN`, `EDGE_PROXY_SECRET`. Spring의 `FRONTEND_URL`·`GOOGLE_REDIRECT_URI`는 overlay가 `WEB_DOMAIN`으로 만든다.
  Google 콘솔에 `https://WEB_DOMAIN/api/auth/google/callback`을 등록한다. VWorld 키는 등록 도메인과 `VWORLD_DOMAIN`이 맞아야 한다.
- **배포 후 확인할 것(미리보기에서 실측):** 로그인·로그아웃·Google 로그인, 레이트 리밋이 사용자별 IP로 걸리는지,
  시세추정 작업 폴링, 권리 PDF 업로드 크기(Vercel 리라이트의 요청 본문·시간 제한은 문서로 확정하지 못했다), `/ready` 외부 감시.
- 같은 비밀이 유출되면 IP 위조가 가능해지므로 Vercel·백엔드 양쪽에서 함께 교체한다.

<a id="avm-retrain"></a>

## 아파트 AVM 매달 재학습

`avm-retrain`도 `maintenance` 프로필 서비스다. 하루마다(`AVM_RETRAIN_CHECK_HOURS`, 기본 24) 새 완결월을 확인하고,
있으면 12개월 롤링 평가(약 1시간, CPU 사용)와 사전 기준 판정 후 통과할 때만 아파트 모델을 교체한다. 교체 모델·이력·판정 보고서는
Docker 볼륨 `avm_models`의 `r-apt/`·`history/`·`reports/`에 있다. API·작업 실행기는 이 볼륨을 읽기 전용으로 붙이고 재시작 없이 새 모델을 읽는다.

**완결월은 2개월 전 달이다(2026-11-11 변경).** 실거래 신고 기한이 계약 후 30일이라 직전 달은 아직 덜 찼다. 직전 달을 쓰던 2026-11-01 재학습은
10월 26일까지의 신고분만으로 10월을 평가·보정했다. manifest의 `complete_through`가 완결 자료로 학습한 마지막 달이며, 이 값이 없는
이전 산출물(이미지 모델 포함)은 마지막 학습 달을 미완결로 보고 그 전 달까지로 계산한다. 그래서 첫 배포 직후 이미지 모델이 한 달 늦으면 한 번 재학습한다.

```bash
docker logs property_concierge-avm-retrain-1 --tail 20        # status: up_to_date / kept / deployed
docker exec property_concierge-avm-retrain-1 python -m backend.tools.retrain_apartment_avm   --live-dir /app/data/models-live/r-apt --force --dry-run         # 교체 없이 평가·판정만
```

같은 컨테이너가 재학습 전에 **공동주택 공시가격(호별)**을 VWorld `getApartHousingPriceAttr`로 이어서 수집한다
(`backend.tools.ingest_apartment_unit_prices`, 올해와 이전 3년, 실행마다 호출 상한 `APT_UNIT_PRICE_MAX_CALLS` 기본 8,000).
필지·연도별 상태는 `apartment_unit_price_fetches`에 남아 끝난 필지는 다시 부르지 않는다. 서울 아파트 실거래 필지 약 7,300곳 ×
4개 연도로 약 3만 회이며 필지·연도당 호출은 약 1회다(2026-10-15 시험 20곳 기준). VWorld 일일 한도는 확인하지 못했으므로
실패가 늘면 상한을 낮춘다. 이전 공공데이터포털 공시가격 API(PblntfPublicWrtPrcInfo)는 폐기돼 쓰지 않는다.

**용량 실측 (2026-10-24 로컬, 서울 25개 구):** 상시 컨테이너 메모리 합계 약 3GB(DB 1.9GB, Spring 0.5GB, API 0.4GB 등).
DB 2.1GB(공시가격 1.9GB, 실거래 0.1GB), 정기 백업 1회 약 99MB(2026-11 약 120MB. 보관 기간은 `BACKUP_RETENTION_DAYS`, 배포 절차 8 참고).
12개월 롤링 평가(재학습 1회)는 8코어 중 약 5코어, 모델당 최대 RSS 약 1.4GB, 한 달 1회 약 1시간이다. 공시가격 수집은 한 번에 끝나면
이후 해마다 새 기준연도 약 7,300회만 부른다. 권장 최소 사양: 4 vCPU·8GB RAM·50GB SSD(재학습 중에도 서비스 응답을 지키려면 8 vCPU·16GB).

교체를 되돌리려면 `history/`의 이전 폴더를 `r-apt/`로 옮긴다(재시작 불필요). 볼륨을 지우면 이미지에 포함된 모델로 돌아간다.
판정 기준 미달(`kept`)이 이어지면 보고서의 단계별 적중·지역 판정을 보고 원인을 확인한다. 기준을 낮춰 통과시키지 않는다.
