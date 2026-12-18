# PLAN-01-07 — MCP traceability (Draft)

Confirmed requirements, unexecuted verification. Historical repository 404 and pre-Plan gate are source history, not current access status. Environment/Plan baseline does not certify MCP.

## MCP
Source: https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d

## 1. 목적 및 승인 범위

2026-12-03 사용자 결정: SDD v1은 외부 AI 주도 MCP Server를 포함한다. 최초 DD1 기능 구현 우선. 세부 요구사항은 사용자 위임에 따른 추천 채택안이다. Confirmed는 요구사항 방향에 한정하며 기술 검증 및 구현 완료를 의미하지 않는다. Plan, Tasks, Implement는 이번 범위 제외.

외부 AI는 분석·판단·작업 계획을 담당하고 프로그램은 기존 Backend Service로 조회·계산·검증·Workspace 변경·Export를 수행한다. UI와 MCP는 동일 서비스와 원본 보호 정책을 사용한다. MCP가 없거나 실패해도 일반 프로그램 기능은 독립적으로 작동한다.

## 2. Specify — 기능 요구사항

P0는 MCP 활성화 시 필수 안전 조건이며 기존 DD1 핵심 구현 순서를 앞당기지 않는다. P1은 v1 연동 목표, P2는 기존 기능이 지원되는 경우에만 제공한다.

| ID | 입력 | 처리 | 출력 / 수락 기준 | 우선순위 |
| --- | --- | --- | --- | --- |
| MCP-001 | 설정 ON/OFF | 외부 연결 허용 상태 관리, 기본 OFF | 비활성 상태 호출 거부, 일반 UI 유지 | P0 |
| MCP-002 | 외부 클라이언트 연결 | MCP 초기화·기능 협상·연결 확인 | 연결 상태, 실패 사유, 재연결 가능 | P1 |
| MCP-003 | 도구 목록 요청 | 구현 및 권한 확인된 서비스만 등록 | 도구 이름·설명·입력 규격, 미구현 도구 미노출 | P1 |
| MCP-004 | 검색어·필터·Source | 기존 Search/Data Index 조회 | 페이지 단위 결과, record\_id·data\_id·Source 보존 | P1 |
| MCP-005 | record\_id·언어 | 기존 Viewer/Localization 서비스 호출 | 정규화 값·원본 근거·누락 상태, ID fallback 유지 | P1 |
| MCP-006 | record\_id·관계 범위 | 기존 Relation Index 정방향/역방향 조회 | 근거 있는 연결, 추론은 별도 제안으로만 표시 | P1 |
| MCP-007 | 분석 대상·비교 기준 | 검증된 스탯·스킬·효과·전투/던전 데이터 제공 | 외부 AI 분석에 필요한 수치·조건·출처·미지원 상태 | P1 |
| MCP-008 | Workspace 대상·변경 요청 | 기존 편집 서비스로 변경안 미리보기 | 변경 전후·영향 범위·충돌·검증 결과; 아직 저장 안 함 | P1 |
| MCP-009 | 승인된 변경안·revision | 승인과 현재 상태 재확인 후 Workspace에만 적용 | 성공/Skip/실패 구분, 변경 이력, 원본 불변 | P0 |
| MCP-010 | Workspace·검증 요청 | 기존 Validation 서비스 호출 | 오류·경고·미검증 구분, 오류 시 Export 차단 | P1 |
| MCP-011 | 검증된 Workspace·출력 요청 | 별도 승인 후 기존 Custom Mod Export | 출력 경로·결과·실패 원인; 원본 덮어쓰기 금지 | P1 |
| MCP-012 | 접근 정책·도구 호출 | 최소 권한·등록 경로·대상 검사 | 범위 밖/원본 쓰기/임의 명령 거부 | P0 |
| MCP-013 | 요청 및 결과 | 작업 이력·오류 기록, 민감정보 제외 | 시각·도구·대상·승인·결과 추적 | P0 |
| MCP-014 | 실패·중단·동시 변경 | 중복 적용 방지, 저장 충돌 검출, 기존 저장본 보호 | 안전 실패 및 재시도 가능, 부분 성공 명시 | P0 |
| MCP-015 | 지원 기능 요청 | 기존 모드/스킨/번역/설명집 서비스 재사용 | 기존 기능의 범위 내 결과; 미구현은 미지원 | P2 |

## 3. 사용자 시나리오

- 외부 AI에서 영웅 스킬 사용 위치·대상·효과·버프를 조회하고 비교한다.
- 전체 난이도 분석 시 영웅·몬스터·던전·경제 등 구현된 데이터만 조회한다. 기준 및 계산식이 검증되지 않으면 추정/미검증으로 표시한다.
- 여러 레코드의 수정안을 생성하고 사용자 승인 후 Workspace에 일괄 반영한다. 검증 후 별도 승인으로 Custom Mod를 Export한다.
- 관계 누락·충돌·번역 오류를 찾아 기존 도구를 호출한다. 자동으로 근거 없는 관계나 게임 규칙을 생성하지 않는다.

## 4. Clarify — 위임 결정

| ID | 결정 |
| --- | --- |
| MCP-C01 | 외부 AI 주도, 자체 AI Provider/Orchestrator/채팅 UI 제외 |
| MCP-C02 | 로컬 stdio 우선 후보; 원격 HTTP는 v1 필수 아님. 실제 클라이언트 호환 검증 전 전송 방식 확정 금지 |
| MCP-C03 | 기본 OFF, 활성화 후 조회 도구만 기본 허용; 사용자 선택 Source/Workspace 범위 |
| MCP-C04 | 수정·삭제·덮어쓰기·Export는 사용자 명시 승인; 일괄 변경은 승인된 변경안 범위만 자동 실행 |
| MCP-C05 | 원본 게임·모드·세이브 수정/삭제 금지, 임의 파일 접근·셸 실행 금지 |
| MCP-C06 | AI 분석과 실제 계산값 구분; 검증된 계산 서비스만 확정 수치 제공 |
| MCP-C07 | Direct/Derived 근거 관계와 AI 제안 분리. 도감 영웅 관계 자동 생성 금지 |
| MCP-C08 | 기존 ID 및 Source 보존; 적용 우선순위 미확정 정책을 AI가 임의 결정하지 않음 |
| MCP-C09 | 일반 UI와 MCP의 동시 변경은 revision 확인 및 충돌 거부; 재시도 중복 적용 금지 |
| MCP-C10 | 다중 게임, 범용 Adapter 구현, 자체 분석 엔진, 무인 예약 실행은 v2 또는 후속 검토 |
| MCP-C11 | 외부 AI로 전송될 데이터 범위를 사용자가 확인; 세이브 및 민감한 경로 기본 제외, 로그에 비밀정보 저장 금지 |
| MCP-C12 | 기존 기능 구현 순서 유지; 미구현 서비스에 가짜 결과/도구 제공 금지 |

## 5. 중복 및 충돌 검사

SDD DB 전체 23개 행의 ID/상태/요약 조회 완료(기존 Hero Viewer 두 버전 포함). 관련 본문 확인을 중심으로 신규 MCP 범위의 중복을 검사했다. 기존 문서 전체의 상호 충돌을 재감사한 것은 아니다.

| 검사 ID | 기존 요구사항 | 판정 및 처리 |
| --- | --- | --- |
| MCP-D01 | <mention url="https://app.notion.com/p/41cc68f5db4c811dbe02f4052abffb36">SDD-CORE-001 — 프로젝트 공통 원칙 — v1.0</mention> | 원본 보호 재사용, AI 예외 금지 |
| MCP-D02 | <mention url="https://app.notion.com/p/41cc68f5db4c81e0b700d7274fe7ac87">SDD-DS-001 — 데이터 소스 등록 및 탐색 — v1.0</mention> / <mention url="https://app.notion.com/p/41cc68f5db4c81079e30f2d3429bbffe">SDD-DATA-001 — Parser·Normalization·Index — v1.0</mention> | 별도 파서/인덱스 금지, Source 및 실제 참조 유지; Override 미확정 유지 |
| MCP-D03 | <mention url="https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a">SDD-VIEW-001 — 공통 Viewer 검색·목록·상세 — v1.0</mention> | 검색·상세·관계 재사용, UI 이동과 API 조회 분리 |
| MCP-D04 | <mention url="https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926">SDD-HERO-001 — Hero Viewer 요구사항 — v1.1</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c">SDD-HERO-BUILD-001 — 영웅 구성 요구사항 정의서 — v1.0</mention> | 스킬 범위·가상 구성·전투 계산 재사용; 미검증 계산 및 연속 턴 시뮬레이션 강제 추가 금지 |
| MCP-D05 | <mention url="https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7">SDD-HERO-CODEX-001 — 영웅 도감 요구사항 정의서 — v1.0</mention> / <mention url="https://app.notion.com/p/41cc68f5db4c817a95dbd2b7efd232d9">SDD-CURIO-001 — Curio·Quirk·Trinket 관계 Viewer — v1.0</mention> | 자동 관계 생성 금지, 실제 근거 및 사용자 등록 정책 유지 |
| MCP-D06 | <mention url="https://app.notion.com/p/41cc68f5db4c811fbf9fcc4665c6b09d">SDD-LOC-001 — Localization 조회 및 다국어 처리 — v1.0</mention> | 기존 조회·fallback 재사용, 미확정 loc2 병합 및 생성 정책 확대 금지 |
| MCP-D07 | <mention url="https://app.notion.com/p/41cc68f5db4c815dad90f2931cf3eb83">SDD-WORK-001 — Workspace Copy 및 Export — v1.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1">SDD-HERO-LIST-001 — 영웅 목록·영웅 카드 요구사항 — v1.1</mention> | 기본 Skip·통지, 승인 없는 덮어쓰기 금지 |
| MCP-D08 | <mention url="https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc">영웅 설정 — SDD 요구사항 정의서</mention> | 영웅 설정/스킨/모드 생성/내보내기 책임 분리 유지, 가상 구성과 실제 편집 분리 |
| MCP-D09 | <mention url="https://app.notion.com/p/41cc68f5db4c81ef93bbf2ef9db55680">SDD-UI-001 — Toolbar·Sidebar·Viewer UI 동작 — v1.0</mention> | 기존 설정 메뉴에 MCP 항목만 추가; AI 채팅 UI 제외 |
| MCP-D10 | <mention url="https://app.notion.com/p/41cc68f5db4c81b09533fb6dc500f47c">SDD-TEST-001 — 수락 기준 및 변경 검증 — v1.0</mention> | 요구사항 승인과 실제 검증 분리 |
| MCP-D11 | <mention url="https://app.notion.com/p/41cc68f5db4c817a9975daf9183246ad">SDD-DOC-003 — 해석 및 설명 — v1.0</mention> / <mention url="https://app.notion.com/p/41cc68f5db4c81dbbc2de80cf578bf3b">SDD-DOC-007 — 근거 및 오류 표시 — v1.0</mention> | 원본값·해석값 구분, 설명집 Export와 Custom Mod Export 구분; DOC 형식 충돌은 기존 검토 유지 |
| MCP-D12 | <mention url="https://app.notion.com/p/41cc68f5db4c811588f6db13ef91fd64">SDD-MON-001 — Monster 및 Dungeon Viewer — v1.0</mention> | 몬스터/던전 상세 필드 미확정, 전체 난이도 엔진을 신규 필수 범위로 확대하지 않음 |

신규 고유 범위는 MCP 연결/도구 공개/외부 접근 권한/승인/호출 이력/연결 실패 처리다. 기존 SDD 원문과 상태는 변경하지 않았다.

## 6. 수락 및 기술 검증 기록

실제 프로젝트 MCP 연결 검증은 미완료. GitHub DD-Solar1299/Project-Darkest-Dungeon 조회 결과 404 Not Found. 저장소 접근 또는 이름 확인 필요. 현재 실행 환경에 Python MCP SDK 미설치 확인. 프로젝트 MCP 실행 주소·서버 실행 파일·외부 클라이언트 연결 설정 미확보. Notion 연결 성공은 프로젝트 MCP 검증이 아니다.

| 테스트 ID | 검증 조건 | 기대 결과 | 현재 |
| --- | --- | --- | --- |
| MCP-T01 | 실제 서버/클라이언트 연결 | initialize, 기능 협상, tools/list | 미실행 |
| MCP-T02 | 실제 읽기 도구 호출 | UI와 동일 Source/record\_id/값 | 미실행 |
| MCP-T03 | OFF/권한 없음/미등록 경로 | 접근 거부 | 미실행 |
| MCP-T04 | 원본 쓰기/경로 이탈 요청 | 거부, 전후 파일 해시 동일 | 미실행 |
| MCP-T05 | 변경안 생성/승인/적용 | 승인 전 불변, 승인 범위만 Workspace 수정 | 미실행 |
| MCP-T06 | 오래된 revision/중복 요청/동시 수정 | 충돌 거부, 중복 적용 없음 | 미실행 |
| MCP-T07 | 오류 Workspace/Export 요청 | 오류 시 차단, 승인된 정상 출력만 생성 | 미실행 |
| MCP-T08 | 서버 종료/클라이언트 실패 | UI 정상, 오류 기록 | 미실행 |
| MCP-T09 | 미검증 계산/추론 관계 | 미지원/제안 표시, 확정값 생성 금지 | 미실행 |
| MCP-T10 | 대량 조회/로그/민감 데이터 | 페이지 처리, 범위 제한, 비밀정보 미기록 | 미실행 |

참고 규격: [Model Context Protocol 공식 문서](https://modelcontextprotocol.io/). 현재 문서에서 특정 SDK/클라이언트 호환성을 검증 완료로 주장하지 않는다.

## 7. Plan 진입 전 남은 조건

- 저장소 접근 복구 및 현재 서비스 계약 확인.
- 실제 MCP 서버와 대상 외부 AI 클라이언트 확보, 연결 및 읽기 호출 증거 기록.
- 기존 DD1 기능별 구현 상태 확인 및 도구 공개 가능 범위 확정.
- 전송 방식, 인증, 승인 전달 방식, 오류 계약, 버전 협상 및 동시성 기술 검증.
- 기존 SDD 미확정 계산/파서/Export 정책 유지 및 의존성 확인.

Specify 및 Clarify의 요구사항 결정은 기록 완료. 기술 검증은 차단 상태이므로 Plan 진입 준비 완료로 표시하지 않는다. 실제 Plan 문서·코드·GitHub 변경 없음.

## 8. 변경 이력

v1.0 — 외부 AI 주도 MCP를 SDD v1에 포함하는 사용자 결정과 위임 요구사항, 중복 검사, 기술 검증 차단 및 후속 수락 기준 등록.


## API
Source: https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def
사용자 최종 승인 요청에 따라 공통 서비스의 책임, 논리적 입출력, 출처·근거·revision, 권한, 오류 구분 및 COM-AC01\~12를 요구사항 기준으로 채택한다. 구체 타입/메서드명, 저장/전송/직렬화는 Plan 후보 유지. 즐겨찾기 재클릭 해제 및 동기화 확정. 게임 문자열 fallback은 선택 언어 → 참조 언어 → 영어 → Data ID. 대분류 도감 제외: 공용 Effect/Buff 등 편집은 v1 지원 범위만 허용하고 미지원은 사유 표시, 도감 설정으로 강제 이동하지 않는다. 영웅 설정/스킨/번역의 기존 지원 범위 유지. 과거 도감 라우팅은 후속 버전 후보. 기술 검증 및 AC 실행 미완료.
| WorkspaceRef | workspace\_id, revision; 저장된 불변 revision 참조 |
| ModComposition | composition\_id, workspace\_ref, items\[\], metadata, revision; 메뉴와 독립된 유형 |
| MergePlan | plan\_id, inputs\[WorkspaceRef 또는 SourceRef+snapshot\], decisions\[\], conflicts\[\], target, revision; 승인 전 변경 없음 |
| ValidationReport | report\_id, workspace\_ref, scope, ruleset\_revision, input\_fingerprint, issues\[\], status; 변경 시 stale |
| ExportRequest | workspace\_ref, report\_id, destination, metadata, approval\_ref; 최종 검증 별도 |
| [WorkspaceService.save](http://WorkspaceService.save)(workspace\_id, expected\_revision) | 저장된 WorkspaceRef; 성공 후 등록 이벤트, 복구 자동저장은 제외 | MB-01/CSET-016/020 |
| WorkspaceService.list\_revisions(ref), preview\_restore(ref,revision) | 이력 및 복원 후보; 복원은 새 revision | MB-13 |
| ValidationService.validate(workspace\_id,revision,scope) | ValidationReport; domain/integration/final 범위 | MB-15/20 |
| WorkspaceService.apply(preview,revision) | 변경 결과; 관련 검증 무효화 | MB-20 |
| ModExportService.preview(ref,revision,destination), export(approved\_preview) | 최종 검증 및 Custom Mod; 별도 승인 | MB-16 |
dirty/recovery\_draft는 마지막 명시 저장본과 분리. saved → validating → ready 또는 blocked; 변경 시 stale. Export 성공은 별도 결과 이력이며 이후 수정 가능. 저장 실패 이전 revision 유지. 검증은 해당 revision 및 의존성 fingerprint에 결합. 병합/분리/패치 staging 완료 후 저장·등록. 승인 토큰은 대상/변경/입력 revision에 한정, 재사용 및 stale 거부. 필수 오류/미확인 필수 규칙 차단. 경고 확인과 오류 해결 구분.
MB-AC01 명시 저장만 등록, 재시도 중복 없음. MB-AC02 동일 ID 다른 출처 보존 및 충돌 후보 표시. MB-AC03 병합/분리 실패 입력 및 마지막 정상본 불변. MB-AC04 누락 이슈 담당 설정 이동 후 수정·재검증. MB-AC05 필수 의존성 누락/순환 및 미확인 필수 규칙 출력 차단. MB-AC06 스킨 전문 검증 재사용. MB-AC07 수정 후 부모/자식/패치 영향 검증 stale. MB-AC08 직접 Export와 통합 Export 동일 최종 검증. MB-AC09 모드 관리 실제 적용 및 문서 출력 분리. MB-AC10 UI/MCP 권한·revision 동일 적용, 미구현 도구 미노출.
| RecordRef | entity\_type, record\_id, data\_id, source, source\_mod\_id?, revision?; DATA-001 data\_type은 동일 의미의 기존 필드로 매핑, 두 값 불일치 금지 |
| Result | status, data?, evidence\[\], warnings\[\], errors\[\], verification, revision?; status는 ok/partial/error 후보, 검증 상태는 별도 |
| Page | items\[\], total?, next\_cursor?, index\_revision; 안정 정렬과 페이지 중복 방지, 변경 시 재조회 |
| ChangePreview | preview\_id, workspace\_id, base\_revision, changes, conflicts, validation, approval\_scope; 승인 전 저장 금지 |
| IndexService | refresh(scope), get(record\_id), resolve(type,data\_id,source?) | revision/정확 레코드 또는 후보 목록; 임의 Override 금지 |
| NavigationService | resolve(RecordRef,capability), back(context) | route 또는 미구현 사유; UI만 이동, MCP 조회와 분리 |
| WorkspaceService | create/copy, import\_files(paths), preview(changes), apply(preview,revision), save/recover | workspace/ref/revision, 파일별 copied/skipped/conflict/error; Main Content Drop은 보관→편집 복사, 원본 불변 |
| ValidationService | validate(workspace\_id,revision,scope) | 오류/경고/미검증/근거; 필수 오류 또는 미확인 필수 규칙 출력 차단 |
| ModExportService | preview(workspace,revision,destination), export(approved\_preview) | Custom Mod 출력/검증/실패/복구 결과; 별도 승인, 원본 경로 금지 |
| MCP Adapter | list\_tools(), invoke(tool,args,context) | 동일 Backend 결과; 기본 OFF, 권한 범위, 승인/revision 확인, 미구현 미노출 |
오류명 후보: NOT\_FOUND(정확 레코드 없음), AMBIGUOUS(복수 후보), INVALID\_INPUT, INVALID\_PATH, ACCESS\_DENIED, UNSUPPORTED, PARSE\_ERROR, RESOURCE\_MISSING, STALE\_REVISION, CONFLICT, APPROVAL\_REQUIRED, VALIDATION\_FAILED, IO\_ERROR, CANCELLED. 빈 정상 목록은 ok+\[\]; 부분 성공은 partial 및 항목별 상태. 미검증 값은 verification으로 표시하며 정상 수치로 추정하지 않는다. 오류는 code/message\_key/context/retryable 후보로 전달하고 UI가 번역한다. MCP는 절대 경로·세이브·비밀정보 기본 제외. 원본 수정/삭제 및 임의 명령은 모든 호출자에게 금지. UI/MCP 동시 변경은 revision 검사, 동일 승인 요청 중복 적용 방지. 실제 원자성/롤백/저장 방식은 Plan에서 결정.
| COM-AC01 | 동일 ID 복수 출처 조회 | 정확 참조 또는 후보 반환, 임의 병합 없음 |
| COM-AC05 | 원본 쓰기/경로 이탈 요청 | 거부 및 원본 해시 불변 |
| COM-AC07 | 오래된 revision/중복 승인 | 충돌 거부, 중복 적용 없음 |
| COM-AC08 | 필수 검증 실패/미승인 Export | 출력 차단 |
| COM-AC09 | UI와 MCP 동일 조회 | 동일 record\_id/source/value/evidence, 권한 차이만 적용 |
| COM-AC10 | MCP OFF/연결 실패 | 외부 호출 거부, UI 독립 작동 |
<mention url="https://app.notion.com/p/418c68f5db4c8120805ec33a3a862dad">DATA-001 — 공통 데이터 모델 — v1.0</mention> / <mention url="https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a">SDD-VIEW-001 — 공통 Viewer 검색·목록·상세 — v1.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention> / <mention url="https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2">REQ-EDIT-001 — Workspace·Import·Export 요구사항 — v1.0</mention> / <mention url="https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8">REQ-COM-002 — 화면 공통 상태·검색·즐겨찾기 — v1.0</mention>.
미확정: UUID 영속화, cursor 구현, transport/인증, 비동기/캐시/성능, 실제 DD1 Override/loc2/Spine/계산/패키징, Import 부분 실패 롤백, 즐겨찾기 해제 UX. 기존 MCP Plan gate 유지. 신규 논리 계약은 Review 제안이며 사용자 승인 및 기술 검증과 구분.
RecordRef/RouteRegistry/NavigationContext/NavigationService 채택 방향. 정확한 출처 및 복수 후보 보존, 누락/오류/미지원 구분, UI와 MCP 동일 조회·권한·검증, 조회와 화면 이동 분리. API 시그니처·전송·오류코드·페이지 구현은 Plan에서 확정.

## CORE
Source: https://app.notion.com/p/41cc68f5db4c811dbe02f4052abffb36

## 2026-12-03 — FIN 승인 정리

사용자 FIN 권장 처리 위임: 원본 보호·출처 구분 확정; 실제 Override 보류. 아래 Draft/승인 대기 문구는 과거 이력. Confirmed는 기능 요구사항에 한정하며 보류 설계 및 실제 검증을 승인하지 않는다.

## 2026-12-03 — CL-A 권장 처리 및 현행 기준

공통 원칙 유지. 탐색 순서 Base/Local/Workshop/Custom은 실제 게임 로드 순서와 별개. 동일 ID 출처 구분, 원본·Save 불변, Workspace만 편집, 필수 오류 및 미확인 필수 규칙 출력 차단. 승인과 검증 분리.

사용자 권장 처리 위임에 따른 기능 기준. 기존 ID/버전 및 다른 미확정 항목 유지. 구현 테스트 미실행.

## 목적

프로젝트 공통 원칙에 대한 SDD Specify 기준을 정리한다.

## 요구사항

- 원본 Base Game / Local Mod / Steam Workshop / User Custom 파일 및 별도 Save 영역은 읽기 전용이다.
- 수정은 Workspace Copy에서만 수행하고 결과는 Export를 통해 Custom Mod로 생성한다.
- 출처 구분: Base Game, Local Mods, Steam Workshop Mods, User Custom Mods.
- 확정된 요구사항은 Notion에서 관리하며 AI 제안은 승인 전 Draft다.

## 수락 기준 (초안)

- [ ] 원본 파일 변경 여부를 검사할 수 있다.
- [ ] 원본과 사용자 변경값을 구분한다.

## 미확정 / 차기 버전 검토

- 출처 순서와 충돌 시 적용 우선순위는 별도 정책 검토

## 승인 및 검증 구분

- 원본 근거의 승인 상태: 기존 확정
- 이 SDD 전환 문서 자체는 Draft v1.0이며 별도 사용자 승인 전까지 Confirmed로 변경하지 않는다.
- 구현 완료와 테스트 통과 여부는 GitHub와 검증 기록을 통해 별도 확인한다.

## 원본 근거

<mention url="https://app.notion.com/p/419c68f5db4c811c8e72da2d4eec454d">프로젝트 가이드 — 문서·개발·AI 협업</mention>

## 변경 이력

- v1.0 (2026-11-18): 기존 프로젝트 요구사항을 SDD 형식으로 최초 이관. 미확정 사항은 보류.


## TEST
Source: https://app.notion.com/p/41cc68f5db4c81b09533fb6dc500f47c
사용자 FIN 권장 처리 위임. AC-G01\~15 및 기존 개별 AC를 요구사항 수락 기준으로 채택. MB-01\~20은 API-COM-001의 MB-AC01\~10과 각 행 출력 기준을 함께 적용. 전체 개별 ID별 전수 매핑은 미완료이며 Plan의 추적성 작업으로 인계; 테스트 미실행.
Plan/Verify 인계: 저장/복구/트랜잭션, Parser 형식 및 Override/로드 순서, 실제 게임 규칙 및 의존성, loc2, Spine/FX, 전투 계산, 패키징, UI 반응형/키보드, 문서 템플릿/이미지/확률, MCP 권한/전송, 성능 및 자동화 테스트. 후속 대분류 상세 제외. 이번 대화의 이후 작업은 모드 생성만; 공통 상세 설계는 별도 대화. 요구사항 기준 승인과 전수 추적/구현 검증 완료는 별개.
| AC-G01 | CORE/COM-X09 | 원본 조회·편집·출력 | 원본 및 Save 불변, Workspace만 변경 |
| AC-G14 | MCP/COM-X10 | 외부 AI | 기본 OFF, 권한 없는 변경 거부, 승인 및 revision 충돌 처리 |
| AC-G15 | COM-X12/TEST | 검증 기록 | ID·입력·기대·실제·증거·결과 기록, 미실행 통과 금지 |
범위: 메인 프레임, 데이터 파일 6, 영웅 6, 도감 12, 도구 4, 공통/MCP. 후속 대분류 제외. CL-A01\~07 보완 반영, CL-A08 문서 재검사 대상. 기존 Draft 문서의 전체 승인 및 모든 원문 ID별 AC 전수 매핑은 별도 확인 필요. Plan 준비 가능하나 Specify/Clarify 전체 종료 확정은 보류. 기술 검증/실제 게임/Windows/정량 성능/템플릿 미확정 유지.

## Requirement-to-existing-test candidate mapping (not new approved AC)
| Requirement | Existing test | Additional condition candidate |
|---|---|---|
| MCP-001 | T03/T08 | OFF denies calls, UI independent |
| MCP-002 | T01/T08 | negotiation failure and reconnect |
| MCP-003 | T01/T03 | expose only implemented permitted tools |
| MCP-004 | T02/T10 | pagination preserves Source and record identity |
| MCP-005 | T02 | localization fallback and missing evidence |
| MCP-006 | T09 | direct/derived evidence separate from proposals |
| MCP-007 | T09 | unsupported calculation never fabricated |
| MCP-008 | T05 | preview leaves persisted data unchanged |
| MCP-009 | T04/T05/T06 | explicit approval bound to scope/revision |
| MCP-010 | T07 | errors/warnings/unverified distinguished |
| MCP-011 | T07 | separate export approval and final validation |
| MCP-012 | T03/T04 | reject arbitrary path/shell/original writes |
| MCP-013 | T10 | audit without secrets or sensitive paths |
| MCP-014 | T06/T08 | duplicate/stale requests rejected; partial results |
| MCP-015 | T01/T09 | supported services only, v2 not required |
T identifiers above use MCP-T prefix. Cross-cutting AC-G01/14/15, COM-AC05/07/08, MB-AC10 apply. All tests unexecuted.
## Review candidates
- TR-53 transport/SDK/client compatibility: stdio candidate, remote HTTP not mandatory.
- TR-54 authentication/session and user-selected Source/Workspace scopes.
- TR-55 approval UI/channel, binding, expiry, replay and revocation.
- TR-56 path/Save/sensitive data filtering and audit redaction.
- TR-57 concurrency, cancellation, retry/idempotency and partial failure.
- TR-58 protocol negotiation, tool schema/error contract and paging limits.
- TR-59 lifecycle isolation, reconnect and UI independence.
- TR-60 implemented tool allowlist and actual DD1 evidence/calculation gates.
No new confirmed omission. No SDK/client/server tests or actual changes. No internal AI chat, unattended scheduling or v2 detail dependency. P0 safety conditional on MCP enablement, not earlier than DD1 core. Historical full semantic comparison and AC approval remain PLAN-01-08/09.
