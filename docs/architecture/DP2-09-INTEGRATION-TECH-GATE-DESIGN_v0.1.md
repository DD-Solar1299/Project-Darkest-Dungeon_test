# DP2-09 — 서비스 통합 및 기술 검증 계약 v0.1
2026-12-08 KST | INTEGRATION_CONTRACT_DRAFT_COMPLETE / PHYSICAL_BLOCKERS_OPEN / REVIEW

[상세 계약 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/32ce165a1438c42fa0ed381bbe6ae873f8c9feec/docs/architecture/DP2-09-INTEGRATION-TECH-GATE-CONTRACT_v0.1.json) · [기술 검증 기존 기록](https://app.notion.com/p/42dc68f5db4c81e4b008f6ab8e5740d7) · [API-COM](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def) · [Master](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709). MP02/03/05/07/12 및 DP2-02~08 원본 JSON pin 재조회. 기존 40 모듈/97 최대 허용 간선, DAG 40 방문/순환0, 20 기존 서비스, 22 데이터군, 15 공통 DTO, 12 권한 정책군 보존. 16 대표 흐름/57 고유 호출쌍, 미등록0. 실제 AST/DI/dispatch 아님. A05→A07 최대 허용표만, 실제 A04-only. 8개 확장 DTO 후보, 물리 스키마/서비스/간선 신규 확정0.

## 1. DP2-08 잔여 검증
Linux Python 3.13.5 임시 격리 synthetic probe 17/17 PASS. 처음 결과 출력에 artifact_tool 배포 메타데이터 없음 오류, 동일 kernel 결과 재조회 성공; 라이브러리 버전 확정 없음. 실제 제품 AC/TV0, 원본 게임/Save 읽기·쓰기0, 임시 fixture 삭제.
| 시험 | 결과 |
|---|---|
| verified 12/20 | PASS (합성) |
| zero denominator | PASS (합성) |
| unknown denominator | PASS (합성) |
| impossible count | PASS (합성) |
| known zero | PASS (합성) |
| compatible comparison | PASS (합성) |
| incompatible denominator | PASS (합성) |
| missing history | PASS (합성) |
| challenge incomplete history | PASS (합성) |
| violation despite incomplete history | PASS (합성) |
| complete evidence | PASS (합성) |
| not applicable | PASS (합성) |
| PPTX 5 cards 3 slides structural reopen Korean | PASS (합성) |
| DOCX Korean text structural reopen | PASS (합성) |
| XLSX numeric zero and Korean structural reopen | PASS (합성) |
| TXT UTF8 readback | PASS (합성) |
| failed staged output preserves old result | PASS (합성) |
방법: Fraction 기반 확인된 분모·범위 검사; 지표/단위/분모/규칙/범위/기록 조건 일치 시에만 차이; 증거 부족/위반/해당없음 구분. PPTX 5개 가상 카드 3슬라이드, PPTX/DOCX 텍스트·XLSX 숫자0 및 한글·TXT UTF8 재열기. 실패 staging에서 기존 파일 hash 보존. 실제 제품 renderer/Office 시각/한글 글리프/긴 카드/Windows 원자성 미검증.
골동품 공략(2).pptx Library 검색 확인, raw-byte materialization 권한 경로 부재로 정밀 개체 검사 불가. 승인된 실제 활성 Save set 미확보; DSON decode/게임 비교/실제 분모 미실행. 기존 A06 합성 및 Windows 증거 독립 기록 유지, 이번 실제 신규 시험으로 승격 금지.
### 챌린지 출처 후보
- [community guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3462224572): Torchless Bloodmoon all-boss/all-DLC combined variant; not official default
- [community mod description](https://steamcommunity.com/workshop/filedetails/?id=3440606712&l=french): regions with fixed high light require separate mod in described variant
- [community discussion](https://steamcommunity.com/app/262060/discussions/0/3819654644921975059/): one hero per class in roster as one variant
- [community discussion](https://www.reddit.com/r/darkestdungeon/comments/1cu3jko/favourite_selfimposed_challenge_run_dd_1/): replacement after death allowed in one variant
- [community discussion](https://www.reddit.com/r/darkestdungeon/comments/1g7tvlt): no replacement after death in another variant
공식 규칙으로 채택하지 않음. 다크런 light 범위/지역 예외, 하이랜더 동시 roster 제한/회차 전체 제한/사망 후 교체 여부를 별도 옵션으로 제안. 실제 Save 증거·규칙 버전·사용자 승인 필요, 기록 부족 전체 기간 PASS 금지.

## 2. 서비스 호출 계약
| 흐름 | 허용 호출쌍 (별도 호출 포함) | 계약 및 차단 |
|---|---|---|
| 출처/검색/새로고침 | P01→A01, A01→I01, A01→A11, P01→A02, A04→A02, A04→A03, A04→I05, P01→A05, A05→A04 | 등록/explicit refresh handler(D02/I12 기존 예외)→Index snapshot→검색; A05→A07 max allowlist only; source identity/index stale; no direct A01→A04 |
| 전문 Viewer·도감 | P02→A06, A06→A04, A06→A07, A06→A08, A06→A12, A06→D03 | RecordRef/Evidence/RevisionContext; supported raw/derived; A07 read protocol; 실제 parser/조건/weight/AI 검증 전 추정 금지 |
| 관계 및 바로가기 | P02→A08, A08→I05, P02→A09 | exact target and NavigationContext, resolver route or unsupported; Back independent UI calls; 19 approved directions; actual route IDs unverified |
| 자원 미리보기 | P02→P03, P03→A12, A12→I07, A12→D03 | resource set, format/capability and playback lifecycle; preview not game load; runtime/rights; no P03 direct write |
| 번역 편집 | P02→A07, A07→I06, A07→A13, A13→I08, A13→A14 | LOC exact occurrence, protected tokens, explicit approved changes; LOC2/rights/write; no hidden writes |
| 앱 사용자 자료 | P02→A11, A11→I11, P02→A07, P02→A15 | independent calls; app TM/reference/internal plan not Workspace registry; no A07/A15→A11 edge, no I13 app collection |
| 공용/전문 편집·Batch | P02→A13, A13→I08, A13→A14, A14→D03, A14→I05, A14→I08, A13→A04 | preview hash + revision + approval, immutable snapshot/journal/pointer; same owner, staging and revalidate; WRITE/IDENTITY/required unknown; SAVE_BLOCK/EXPORT_BLOCK separate |
| 모드 비교 및 내부 계획 | P02→A15, A15→A04, A15→A08, P02→A11 | pinned inputs, internal order via app data, not actual order; official manager physical apply boundary not implemented; no A15→I11 |
| 모드 생성/Scene | P02→A16, A16→A13, A16→A14, A16→A08, P02→P03, P03→A12 | committed registry read, approval/staging; scene UI only with existing projections; no A13→A16, actual scene/runtime and package gate |
| 게임 모드 출력 | P02→A17, A17→A14, A17→I08, A17→I09 | final independent destination approval and fingerprint; no auto activation; PACKAGE/WRITE/RIGHTS; no A17→A13 |
| Viewer 직접 문서 출력 | P02→A18, A18→A06, A18→I10 | existing preview/export signatures; same dataset/format, safe output; renderer/rights and actual schema |
| 도구 결과→Report→문서 | P02→A15, P02→A16, P02→A07, P02→A14, P02→A18, A18→I10 | P02 orchestration independently obtains trusted result references; proposed ReportDataset contract, validate provenance not UI self declaration; A18 only consumes validated projection; trusted snapshot transport/authority and Report owner unresolved; no A18→A15/A16/A07 or new ReportService |
| Save→Report | P02→A06, A06→A04, P02→A18 | existing read projection consumers only; DSON reader/physical intake path authority not established; no actual reader wiring asserted; SAVE gate and missing permitted ingestion path; stop rather than adding A06→S01/I03 or new service |
| 오류/진단 | P01→A19, A19→I12 | same Home/status projection with cause/target/verification, typed task events not reverse call; 8 ERR types, UI integration NOT_RUN |
| MCP 제한 소비 | I13→A06, I13→A07, I13→A13, I13→A14, I13→A18 | OFF default, implemented+authorized+enabled; local explicit approval cannot be granted by caller; Save/absolute paths/secrets default excluded, no self-approval |
| 버전 마이그레이션 | P01→A11, A11→I11, P02→A13, A13→I08, A13→A14 | app and Workspace owners separated; backup/copy/validate/activate only explicit; derived cache rebuild; V2→V1 auto downgrade forbidden; actual alias/schema and Windows recovery open |
P02는 독립 Application 공개 계약을 조율, P03 재생/해제, A09 route resolve, A19/I12 공통 진단. UI가 SQL/파일 직접 접근/쓰기 권위가 되지 않음. A13 단일 Workspace 쓰기, A14 검증, A16→A13 committed registry, A17→A14/I08/I09 최종 출력; A18→A06/I10 문서 독립. A11/I11 앱 사용자 자료/프로필 계획/TM 별도. D02 typed refresh와 I12 fixed handler 예외 유지. SAVE/REPORT 물리 소유·DSON intake·trusted ToolResultRef 전달 방식 미확정; 기존 허용표만으로 실행 가능하다고 간주하지 않음. 새 A06→S01/I03, A18→A15/A16/A07 등 금지. 필요하면 정식 아키텍처 변경 승인 별도. 공식 매니저 실제 외부 적용 역시 물리 adapter/권한 확인 전 차단.

## 3. DTO/권한
| 후보 | 데이터군 | 논리 필드 | 경계 |
|---|---|---|---|
| ReportDataset/ExportDataset | REPORT/OUTPUT | trusted result reference, exact scope, source/index/record/workspace revisions, ruleset/metric unit/denom/coverage, value kind/status, evidence, analysis time, template revision | Report logical owner and transport TBD; A18 consumer, no new authority |
| SaveSnapshot/EntityInstanceRef | SAVE | profile/campaign verified identity, file set fingerprint, observed time/coverage, GUID/class separate, read status and evidence | physical intake path/decoder TBD; S01 RO only |
| MetricValue/ComparisonResult | REPORT/ANALYSIS | value/state/unit/denom/definition/scope/ruleset/evidence; per-metric comparability and reason | candidate, no fake 0 or arithmetic on incompatible values |
| ChallengeRule/Evaluation | REPORT/RULE | version/source/variant/applicability/scope, current/whole period, evidence, result and independent goal status | declarative only, unsupported rule UNKNOWN; no default adopted |
| DomainLayout/ResourceSet | RESOURCE/CREATIVE | exact resource/owner, observed unit/frame/order/slot, view transform separate, supported preview/rights | P03 preview separate, no engine claim |
| ToolResultRef | REPORT/OUTPUT | producer result ID/revision/fingerprint/scope/evidence/verification, trusted adapter provenance; no mutable UI payload trust | physical provenance mechanism TBD, no new edge |
| DocumentRequest/TemplateRef | OUTPUT | dataset ref/hash, format/language/selection/fields/template version, destination/overwrite approval, rights and mandatory evidence | I10 staging and reopen; actual physical schema TBD |
| SupportDecision | EVIDENCE/RULE | operation, exact target/version, support vs execution/verification, reason, required evidence, gate | capability denial before change; logical not new enum |
기존 RecordRef/SourceRef/FileRef/Evidence/Query/Page/Result/RevisionContext/ChangePreview/NavigationContext/TaskRef/RequestContext/TaskEvent/ErrorInfo/ApprovalRef 15 계약 유지. 모든 결과 상태와 verification 독립. RequestContext trusted adapter/bootstrap, caller 자기 선언 권한 금지. scope/revision/fingerprint/plan hash/destination/operation 바인딩, stale/replay 거부, 사용자 명시 승인 별도. MCP OFF, enabled/implemented/authorized 교집합, Save/민감 경로/비밀 기본 제외. 12 기존 정책군은 새 enum 아님.

## 4. 기술 게이트
| 영역 | 책임 후보 | 시험/입력 | 종료 증거 | 기존 위험 |
|---|---|---|---|---|
| IDENTITY | A04/D01/I05 | same ID across source, exact identity, stale/revision, rename/clone, missing target | actual scan/index/UI+source hash; no guessed merge | RISK-IDENTITY |
| WRITE | A13/I08/A14 | Windows paths/ACL/junction/lock, interruption at journal/pointer/index, retry/restart | immutable old revision protected, committed registry consistent, actual Windows fixture | RISK-WRITE |
| RUNTIME | P03/A12 | Spine 2.1.25/27, Atlas/mesh/FX, Qt lifetime, resource budgets | actual controlled runtime/render visual and cleanup, rights | RISK-RUNTIME |
| SAVE | logical SAVE owner TBD | approved isolated active save set, DSON decode, profile/GUID/event identity, roster/status and game UI compare, concurrent read | hash pre/post, matched fields, actual source coverage; no new Save writes | RISK-SAVE |
| LOC2 | A07/I06 | matched XML/LOC2 same build, occurrence/hash/flags/group/order, Korean roundtrip and game display | actual matched samples/compiler rights and approval, no fake keys | RISK-LOC2 |
| LOADORDER | A15 | base/local/workshop/custom package controlled load, actual winner, external manager backup/apply/reread/restore | actual game observations, no auto apply; verified permitted configuration | RISK-LOADORDER |
| PACKAGE | A17/I09 | manifest/required output unit, staging, game install/recognition, rollback | real supported output, dependencies/rights, separate approval | RISK-PACKAGE |
| RIGHTS | release decision | exact versions, direct/transitive dependency licenses, assets/fonts/Spine/FMOD, SBOM and distribution obligations | evidence and user approval, no direct external code copy | RIGHTS |
| DOMAIN_PARSERS | A03/A04/A06/D03 | MON/CUR/DUN/HAM/Codex actual files and rules, skill targets, AI, weight/probability, layout/loot/references | golden actual fixtures, unknown fields preserved, ownership and actual game observation | IDENTITY/WRITE/PACKAGE |
| MEDIA_LAYOUT | A12/P03/A13 | image/atlas/Bank/Event/font glyph, scene/inventory geometry vs logical slots | supported sample and game registration, compare/roundtrip/rights | RUNTIME/RIGHTS/WRITE |
| REPORT_DOCUMENT | A18/I10 | 4-format actual template/render/reopen, Korean glyph, long split, exact evidence, output path/cancel/replace | 17 isolated probes only; visual/actual product/Windows pending; COM-AC11 candidate | WRITE/RIGHTS |
| REPORT_SAVE_CHALLENGE | logical REPORT/SAVE owners TBD | actual metric denominators, comparable 2+ snapshots, community source/version/applicability and log coverage | 12 synthetic predicate assertions only; actual game evidence and approval | SAVE |
| NAV_ERR_MIGRATION | P01/P02/A09/A19/A11/A13 | 19 routes, 8 issue types, dirty/back/stale, source alias and migration backup/rollback | actual route IDs and persisted schema, UI and Windows tests | IDENTITY/WRITE |
| SECURITY_MCP | I13 / existing services | OFF, capability intersection, stale/replay/caller trust, sensitive paths, no self approval | permission denial and no side effects; existing approved scope | WRITE/RIGHTS |
14 묶음은 실행 시험 개수나 신규 정식 TV 아님. 실제 PC/게임/표본/권리 필요, 해당 소비 기능만 차단. 7위험 및 RIGHTS OPEN(조회된 기준). A01 DEFERRED, A02~06 기존 독립 검증 작업/판정 변경하지 않음. DP2-08 17 합성은 부분 근거만. 신규 제품 시험0.

## 5. 인계
DP2-10 정식 추적/검수: DP2-02 93 등록 범위와 E04·역사 예외, IA15, G13 physical, 19 NAV/8 ERR, 정확 source/AC/TV 및 사용자 승인. DP2-03~09 상세 설계 제안의 사용자 검토, SAVE/REPORT 소유/신뢰 전송 및 공식 매니저 adapter 물리 계약, 실제 schema/route/AST/DI, 기술/권리 gate 별도. 전체 상세 Plan 완료/실제 Tasks 착수 승인/제품 UAT/Release 구분. V1/main/코드/자동화/기존 ID/라이선스 불변.
