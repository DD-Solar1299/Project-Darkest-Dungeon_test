# PLAN-04 TECHNICAL VERIFICATION

> GitHub 게시본 · 2026-12-05 KST: 사용자 요청에 따라 검증 보고서 4개만 기존 Draft PR #2 브랜치에 반영한다. 본문의 '게시/commit 없음'은 최초 감사 종료 시점의 기록이다. 원시 로그·Notion 사본·경로 목록·진단 스크립트는 로컬 전용이며 저장소에 포함하지 않는다. 아래 evidence-local 경로는 검증 당시 로컬 증거 위치이며 GitHub 링크가 아니다. 분석 기준 커밋과 이번 문서 게시 커밋을 구분한다. 승인 설계·완료 상태·위험·권리 게이트는 변경하지 않는다.

2026-12-05 KST · 기술 증거 감사 · 승인 설계/제품 구현/독립 시험을 구분한다. PLAN-02/03 완료, PLAN-04-01~09 승인, 04-10 GPT 대기는 변경하지 않았다. 외부 게시·commit·push·merge 없음.

## 종합
REVISION_REQUIRED: 검색 경로 문구 정합화가 필요하다. 구현 부재 자체는 승인 설계 실패가 아니지만 제품 준비 완료로 판정할 근거도 없다. 공식 TV-D01~10 PARTIAL 9/NOT_RUN 1, 기존 제품 후보 AC66 NOT_RUN 유지.

## PLAN별 검증

| PLAN | 상태(기술 검토) | 근거 | 미검증 / 주요 문제 |
| --- | --- | --- | --- |
| 04-01 | PARTIAL | 20개 논리 서비스, 고정 GitHub 코드/시그니처 감사 | API 구현 대부분 Stub/없음; A05 문구 |
| 04-02 | PARTIAL | dataclass 모델·AST·중첩 불변성 독립 진단 | RecordRef/SourceRef/Result/Page/TaskRef/Protocol 실제 구현 없음; 직렬화·타입 검사 미실행 |
| 04-03 | PARTIAL | 45,166 파일 목록, 10 실파일 hash, 동일 경로 복수 출처 | RefreshSource handler/DI/revision/snapshot 및 LOC2 의미 구현 미실행 |
| 04-04 | PARTIAL | unicode61/instr/trigram 독립 비교; UI-MASTER Q01~52 원문 | A05→A07 문구 충돌; IME/debounce/regex/fuzzy/순위/하이라이트/페이지/취소/대량 성능 미실행 |
| 04-05 | PARTIAL | Hero 10개 메서드 Stub, 2 localization 메서드 부재, HeroData 기존 모델 | Page/Result wrapper, source_id, projection, stale 및 refresh 미구현 |
| 04-06 | NOT_RUN | 승인 route/복원/dirty 계약 검토 | RouteRegistry/NavigationService 구현 없음 |
| 04-07 | NOT_RUN | 승인 Favorites/Pin/Settings 계약 검토 | 영속화/언어 즉시 적용/revision/단축키 구현 없음; FAV-004 유지 |
| 04-08 | PARTIAL | Workspace.import_files Stub 및 승인 경계 대조 | Preview/expected revision/validation/Export/복구 구현 없음 |
| 04-09 | PARTIAL | Result/Task 및 MCP 권한 승인 계약 대조 | DI 위조/replay/worker queued result/safe shutdown/UI-MCP 동등성 미구현 |

## 실행 환경 및 재현
분석 기준 branch docs/plan-02-architecture-review, commit 7ea5a39b345302152e3f16b26334417fc986d012. 로컬 환경 checkout commit c5086a6...의 .venv 인터프리터만 사용하고 제품 코드 실행 대상은 evidence-local/github의 고정 원격 사본이다. OS Windows-11-10.0.26300-SP0; Python 3.14.10; SQLite 3.50.4; Qt/PySide6 6.11.3; pytest 9.2.0. Qt GUI 동작 실행 아님. 새 의존성 설치 없음.

PowerShell에서 실제 .venv Python 경로를 LOCAL-PATHS.md로 확인 후:
```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
& '<verified-python>' -B docs/audit/plan04_probe.py > evidence-local/plan04-probe-results.json
& '<verified-python>' -B -m pytest -p no:cacheprovider evidence-local/github/tests -q > evidence-local/pytest.log 2>&1
```
probe는 머신별 경로를 가진 로컬 진단 스크립트다. 다른 환경에서는 확인된 경로만 매개변수화해야 하며 제품 구현으로 이관하지 않는다. evidence-local은 로컬 전용 .gitignore로 보호되며 공개 게시하지 않았다. 로그의 PowerShell 리디렉션은 UTF-16일 수 있어 -Encoding UTF8 또는 Python json 직접 읽기 전에 실제 BOM을 확인한다.

## 신규 시험 및 정적 진단
아래 P04-E 식별자는 증거 실행 식별자이며 기존 AC/TV 재발급이 아니다.

| Test ID | 관련 AC/TV | 입력/예상 | 실제 | 상태 | 한계/원시 로그 |
| --- | --- | --- | --- | --- | --- |
| P04-E01 | DEP-AC01/02/08 | Python AST/import/compile, 순환 파악 | 26개 compile, 정적 모듈 순환 0, NotImplementedError 포함 메서드 25 | PARTIAL | 실제 DI/동적 호출/97개 업무 대응 검증 아님; results.static |
| P04-E02 | DEP-AC02 | 승인 allowlist 40/97/순환0 재현 | 40 nodes, 97 edges, cycle0 | PASS | 문서 그래프만; results.logical_graph |
| P04-E03 | 기존 tests/ | 기존 모델·미구현 확인 시험 성공 | 9 passed in 0.04s | PASS | 모델5/Stub4, 제품 수락 아님; pytest.log |
| P04-E04 | TV-D01/02/10, DSVC | 실제 설치/Workshop 파일 수 재확보 | 18,604 + 26,562=45,166 | PARTIAL | 목록 전수/본문 표본; 전체 본문 무결성 아님; results.data |
| P04-E05 | TV-D03/06/08 | 표본 읽기/hash 전후 동일 | 존재 10개 동일; XML english/koreana 각각577, Crusader skill행35, skel2.1.27 | PARTIAL | parser 제품 결과/LOC2 decode/재생 아님; results.samples |
| P04-E06 | D08/기존32행 | ZIP SHA 기존과 일치, Python AST 해석 | DD16/SP27, ZIP SHA 모두 일치 | PASS | 신규 외부 테스트 실행·권리 확인 아님; results.archives |
| P04-E07 | TV-D05/IDX-AC08/SRCH02/03 | 4문자열에서 한글 '전사' 부분 검색 비교 | unicode61 1, instr 3, trigram MATCH 2글자0/3글자2 | PASS | 한계 재현 및 대안 가능성만; 제품 검색/성능 아님; results.korean_search_probe |
| P04-E08 | DTO02 | frozen dataclass 내부 list 변경 여부 | list 변경 가능 | PASS | 얕은 frozen만으로 불변 보장 안 됨; 제품 DTO 시험 아님; results.dto_probe |
| P04-E09 | IDX-AC05/09, D07 | 격리 파일 DB WAL 생성 | mkdir WinError2, sqlite unable to open database file | BLOCKED | ENVIRONMENT_LIMITATION; stderr.log / results.wal_probe |
| P04-E10 | COM-AC01/DSVC04 | 같은 상대경로 Base+Workshop 보존 | antiquarian.art Base1+Workshop3, 다른 SHA/같은 SHA 양쪽 존재 | PARTIAL | 폴더/파일 사례, 제품 RecordID 및 게임 winner 미검증; results.multi_source_example |

## 실파일 해석
게임 트리는 추가 도구/사용자 DLC가 섞인 현재 설치 snapshot이며 순정 배포물로 보증하지 않는다. LOC/LOC2는 바이트와 지문만 신규 확보했다. Upgrade/장신구·manifest/인코딩 이상·관계 연쇄는 기존 ENV-06/Notion 직접 검증 기록을 우선 재사용했고 이번 전수 파싱을 주장하지 않는다. combat atlas PNG는 anim 옆에 없지만 crusader_A~D/anim에 실제 존재한다. FileRef의 단순 sibling exists=false를 리소스 전체 누락으로 확대하면 안 된다. smite FX의 skel/atlas/png는 존재만 확인, 재생 미실행.

## 성능
실제 파일 목록 열거 한 번은 Base/DLC 2.449초, Workshop 3.184초였다. 이는 pathlib 디렉터리 순회 wall time이며 cold cache/저장장치/메모리/GUI 부하를 통제하지 않았다. 검색 p95, 대규모 인덱싱/증분/취소 응답성 및 제품 성능 합격값으로 쓰지 않는다. 검색 4행 비교에 성능 주장을 붙이지 않는다.

## AC별 상태
후보 요약 문서가 범위별 조건만 제공한 경우 그 요약 이상으로 ID 의미를 만들어내지 않았다. 아래 전부 제품 구현 시험 NOT_RUN. 정적/독립 근거는 위 시험표이며 수락 상태 대체 금지.

| 원문 후보 | 관련 PLAN | 연결 COM | 상태 | 원인 |
| --- | --- | --- | --- | --- |
| DTO01 | 04-02 | COM-AC01/07/09/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DTO02 | 04-02 | COM-AC01/07/09/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DTO03 | 04-02 | COM-AC01/07/09/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DTO04 | 04-02 | COM-AC01/07/09/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DTO05 | 04-02 | COM-AC01/07/09/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DTO06 | 04-02 | COM-AC01/07/09/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DSVC01 | 04-03 | COM-AC01/02/03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DSVC02 | 04-03 | COM-AC01/02/03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DSVC03 | 04-03 | COM-AC01/02/03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DSVC04 | 04-03 | COM-AC01/02/03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DSVC05 | 04-03 | COM-AC01/02/03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DSVC06 | 04-03 | COM-AC01/02/03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| DSVC07 | 04-03 | COM-AC01/02/03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| SRCH01 | 04-04 | COM-AC03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| SRCH02 | 04-04 | COM-AC03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| SRCH03 | 04-04 | COM-AC03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| SRCH04 | 04-04 | COM-AC03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| SRCH05 | 04-04 | COM-AC03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| SRCH06 | 04-04 | COM-AC03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| SRCH07 | 04-04 | COM-AC03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| SRCH08 | 04-04 | COM-AC03/07/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| VIEW01 | 04-05 | COM-AC01/04/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| VIEW02 | 04-05 | COM-AC01/04/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| VIEW03 | 04-05 | COM-AC01/04/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| VIEW04 | 04-05 | COM-AC01/04/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| VIEW05 | 04-05 | COM-AC01/04/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| VIEW06 | 04-05 | COM-AC01/04/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| NAV01 | 04-06 | COM-AC04 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| NAV02 | 04-06 | COM-AC04 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| NAV03 | 04-06 | COM-AC04 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| NAV04 | 04-06 | COM-AC04 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| NAV05 | 04-06 | COM-AC04 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| NAV06 | 04-06 | COM-AC04 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| PREF01 | 04-07 | COM-AC03/07/10 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| PREF02 | 04-07 | COM-AC03/07/10 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| PREF03 | 04-07 | COM-AC03/07/10 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| PREF04 | 04-07 | COM-AC03/07/10 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| PREF05 | 04-07 | COM-AC03/07/10 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| PREF06 | 04-07 | COM-AC03/07/10 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| PREF07 | 04-07 | COM-AC03/07/10 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| WORKS01 | 04-08 | COM-AC05~08/11 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| WORKS02 | 04-08 | COM-AC05~08/11 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| WORKS03 | 04-08 | COM-AC05~08/11 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| WORKS04 | 04-08 | COM-AC05~08/11 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| WORKS05 | 04-08 | COM-AC05~08/11 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| WORKS06 | 04-08 | COM-AC05~08/11 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| WORKS07 | 04-08 | COM-AC05~08/11 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| WORKS08 | 04-08 | COM-AC05~08/11 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| CONTRACT01 | 04-09 | COM-AC05/07~10/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| CONTRACT02 | 04-09 | COM-AC05/07~10/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| CONTRACT03 | 04-09 | COM-AC05/07~10/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| CONTRACT04 | 04-09 | COM-AC05/07~10/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| CONTRACT05 | 04-09 | COM-AC05/07~10/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| CONTRACT06 | 04-09 | COM-AC05/07~10/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| CONTRACT07 | 04-09 | COM-AC05/07~10/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |
| CONTRACT08 | 04-09 | COM-AC05/07~10/12 | NOT_RUN | NOT_IMPLEMENTED; 독립 probe와 분리 |

### COM-AC01~12

| ID | 조건(원문) | 제품 상태 | 확보/미확보 |
| --- | --- | --- | --- |
| COM-AC01 | 동일 ID 복수 출처 | NOT_RUN | 실파일 복수 출처만 확보 |
| COM-AC02 | 스캔 부분 오류 | NOT_RUN | 실제 구현·통합 시험 미확보 |
| COM-AC03 | scope/언어/fallback | NOT_RUN | 한글 SQL 비교만 확보 |
| COM-AC04 | 관계 미지원/복귀 | NOT_RUN | 실제 구현·통합 시험 미확보 |
| COM-AC05 | 원본 쓰기 거부 | NOT_RUN | 실제 구현·통합 시험 미확보 |
| COM-AC06 | Drop 충돌/부분 실패 | NOT_RUN | 실제 구현·통합 시험 미확보 |
| COM-AC07 | stale revision/중복 승인 | NOT_RUN | 실제 구현·통합 시험 미확보 |
| COM-AC08 | 필수 검증/미승인 Export 차단 | NOT_RUN | 실제 구현·통합 시험 미확보 |
| COM-AC09 | UI/MCP 동일 조회 | NOT_RUN | 실제 구현·통합 시험 미확보 |
| COM-AC10 | MCP OFF/실패 독립 | NOT_RUN | 실제 구현·통합 시험 미확보 |
| COM-AC11 | PPTX/XLSX/DOCX/TXT | NOT_RUN | 실제 구현·통합 시험 미확보 |
| COM-AC12 | 누락/파싱 실패/미지원 분리 | NOT_RUN | 실제 구현·통합 시험 미확보 |

기존 PLAN-03 후보66 NOT_RUN 및 TV-D PARTIAL9/NOT_RUN1을 유지한다. ERR/TASK/SAFE/MCP-T는 상위 문서 연결만 확인했으며 구현 negative test를 PASS 처리하지 않았다. raw evidence는 evidence-local/plan04-probe-results.json, pytest.log, stderr 로그와 MANIFEST.json을 함께 보관한다.

