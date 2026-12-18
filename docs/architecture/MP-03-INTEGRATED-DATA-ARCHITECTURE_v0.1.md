# MP-03 — V1~V6 데이터 아키텍처 통합 설계 v0.1
2026-12-07 KST | LOGICAL_DESIGN_REVIEW_COMPLETE / PHYSICAL_SCHEMA_AND_VERIFY_OPEN.
기존 V1 PLAN-03-01~10 사용자 승인 유지. 후속 논리 계약 배치이며 실제 스키마·새 DB·저장 엔진·기술 구현 승인 아님.

## 1. 권위 및 입력
- [MASTER-PLAN-001](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709), [MP-02](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/ade8e25dfc9a8e0a00fe1552f6ce7b6be95df24a/docs/architecture/MP-02-INTEGRATED-ARCHITECTURE_v0.1.md), [MP-03 기계 판독 계약 맵](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/aa76e9f2ca02767734d6a9fd62a76f09e46d79a2/docs/architecture/MP-03-DATA-CONTRACT-MAP_v0.1.json) — blob fa6f0db1b628c846a4bf8a4e48578f0207b21911.
- [PLAN-03](https://app.notion.com/p/42cc68f5db4c81bbbdfec29e96f46a4f), [03-10 승인](https://app.notion.com/p/42dc68f5db4c8194a23df9f88a08c729), [DATA-001](https://app.notion.com/p/418c68f5db4c8120805ec33a3a862dad), [DATA-002](https://app.notion.com/p/418c68f5db4c813d9fb7ddcec37d12e0). DATA-001/002 Draft 원자료이며 최신 승인 PLAN-03 및 overlay 우선.
- [03-01 Source](https://app.notion.com/p/42cc68f5db4c81368c6df927b04c2124), [03-02 Scanner](https://app.notion.com/p/42cc68f5db4c81628763c71a0d8daad9), [03-03 Parser](https://app.notion.com/p/42cc68f5db4c81afab56c889dbd8d88a), [03-04 Identity](https://app.notion.com/p/42cc68f5db4c81faa514d56974058420), [03-05 Index](https://app.notion.com/p/42cc68f5db4c81b7a65ec9a0fad8c6c8), [03-06 Localization](https://app.notion.com/p/42cc68f5db4c8124baa0ce4edddd0ab3), [03-08 Resource](https://app.notion.com/p/42cc68f5db4c814f95d5e09a49eb70e0), [06-02 Workspace](https://app.notion.com/p/42dc68f5db4c8197920dcfe5dfddaf4f). 03-07 Relation은 승인된 추적/경계 유지, MP-04 상세.
- [V2 DATA](https://app.notion.com/p/42cc68f5db4c814490f9c25abd960738), [V2 Report](https://app.notion.com/p/42dc68f5db4c81f3860cf3be4f00084f), [V3 Plan](https://app.notion.com/p/42ec68f5db4c815f98c8d7e0d23a7691). V3 COM/MA-DRE/BAA/PH source snapshots pinned commit 1f0268e46d361a8769b55b2e5389c4f92f132d78, definitions adopted via FIX-30 (historical recovery not claimed).
- V4/5/6 fixed baseline commits e30d3aa3274569713a2521044056cb7f5d86404f / a7f92fff58cab4aa1d06dd2661123f4dc49c6f9b / 8c9d96841c8d473ee3717d68a3e1c4d885fa2571; V2 MEDIA R002 de779878dedd3bc019d12a3db78829d468c4dafd, V4 THM/CM R002 5a0b2a7bd1738f742d06624e5b0e5aacbba83f0b / f552be02ec220241600b85695e4d52f125885fd3. MP-02 map inherits all pins. No full per-ID meaning re-audit.

## 2. 데이터 권위 및 저장 분리
| 영역 | 권위/보존 | 관리 |
| --- | --- | --- |
| 원본 4종 | 실제 파일, source identity/context | S01 RO. 탐색 순서와 실제 load order 분리 |
| Save | 사용자 보유 실제 Save | 별도 RO, 수동 읽기 승인 범위, 모드 Source 순위 제외 |
| 정규화/Index | 원본과 검증된 Workspace snapshot에서 생성한 파생값 | A04/I05 SQLite; 재생성 가능, 원본 대체 금지 |
| identity_map | 영속 RecordID 매핑/tombstone | I05 관리 및 독립 백업·복구 필요, disposable cache 아님 |
| 사용자 자료 | 승인된 설정/즐겨찾기/Build/등록 관계/번역자료/내부 모드 계획 | 기존 A11/I11 범위와 A10; 새 연구/창작 저장소는 미정 |
| Workspace | committed pointer + manifest + 파일 | A13/I08, recovery/staging 독립. A16 reads committed registry, 독립 등록 DB 금지 |
| 분석 | 고정 입력·조건·근거의 파생 결과; 사용자 연구 기록 별도 | V2/V3 논리 계약; 과거 결과 보존, 새 storage 배치 미정 |
| 창작 | 사용자 계획 및 후보/검수 | 실제 파일 변경은 A13 승인 계약; 별도 DB/다중 출력 미승인 |
| 출력 | 검증·승인된 입력과 생성 산출물/이력 | I09 Custom Mod, I10 Document 별도, 실제 적용과 독립 |
| V5/V6 | 승인된 격리 시험/모의 데이터·임시 세션 | 실제 영속성·런타임·전송/비용/보존·배포 미승인 |

원본/Save/기존 User Custom 수정 금지. 기존 acquisition 예외는 분리 새 User Custom 보관본 최초 생성 및 commit 이후 RO만. 프로젝트 루트/Workspace/Export는 원본과 실제 경로 중첩 금지, 사용자별 경로 설정·이식성 보완 유지. 승인된 W01 기본 경로와 사용자 홈 bootstrap 보고의 차이는 기존 후속 정합화 이슈; 임의 기본값 변경 금지.

## 3. 수집 및 처리 파이프라인
```
A01/I01 verified SourceRef → caller explicit RefreshSource → I12 fixed handler → A04
A04 → A02/I02 scan → delta / coverage / fingerprint
A04 → A03/I03 parse → raw reference / ordered nodes / typed candidates
A04 → I04 normalize → D01 identity / D02 evidence
A04 → I06 / I07 (separate localization and resource adapters)
A04 → I05 stage / publish derived SQLite index
A05 → A04 (actual search only); A06/A08/A07/A12 public read views
```
의미 흐름 표시이며 기존 97개 allowlist 이외 신규 호출 없음. A03→I06/I07 직접 호출 금지; A04 조율. Scanner DB 쓰기/파서 호출 금지. A01 등록 성공 이후 explicit handler, 실패 등록/취소 시 갱신 없음. UI 직접 SQL/파일 파싱 금지.

### Parser / Normalization
| 입력 | 보존 및 변환 | 미확인/제약 |
| --- | --- | --- |
| .darkest info/art/effect/기타 | 헤더, 필드 반복, 인용, 순서, 원시 토큰, typed candidate 및 span | last-wins/임의 default 금지; 실제 규칙 미검증 |
| JSON | 배열/객체/중복 키 원문, strict 우선 | dialect 별도 근거, 안전 한도 |
| XML/project.xml | 안전 파싱, 원문 위치, 정확 ID | DTD/external entity 거부 |
| LOC/LOC2/string_table | I06 전용, language/key/hash/occurrence/flags/순서 보존 | A04 기술 검증, hash/index 단독 매칭 금지 |
| PNG/Atlas/Skel/FX | I07 전용 메타/페이지·파일 참조, P03 재생 별도 | Spine 및 실제 재생 확인 전 지원 표시 금지 |
| Sound/Voice/Font/Cinematic | 기존 검증된 형식의 리소스 참조/후보, 권리·호환성/전역 영향 | CSET-012 R002, STY R002; 새 인코더/엔진/임의 바이너리 편집 금지 |
| Save/DSON | 일반 콘텐츠 Parser와 분리된 제한 읽기 논리 후보 | A06 기술 게이트, 자동 감시/쓰기 금지 |

원문 bytes/fingerprint 및 인코딩/버전 기록; 손실 치환을 정상 파싱으로 간주하지 않음. 미인식/반복/순서 보존, null/빈값/0/false/읽기 오류 분리, unknown을 임의 0/default로 채우지 않음. typed value와 raw token/단위/근거 연결; partial parse는 확인 노드만 조회. 직렬화/roundtrip은 승인된 Workspace I08 경로에서 별도 검증, 필수 실패는 SAVE_BLOCK/EXPORT_BLOCK 구분. SourceRef 및 파일 실제 identity 검증, 링크·junction·경로 이탈 등 기존 보호.

### Identity / 모델
RecordID 내부 영속 식별과 DataID 게임 정의값 분리. logical key 후보 source_id + type + 정확 DataID + 정의 위치/문맥; 동일 DataID/같은 파일 hash 다른 source·DLC·정의 위치는 별개. 파일명·경로·해시·게임 index 단독으로 동일성 단정 금지. 검증된 이동만 ID 유지, 복제 새 ID, 모호한 재정렬/이동은 unresolved, 삭제 tombstone. 클래스 정의 RecordRef와 Save 내 실제 영웅 개체는 다른 식별 공간. DataID 없는 raw 후보는 내부 식별/unknown 표시, 가짜 DataID 금지. 
Common DataRecord = record_ref + source/file context + raw reference + normalized typed payload + relation/localization/resource refs + metadata/evidence/status/revision. 기존 HeroData/HeroRecord 필드 무손실, 콘텐츠별 확장 projection, raw/parsed/user changes/virtual result 분리. 신규 필드명·DTO·실제 타입/enum 물리 확정은 MP-05 및 버전 Detail Plan. V3 Source/Record/Reference/Resource/Condition/State/Action/Result/Evidence/Revision 의미 유지.

## 4. SQLite 논리 테이블 후보
03-05의 15개 이름 보존, 아래 key 힌트는 논리 제안이고 DDL/PK/FK 확정 아님. identity_map은 동일 SQLite 내 또는 별도 영속 백업 정책의 배치 미정, 독립 DB 추가 승인 아님.
| 기존 후보 | key/조회 힌트 | 역할 |
| --- | --- | --- |
| sources | source_id | derived registration projection; authoritative app registration outside cache |
| source_scopes | source_id + scope key | context/exclusions |
| files | source_id + relative path comparison key | raw path, fingerprint, read state |
| scan_runs | scan_id | source_revision/generation, result |
| scan_coverage | scan_id + scope | complete/partial/unknown |
| identity_map | record_id; qualified logical key | durable mapping, backup, tombstone; not disposable |
| records | record_id + published revision context | DataID not globally unique |
| record_files | record_id + file key + role | definition/resource paths |
| evidence | evidence reference key candidate | file/span/fingerprint/version |
| localization_entries | qualified source/file/language/occurrence key | key/hash/index not globally unique |
| relations | qualified edge key | resolved evidence; reverse query same edge |
| relation_candidates | qualified candidate key | unresolved/multiple/unknown |
| resources | qualified set/ref key | metadata/compatibility |
| diagnostics | scope + diagnostic key candidate | error evidence, sensitive fields excluded |
| index_meta | published generation/revision/schema key | transaction publication / status |

FK/unique는 내부 정확 키, DataID 단독 unique 금지. 파라미터 바인딩; 관계 양방향/출처+유형+ID/LOC key+language 조회 후보. FTS5/한글 검색·WAL·busy/손상/디스크/성능은 실제 환경 검증 후. 미래 버전 테이블 일괄 선생성 금지. Index 재생성/마이그레이션은 영속 identity_map·사용자 자료·committed Workspace 유지. 원본 권위 및 Save 독립. 기존 V2 CL06 계승: 사용자 확인→백업→별도 복사 변환→검증→성공 활성화, 실패 이전 정상본 유지, 미해결 refs 보존, 신규 값만 default, 새 외부 권한 자동 승인 금지.

## 5. Snapshot 및 Revision
| 종류 | 권위/고정 정보 | 무효화/예외 |
| --- | --- | --- |
| IndexSnapshot | 게시 index_revision, source_revision vector, coverage, parser/classifier/schema version, generation | stale scope 표시, 이전 정상본 보존; reader cursor revision 불일치 재조회 |
| AnalysisSnapshot | 선택 범위/포함·제외·오류, exact RecordRef/revision, rule/algorithm version, 가상 조건/필요 난수, 비교 조건·단위 | 원본/규칙 변경→재검증 필요; 과거 결과 유지; 원문 미보존으로 재현 불가면 명시 |
| SaveSnapshot | 사용자가 선택한 기존 Save의 수동 읽기/fingerprint/프로필/시점/지원 범위 | 변경 중/손상/미확인 격리; 자동 복제나 주기 snapshot 생성 아님 |
| WorkspaceSnapshot | committed pointer/manifest/files, expected workspace revision, validation/approval fingerprint | draft/dirty/recovery는 별개; 변경된 입력/대상 승인 재확인, A16 registry는 commit만 |
| Runtime/External | 격리 시험 session/build/time/sequence/authority/identity 및 승인 범위 | 관측·추정·모의 분리, 종료/권한 철회 시 안전 중단, 자동 지속 저장·송신 미승인 |

source_revision(등록/범위), scan_id/generation(작업), index_revision(게시), record_revision(내용/근거), workspace_revision(명시 저장), schema/parser/classifier/rule version 및 분석/계획 자체 revision은 서로 다른 축. 원문 파일은 외부에서 바뀔 수 있으므로 snapshot에 raw pointer만 있다고 영구 재현 보장하지 않음. 필요 원문/권리/보존 범위가 검증되지 않으면 재현 불가 표시. 스냅샷 유지·lease·정리·보존 기간 물리 계약은 후속 승인.

갱신: scan coverage + delta → 변경 파싱 → normalize → 관계/번역/리소스 영향 재해석 → staging → expected source revision/generation 검사 → 단일 writer transaction → index revision 게시. 부분 실패는 확인 범위만, 실패 범위 stale; 완전 탐색 범위에서만 삭제 후보. 취소 전 미커밋 결과 폐기, 게시/commit 이후 성공/부분 성공 상태와 취소 요청 분리; rollback으로 오표기 금지. SQLite와 파일의 단일 원자 transaction 가정 금지, Workspace journal/복구는 MP-07. reader가 사용하는 snapshot을 훼손하지 않음.

## 6. 통합 논리 데이터 계약 22개
| 계열 | 도입 | 기존 책임/참조 | 객체 | 권위 및 경계 |
| --- | --- | --- | --- | --- |
| SOURCE | V1 | A01/I01; A11/I11 | SourceRef, source_scope, FileRef | registered source settings + observed files; RO except app registration; Save separate |
| SCAN | V1 | A02/I02 | ScanRequest, ScanResult, FileEntry | observed scan / derived inventory; partial coverage cannot imply removal |
| RAW | V1 | A03/I03 | ParseResult, RawRef, OrderedNode | original bytes / verified read ref; optional bounded cache; no replacement decode or last-wins |
| IDENTITY | V1 | D01; A04/I05 | RecordRef, IdentityMap | durable ID mapping / tombstone; not disposable cache; no hash-only identity |
| RECORD | V1 | I04; A04/I05; D01 | DataRecord, typed projection | normalized derived record, raw preserved; unknown fields and repeated fields preserved |
| EVIDENCE | V1/V3 | D02; A04/I05 | Evidence, verification context | observed or derived evidence; observed, inferred, user, AI, simulated distinguished |
| RELATION | V1 | A08/I05; D02 | RelationRef, relation_candidate | derived relation graph; MP-04 actual graph detail; no arbitrary winner |
| LOC | V1 | A07/I06; A04/I05 | LocalizationEntryRef, Entry, Lookup | raw string/derived mapping; fallback display not stored translation; UI language separate |
| RESOURCE | V1/V2 | A12/I07; P03; A04/I05 | ResourceSet, ResourceRef | raw files / metadata; preview not in-game support; rights and validated replacement |
| INDEX | V1 | A04/I05 | IndexSnapshot, query cursor | derived published query data; single writer; stale cursor requery |
| WORK | V1 | A13/I08; A14; A16 read | WorkspaceRef, Manifest, ChangePreview, RecoveryDraft, ValidationReport | committed pointer + manifest; separate draft; A13 sole game-data change; committed registry only |
| USER | V1 | A11/I11; A10 | app settings, favorites, builds, translation reference collections, mod order plans | approved user-owned data; not rebuildable; future storage not auto-assigned |
| OUTPUT | V1/V2 | A17/I09; A18/I10 | output request, manifest/history, document dataset | separate artifact and evidence; document != Custom Mod != install |
| EFFECTIVE | V2/V3 | A15; A04/A08 reference | LoadContext, EffectiveView candidate | conditional projection; unverified winner unknown, no destructive merge |
| SAVE | V2/V3 | logical Save responsibility candidate; S01 RO | SaveSnapshot, SaveProfile, EntityInstanceRef | manual read result; original Save authoritative; no automatic Save copy, monitoring, new fields |
| REPORT | V2 | logical Report responsibility candidate; A18 consumer | ReportDataset, document projection, challenge evaluation | derived dataset; report calculation separate rendering; no unsupported comparisons |
| ANALYSIS | V3 | MP-02 logical responsibility candidate | AnalysisSnapshot, ComparisonResult, VirtualContext | derived/virtual results; research history separately user-owned; no mutation; retain past records; storage candidate |
| RULE | V3/V4 | D03 reference; logical research candidate | Condition, State, Action, Result, Technique, rule revision | evidence-qualified model and user research notes; not new executable runtime or guaranteed formulas |
| BATCH | V3 | A13/A14/A16 references; logical workflow candidate | TargetSet, WorkflowDefinition, DryRun, ApprovalRef | versioned plan and preview; approved change only; A0~A5, no unattended apply |
| CREATIVE | V4 | A16/A13/A14 references; logical creation candidate | CreativePlan, MemberRef, Scene, StatePlan, ToolDefinition | user plan/definition; separate actual content; no independent DB/engine/multi-mod output approval |
| OBSERVE | V5 | isolated research; no new direct call | Observation, StateDefinition, StateInstance, SupportEvidence | approved isolated experiment / temporary state; Save RO, storage/runtime/long-term memory unapproved |
| EXTERNAL | V6 | isolated research; no new direct call | ExternalEvent, AuthorityMapping, ActionCandidate, AuditResult | mock or separately approved session; storage unapproved; min data, no auto-replay, cost/rights/retention independently approved |
세부 fields/source는 JSON map. 그룹 식별자는 관리용이며 신규 REQ/AC/TV/서비스 ID 아님.

## 7. 버전별 확장 및 데이터 소비
- V2: 공통 모델+콘텐츠 확장, 도감 RO/전문 정의 및 공용 편집 분리, ReportDataset과 document projection. Save는 수동 RO, 비교 불가 지표 차이 계산 금지; 챌린지 조건부, 실제 Save/가상/사용자 기록 분리. CSET-012 R002 및 CV-11 그룹 예외 유지.
- V3: MA base/mod·mod/mod 비교는 동일 비교 기준의 Added/Modified/Removed/Replaced/Referenced/Unchanged/Unknown; 미탐색/실패≠삭제, 실제 override 미검증. DRE/MTL/GSE 근거, CS/BA 가상 조건, BAA target set/preview/approval, AL 후보/검수, PH 수동 분석(PH-TV15 deferred), PERF 측정. 분석 수준 L1~L5와 실제 검증 상태 분리. Research history/preset은 사용자 데이터, cache 아님; 물리 저장 승인 필요.
- V4: CreativePlan/기법/MemberRef/Scene/StatePlan/ToolDefinition 후보; 기존 콘텐츠 vs 신규 후보 vs 기획상 상태 분리, 계획 revision 변경 시 승인 재검토, 기존 형식과 검증된 기법만. THM6/STY2 R002, 완료 media 참조. 별도 프로젝트 DB·엔진·SDK 미승인.
- V5: 상태 정의/개체 인스턴스 및 캠페인/파티/던전/전투 범위 분리. 격리 관측 경로/빌드/세션/시각·순서/식별 근거/누락·중복. 임시 상태 우선, 지속성 연구 별도; 실제 Save 필드/별도 저장 엔진/AI 장기 기억 미승인.
- V6: 이벤트 source/authority/direction/units/revision/time, 인증·중복·승인·결과 분리. 외부 입력≠실행, 외부 데이터가 게임 권위 대체 금지, 미확인 상태 자동 지급/재실행 금지. 비밀/PII 최소화, 승인 없는 보존/전송/비용 금지.

## 8. 구조 검사 및 후속 검증
JSON readback: 22 논리 계열, 15 기존 Index 후보명, MP-02 43개 그룹/507개 등록 ID 참조, 미등록 계열/누락 그룹/중복 그룹 0. V2 93개 등록만, 전체 V2 의미 검토 아님. 신규 schema/서비스/간선 0 승인. 다음 시험은 설계 시나리오이며 실행 결과가 아님:
| 검증 시나리오 | 기대 | 기존 계약 |
| --- | --- | --- |
| 동일 DataID 다른 Source·DLC 및 이동/복제 | 별개 RecordID, 모호성 표시/검증된 이동만 유지 | ID-AC01~03/COM-AC01 |
| 반복 필드·미지원 값·인코딩 손상 | raw/순서 보존, 오류/unknown, 임의 default 없음 | PAR-AC01~08 |
| 접근 실패/부분 scan/동일 mtime 변경 | UNKNOWN/stale, 삭제 오판 없음, VERIFY 검출 | SCAN-AC04~07, IDX-AC03 |
| 동시 갱신/오래된 cursor/실패 | 이전 정상 snapshot, stale 거부, 단일 writer | IDX-AC04~07 |
| 재생성/마이그레이션 | identity/user/Workspace 보존, 실패 이전 정상본 | IDX-AC07/09, CL06 |
| 동일 ID 복수 출처 및 미검증 load order | 후보와 실제 적용 분리, winner 미확인 | COM-AC01, RISK-LOADORDER |
| Save 조건 불일치/로그 누락 | 비교 불가, 누락≠0, 수동 RO | RPT-17, PH, RISK-SAVE |
| 분석 규칙/원문 변화 | 과거 결과 보존·재검증, 재현 불가 표시 | V3-COM-02/06/07/08/13 |
| 변경·출력 | expected revision + validation/approval, draft 미등록, 보호 불변 | PLAN02 D03/D06/D07, PLAN06 |
| V4~V6 후보/관측/외부 이벤트 | 기획/가상/실제 구분, 미승인 실행·송신/저장 차단 | COM/SYS/BRG/EVT/OPS 보호 계약 |

기존 PLAN03 후보 AC66 NOT_RUN, TV-D01~10 PARTIAL9/NOT_RUN1은 기존 기록이며 이번에 기술 시험하지 않음. V2 G13~15, BL-R04/05, IA-15, PH-TV15, V5 G14/V6 D06·D18 및 7 위험+RIGHTS OPEN 유지. TASKS-001 최신 조회: T05-01 부분 구현·PR29 CI 진행 기록, PR28 CI 266 pass는 기존 기록이며 직접 CI 재검증 아님. 실제 schema/API/DB migration/성능/원본 파서/Save/Windows 시험 및 code/import 검증은 별도. MP-04 관계 아키텍처(정/역/교차 source·evidence·resolution·dependency/impact graph) 인계, MP-05 서비스·DTO, MP-07 Workspace, MP-08 migration, MP-09 검증. 기존 V1 개발 계속; baseline/code/main/자동화 변경 없음.
