# PLAN-04 REVIEW HANDOFF

> GitHub 게시본 · 2026-12-05 KST: 사용자 요청에 따라 검증 보고서 4개만 기존 Draft PR #2 브랜치에 반영한다. 본문의 '게시/commit 없음'은 최초 감사 종료 시점의 기록이다. 원시 로그·Notion 사본·경로 목록·진단 스크립트는 로컬 전용이며 저장소에 포함하지 않는다. 아래 evidence-local 경로는 검증 당시 로컬 증거 위치이며 GitHub 링크가 아니다. 분석 기준 커밋과 이번 문서 게시 커밋을 구분한다. 승인 설계·완료 상태·위험·권리 게이트는 변경하지 않는다.

2026-12-05 KST · GPT PLAN-04-10 입력. 기술 종합 판정 **REVISION_REQUIRED**. 이는 PLAN-04-10 설계 완료 판정이 아니다. PLAN-02/03 완료/승인 및 PLAN-04-01~09 승인 유지. 승인 원문 수정 없음.

## 확정 사실
- Notion Registry/Library와 PLAN-04-01~09 전체, PLAN-02-10 D01~08, PLAN-03-01~10 및 관련 API/데이터/UI/MCP 기준을 읽었다. Library는 Registry를 공식 기준으로 지정한다.
- PR #2 OPEN Draft, docs/plan-02-architecture-review HEAD 7ea5a39b345302152e3f16b26334417fc986d012. main f690cfc6a140fcba535ce1736ae03bd869b7f49b. 비교 변경 8개 전부 설계 문서.
- 로컬 checkout은 chore/sdd-v1-environment / c5086a6ff21a96d7f8d4763c77a6007b1b754643이며 전후 clean. 원격 integration HEAD와 다르다. checkout/원본/사용자 변경사항을 손대지 않았다.
- 주요 제품 서비스 Stub/미구현, 26 Python 파일 compile/AST 및 정적 import cycle0, NotImplementedError 포함 메서드25. 9개 기존 시험 PASS는 모델/Stub 확인만이다.
- 승인 논리 allowlist 재계산 40모듈/97간선/순환0. 제품 import/업무 dispatch의 전체 준수 보증 아님.
- 실제 설치 및 Workshop 45,166 파일 열거, 표본10개 hash 전후 동일, 두 참고 ZIP hash 일치.
- 한글 '전사'에서 unicode61은 token만, instr는 부분 문자열, trigram MATCH는 2글자0/3글자2 결과. 최소1글자 요구를 trigram 단독으로 충족한다고 볼 수 없다.
- 파일 기반 SQLite 신규 probe는 환경 제약 BLOCKED. 메모리 검색 시험과 과거 WAL 기록을 구별했다.

## D01~D08 계승 대조

| 결정 | 승인 설계 대조 | 실제 구현 / 인계 |
| --- | --- | --- |
| D01 | A06/I13 read-only; A05 A04-only 현행 해석 | 04-01/03/04 문구 P04-I01 정합화; DI negative NOT_RUN |
| D02 | 등록 결과→호출자의 RefreshSource→I12 고정 handler→A04, 저장/제출실패/재시작 재요청 | 04-03은 세부 시그니처 생략, 상위 종료 인계 보충 참조 명시 권고; 실제 handler 없음 |
| D03 | A16→A13 committed registry, draft 제외 | API-COM list_workspaces 유지; registry 구현 없음 |
| D04 | A03→I03만, A04가 I06/I07 조율 | legacy parser 역호출 관측 없음; 최종 runtime 미검증 |
| D05 | 원본 내부 RO/reveal, Workspace만 외부 편집 | FileLoader read 일부 외 제품 기능 미구현 |
| D06 | path/handle/identity/TOCTOU fail closed | Windows 최종 쓰기 negative/race 시험 NOT_RUN; PLAN06/09 |
| D07 | writer/committed snapshot/journal, revision 분리, commit 후 취소 의미 | Result/Task 후보 문서 정합, 실제 worker/저장/복구 없음 |
| D08 | 선택 이관/독립 구현/권리 OPEN | 기존32행 재사용, ZIP 원본 일치; 코드 복사/runtime 추가 없음 |

PLAN-03-10 §2는 이미 A05 문구를 A04-only로 해석하도록 명시했다. 이것이 과거 04-03 승인 본문을 자동 수정한 것은 아니다. §3의 source/scan/parse/identity/index/loc/relation/resource 계약과 AC66, §5의 후속 인계 및 기존 위험을 유지했다. C01~03/P01~08/Q01~10은 독립 진단이며 제품 AC 분모와 무관하다.

## Issue Register

| ID | 심각도 | PLAN/요구사항 | 코드/문서 경로 | 문제 | 근거(사실/추론 구분) | 제안 | 영향 범위 | 상태 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P04-I01 | HIGH | 04-01/03/04/10, D01/D04, DEP | Notion 04-01/03/04; 제품 A05 없음 | A05에 A07 read 주입/직접 호출 문구 | 사실: 04-04 A05→A04/A07(read), 상위는 A04-only. 추론: 그대로 구현하면 경계 위반 가능 | GPT가 현행 상위 해석을 명시하고 문구 정합화 검토, 사용자 변경관리 준수 | PLAN04/05/09/10 | OPEN DESIGN_CONFLICT |
| P04-I02 | HIGH(구현 게이트) | 04 전반, COM-AC01~12 | backend/index/store.py, parser/darkest_parser.py, src/dd_viewer/bootstrap.py | 설계 요구와 구현 공백 | 사실: Stub/Protocol 부재. 미구현은 설계 승인 취소 근거 아님 | 구현 후 제품 시험, Stub 통과를 수락으로 계산 금지 | PLAN05~10 | OPEN NOT_IMPLEMENTED |
| P04-I03 | MEDIUM | 04-02/05, DTO/VIEW/COM01/12 | backend/models/data_record.py,file_ref.py; services/hero_service.py | SourceID/revision/Result/미확인 상태/메서드 차이 | 사실: mutable 모델, exists=False 기본, localization 메서드2개 없음 | 기존 이름 호환 adapter와 정확 SourceID/Resolution 경계를 후속 구현에서 검증 | PLAN04/06/07/09 | OPEN |
| P04-I04 | HIGH(쓰기 게이트) | 04-08/09, D06/D07, SAFE/TASK | backend/services/workspace_service.py | 보호·승인·replay·durable journal·lock 실증 없음 | 사실: import_files Stub. 파일 WAL 시험도 환경 제약 | PLAN06/09의 실제 Windows 구현+장애 시험까지 쓰기/출력 승인 보류 | PLAN06/08/09/10 | OPEN |
| P04-I05 | MEDIUM | 04-04, Q01~52, SRCH02/03, TV-D05 | plan04_probe.py / IndexService 미구현 | FTS5 단독 한글 부분 검색 제한 | 사실: 4행 독립 비교. 성능/정규화/1글자 미검증 | 1~2글자 instr/다른 안전 대안과 3글자 이상 후보 인덱스 비교, 방식 확정은 별도 | PLAN04/05 | OPEN INSUFFICIENT_EVIDENCE |
| P04-I06 | MEDIUM | 03-09/10, 04-10 | Notion 03-09 원시 파일 참조 | P/Q/C/A 원시 로그·스크립트 미확보 | 사실: hash/요약은 존재, 제한 탐색에서 원본 못 찾음 | 원보관 위치/파일 회수, 기존 SHA 대조 후 재현 | PLAN04/10 | OPEN INSUFFICIENT_EVIDENCE |
| P04-I07 | LOW | 04-10/ENV | 로컬 checkout / PR #2 | 로컬과 원격 검증 버전 차이 | 사실: branch/HEAD 다름, dirty 없음 | 인계에 두 버전 병기; 이번 범위에서 자동 pull/merge 안 함 | 모든 후속 구현 | OPEN |
| P04-I08 | MEDIUM | 04-03/05, RES | ResourceService 미구현; GAME Crusader atlas | Atlas 옆 PNG 부재를 세트 누락으로 오인 위험 | 사실: PNG는 A~D skin/anim에 존재. 추론: 단일 경로 resolver 오류 가능 | Source/skin/action context와 후보/evidence 보존, 게임 우선순위 추정 금지 | PLAN07 | OPEN |

## 미확인과 제안
실제 override/활성 DLC, LOC2 모든 변종·역변환, Spine2.1.25/재생·해제, Save 디코딩, 영웅 계산, 패키지 게임 인식, Windows 경로 race, 대량 검색·메모리·GUI/IME, schema migration/cursor/identity 지속성은 미확인이다. 구체 신규 시그니처·검색 방식·불변 컬렉션은 제안이며 승인 원문 대체나 구현을 하지 않았다. FAV-004 공백은 해결하지 않았다.

## 사용자 결정
최종 PLAN-04 설계 완료/주요 변경은 GPT 및 사용자 판단으로 남긴다. P04-I01은 기존 상위 결정의 명확화로 처리 가능한지 GPT가 판단해야 한다. 새 간선/서비스/출력 형식 추가는 제안하지 않는다. 권리·기술 위험 해제 또는 main merge는 승인받은 바 없다.

## 후속 PLAN 영향

| PLAN | 인계 |
| --- | --- |
| 05 | A04-only 서비스 주입, IME/generation/cancel UI, stale 복원 및 고정 refresh handler |
| 06 | committed registry/identity backup, Source/Workspace 분리, single writer/journal/recovery/권한 negative |
| 07 | Hero 호환 projection/ResourceSet/Spine/Save/계산; 다른 Viewer 상세 확장 금지 |
| 08 | Localization/모드 제작·관리/게임 패키징 권리와 실제 적용 분리 |
| 09 | 보호된 Export, 승인 fingerprint/replay, 문서4형식, MCP 기본 OFF/동일서비스 |
| 10 | 실제 import/DI/dispatch/권한/수락 통합, 원시 evidence 재현, 사용자 최종 승인 |

RISK-IDENTITY/RUNTIME/LOC2/WRITE/PACKAGE/LOADORDER/SAVE 전부 OPEN. 외부 코드 권리 OPEN. ADAPT도 동작·아이디어 참고 및 독립 구현만. 실행 파일 실행 없음.

## 산출물과 재현
- docs/audit/PLAN-04-SOURCE-GAP-AUDIT.md: 자료·버전·Evidence Inventory·최소 제공 요청
- docs/audit/PLAN-04-TECHNICAL-VERIFICATION.md: PLAN별/AC별 상태·신규 시험·환경·명령
- docs/audit/PLAN-04-CONTRACT-AUDIT.md: 20서비스·DTO·실제 메서드·의존성
- docs/audit/PLAN-04-REVIEW-HANDOFF.md: 본 인계 및 Issue
- docs/audit/plan04_probe.py: 독립 read-only/메모리 SQL 진단 스크립트, 머신별 경로 포함 로컬 전용
- evidence-local/: Notion/GitHub 읽기 사본, LOCAL-PATHS.md, JSON/pytest/실패 로그, MANIFEST.json. 원본 게임/Save/외부 소스 본문 복사 없음. 이 폴더 전체 게시 금지.

실제 변경은 현재 허용 workspace의 문서/증거/진단 스크립트뿐이다. 기존 두 감사 문서 및 실제 repository/code/Notion/게임/Save/참고 ZIP을 수정하지 않았다. git commit/push/PR 수정/merge 없음. GitHub에 산출물을 게시하지 않았다. 재현 명령은 TECHNICAL-VERIFICATION 참조.

