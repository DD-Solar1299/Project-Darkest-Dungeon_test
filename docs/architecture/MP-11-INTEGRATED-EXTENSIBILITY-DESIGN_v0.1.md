# MP-11 — V1~V6 확장성 통합 설계 v0.1
2026-12-07 KST | MASTER_LOGICAL_EXTENSION_DESIGN_COMPLETE / PHYSICAL_CONTRACT_VERIFY_OPEN
[Structured contract map](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0043328eff9dd436a68dd513be3932436cc78881/docs/architecture/MP-11-EXTENSION-BOUNDARY-CONTRACT-MAP_v0.1.json) blob a1a0deaeddea2f3a1465e04a3470fc75fff5cabe. Based on Master Plan, MP10, existing V3 EXT R001/R002, API-COM, DEP, MP05/07/08, V5/V6 confirmed baselines, RESEARCH-G14-D06-001 and DEC-DIST-001. No actual Plan start, feature addition, official IDs, module/edge changes, framework choice, code/Tasks/main/Figma/LICENSE changes or execution authorization.

## MP-11-01 — capability classification and version boundaries
Reuse existing V5-COM-001/V6-COM-001 classification. Split mixed proposals by actual capability, not product or package name.
| class | owner | boundary |
|---|---|---|
| 기존 형식 지원 | V1/V2/V4 | 승인 기존 데이터 규격과 소유 기능 재사용, A13/A14/별도 Export; 실제 지원 미확인 필수 규칙은 차단 |
| 기법·조합 미검증 | V3 연구→V4 검증된 제작 | 정적/가상 근거/실제 게임 결과 분리; 기존 방식 실패만으로 엔진 필요 단정 금지 |
| 엔진 의존 | V5 | G14 권리·빌드·관측→별도 실행 승인; DLL/SDK/ABI 채택·설치·실행 없음 |
| 외부 런타임 I/O | V6 | D06/D18, 실제 필요한 V5 관측 또는 수동 Save/허가 API; 실제 연결·송신·게임 동작·기기·비용 독립 승인 |
| 불명 | V3 또는 해당 연구 단계 | 불충분 근거·한계·다음 검증 기록; 지원/구현 승인 표시 금지 |
V1 frozen: supported original functions and MCP only; V2 Resource Manager, Scene Composer, creator guide and validated existing formats; V3 analysis/research and approved extension management; V4 verified technique combinations and AI precreation; V5 engine research and limited runtime AI dialogue; V6 general external I/O. No future version preimplementation. App addon ≠ game mod ≠ engine module ≠ external I/O. External tool metadata cannot imply verified compatibility or capability.

## MP-11-02 — extension registry and external tools
[SDD-V3-NAV-001](https://app.notion.com/p/42ec68f5db4c8129ae7bdd2addd4d5ce) R002 V3-NAV-017–022 / AC27–32 / TV11–15 exact original preserved. Settings owns register/edit/delete/classify/order/individual hide/enable; Home projection only for enabled and valid registered data and not individually hidden. Optional hidden section consumes no space. Existing EL and CG/creator guide maintained, 10/55; V1/V2 unchanged.
| type | initial | actual approved scope | constraints |
|---|---|---|---|
| 외부 링크 | ON | HTTP/HTTPS 유효 URL, 명시 클릭 | 자동 접속·임의 URL 금지 |
| 외부 애드온 | OFF | 별도 실행 도구 등록, 경로 확인 및 사용자 명시 실행 | 실행/권한/권리/격리 불명 시 차단; 실행 결과와 게임 지원 별개 |
| 내부 애드온 | OFF | 프로그램 확장 모듈 등록, 호환성/권한 검사 | 등록과 활성화와 실행 분리; 미확인 패키지 로딩 금지 |
| 사용자 가이드 | OFF | 유효 웹/로컬 문서 등록 및 조회 | 기본 도움말/제작자 가이드 독립, 문서의 코드/명령 자동 실행 금지 |
Registry logical metadata candidates: 등록 identity/type; 대상 reference; 표시 설정; provenance; compatibility; permissions; diagnostics. A11/I11 existing app settings responsibility; preserve existing values and new-only defaults, independent identity, no deletion on OFF. Remove registration ≠ delete executable or document. Actual registry schema, permission persistence and owner of effectful launch remain open.
External executable flow candidate: select registered target → inspect identity/path/changed file and intended operation → supported rights/permissions/protection assessment → explicit user invocation → recheck → authorized launch with controlled input → truthful result/status. No auto launch on startup, register, Home display, enable, restart or dependency discovery; no arbitrary shell or implicit argument expansion/credential forwarding. Executable is external to host; host cannot promise original/Save protection for arbitrary external process. Actual containment/protection and executable identity must be established before enabling launch; unknown/failed check blocks affected operation. Process policy, args/cwd, filesystem/network permissions, timeout/termination, OS sandbox and launcher owner are V3 Detail Plan decisions, not approved design selections. Launch acceptance ≠ process completion ≠ actual game support. User guide links/documents untrusted data, no automatic script/command execution. V2 R005 guide remains built-in independent of optional guide toggle.

## MP-11-03 — internal addon architecture
A candidate metadata manifest, not chosen format or package standard:
- module identity: stable ID, publisher/origin, version, exact package fingerprint
- compatibility: host/API contract range, OS/arch, required capability; unknown combination fails closed
- entry and contribution: declared entry intent and permitted contribution type only; no automatic route/menu or service injection
- dependency and provenance: exact direct/transitive deps, version, license, evidence; no auto install/download
- capability requests: read/preview/effect scope, target and data minimization; no broad fs/network/shell grants
- lifecycle: activation/deactivation, timeout/cancel/dispose and failure containment candidates
- state/migration: module-owned settings and schema/revision, backup/restore; no access to host registry/DB
- integrity and rights: hash/change, origin and approved use/distribution; signature/trust mechanism OPEN
Lifecycle proposal (independent states): register metadata without loading → compatibility/rights checks → requested vs granted capability and explicit activation → valid visible projection → authorized invocation through public contract → result/cancel/failure → disable/revoke and safe disposal. No auto execution at enable/restart; enabled does not grant new capability. On package/host/API/dependency change, invalidate support evidence and affected grants until rechecked, keep prior known-good settings. Upgrade and uninstall must preserve unrelated host/user data, no auto-install dependencies, downgrade not auto-convert new data, separate backup/rollback proposal. 
Recommend out-of-process isolation for untrusted modules as a research candidate, not selection or proof; in-process arbitrary native/Python imports are not a security boundary. Only approved bounded contract and evidence-based containment permit running code. Compare declarative contribution, trusted packaged extension and separate process designs in V3 Detail Plan; avoid loading untrusted package even for metadata inspection. Limit capability, time/resources, scoped files/IPC, network and credentials by verified enforced controls, not just a manifest. Reject unknown/invalid/cyclic or incompatible dependencies, unauthorized effects; cancellation and late results do not imply rollback. Failure must not invalidate normal UI or committed data. Actual process/IPC/package/signature/trust/SDK/framework, version compatibility ranges, registry schema, migration/cleanup, quotas and isolation enforcement all open. No new menu/route/service injection or module edge inferred.

## MP-11-04 — public API / Adapter boundary
Reuse existing RequestContext, Result, Evidence, SourceRef/RecordRef/FileRef, revision, TaskRef, ChangePreview, ApprovalRef and validation snapshots. Request data is not authority: validate caller, capability, exact target/revision, permission and current support each time. Do not expose raw service instances, direct DB/parser/filesystem or secrets. No arbitrary command, dynamic service locator or business callback cycle. A09 pure metadata, P02 actual navigation. A19/I12 single diagnostic projection via P01; P02 uses public frontend projection. Bootstrap only composes authorized implementations. Existing I13 MCP max allowlist is not an addon API; actual enabled subset only, MCP OFF and enabled default read, no I13→A11/A09. Local stdio only existing candidate, remote transport not selected. 
- R1 settings registration: P01→A11, P02→A11, A11→I11.
- R2 existing UI read and relation: P02→A05, A05→A04, P02→A06, A06→A04, A06→A08, A08→I05.
- R3 existing UI route: P02→A09, P01→A09.
- R4 existing UI guarded workspace: P02→A13, A13→I08, A13→A14, A14→I08, A13→A04.
- R5 existing export: P02→A17, A17→A14, A17→I08, A17→I09, P02→A18, A18→A06, A18→I10.
- R6 existing MCP capability candidates: I13→A05, I13→A06, I13→A08, I13→A13, I13→A14, I13→A17.
- R7 existing diagnostics: P01→A19, A19→I12.
These 7 flow groups refer solely to existing host edges. They do not wire an addon broker or authorize third-party invocation. Physical host extension gateway/adapter owner and actual dependencies must be reviewed in V3 Detail Plan before any new edge or code. Reuse A13 sole game-data Workspace write with A14 staging validation and approval, A17 separate package export, A18 document export distinct. A11/I11 app settings separate; no direct write to shared registry. No plugin-specific alternate save/export or error store.
 
## MP-11-05 — permission, failure isolation and rights
- 등록/설정: A11/I11 app-owned; 사용자 명시 관리; OFF 등록 데이터 보존; no direct addon I11 write.
- 조회: 공개 승인 서비스의 최소 범위; 정확 Ref/revision, 권리·권한, redaction; no direct DB/Parser/S01.
- 미리보기/검증: A13 preview/A14 validate or existing analysis; 지원된 변경 제안만, 효과 없음; not write authorization.
- Workspace 적용: A13 sole authority; 대상/plan/revision/generation/권한 확인, 명시 승인 및 실제 staging 검증; no addon direct commit, original/Save RO.
- Export: A17 / A18 distinct; 별도 승인된 목적·대상·권리, 검증된 committed snapshot for package; no auto install, no old output overwrite.
- 외부 도구 실행: V3 EXT execution boundary candidate; valid target, identity/hash/rights/permission, explicit invocation; no arbitrary shell or auto launch; external process protection not assumed.
- MCP: I13 existing approved capability subset; default OFF, enabled read default, writes independent approval, no settings/navigation exposure; not generic addon framework.
- V5 runtime observation/effect: G14 isolated authorized research; read/display/action/persistence separate support and approval; no original/Save tool write.
- V6 external effects: D06/D18 separate; connect/read/send/game action/device/cost/retention/distribution distinct approval; no unattended execute/replay/compensation.
Permission scope candidate binds caller/module identity+version/fingerprint, session, capability, source/record/workspace, revision, destination, purpose, expiry and exact approval; check again immediately before effect. Deny by default, no privilege expansion from inherited approval, revoke/disable prevents new effects, reconcile in-flight operation explicitly; unknown outcome never automatic retry. Results distinguish registration validity, support/verification, enabled/hidden, connection/launch/operation state, failure/partial/cancel/unknown and unresolved diagnostic; one cause+exact target, no separate store or resolution by log deletion. Audit redacted fields only; raw tokens/paths/Save not exposed by default, external data and AI input rights distinct. Exact permission identifiers, token/secret storage, retention, fault recovery and enforcement mechanism are detailed candidates, no new formal capability.
[DEC-DIST-001](https://app.notion.com/p/42ec68f5db4c81e5be4dfdae46b8289f): all program features free, free open source and mandatory build/install materials, optional independent development/educational ZIP and voluntary donation. No payment-based gating, sale of mods, account/payment server, DRM or developer ownership claim on user mods. External dependency exact version, direct/transitive SBOM, license/provenance, combination/redistribution/source obligations and game/asset rights review. MIT/BSD/Apache/MPL/LGPL/GPL/AGPL may be evaluated only after actual compatibility audit; existing Unlicense observation not final license. Spine/FMOD separate rights; DDTools/SkinPacker structure reference only, no direct copying. No third-party SDK/tool or game asset rights approved, no LICENSE/publication change. Release separate audit (corresponding source, notices, build reproducibility, permitted data). This is internal policy reference, not legal verification of a particular license or mod.
 
## MP-11-06 — V5 engine and V6 external runtime I/O
[RESEARCH-G14-D06-001](https://app.notion.com/p/42ec68f5db4c81698f0fd34c6f8700aa), [V5 baseline](https://app.notion.com/p/42ec68f5db4c810987cee2117dcdb27b), [V6 baseline](https://app.notion.com/p/42ec68f5db4c818f8b91c0aefd37b154). V5 35 REQ/35 AC/17 TV and V6 24/24/14 preserved. R00 documented prior public evidence; R01 rights/build/sample (DLL/BM01–12 sample blocked), R02 static review, R03 mock Bridge no external effect, R04 isolated observation with separate execution approval, R05 approved observation to Bridge separate connection/send approval, R06 independent real effects, R07 evidence/decision. Existing BM01 static/BM02 input blocked and issue #47 lexical scope distinct. No fresh external research or actual probe in MP11.
V5: prefer existing format/authorized interface, verify build/platform/rights and exact capability separately: read observation/display/action/persistence. DLL presence not proven API/ABI; do not install/load/patch or access live game; actual Save RO. AI dialogue only approved bounded runtime research (manual first/default OFF, independent data/connection/cost/execution approval, late response/scene mismatch rejected, original flow preserved). GFX G11 single value and narrower scoped rule precedence; ambiguous cross-scope conflict or validated default/block; no additive stacking or logical state modification. G13 approved scope, independent CM/new media engine/slot capacity held. G14 OPEN.
V6: manual authorized Save read and separately authorized session observation; direct/derived/inferred/mock/unknown separate. No continuous collection/Save monitor/resident service. Receive candidate → authenticity/form/schema/rights/replay checks → mapping/condition → preview → separate explicit approval and recheck → only verified bounded action → result/reconcile; incoming payload not command. Separate connect/read/send/game action/device output/cost/retention/distribution. No automatic retry/compensation on unknown effect, no automated unattended execution. Shared state authority/direction/identity/units/revision/conflict explicit; game-to-game virtual economy only, no real-currency exchange, no automatic overwrite. Device research only safe light/sound/vibration with verified limits and stop, no harmful devices. Default OFF; no actual send/cost/device output. D06/D18 OPEN; G14 and rights/evidence independent. Reuse existing UI/setting/preview/audit entry points, V4–6 actual menus open. No V5/V6 detailed error policy finalized.

## MP-11-07 — integrated review
- EX01 초기 ON/OFF·빈/무효·숨김·기존 Home: V3-NAV-TV11, V3-NAV-TV15; 외부 링크만 기본 ON, 선택 섹션 유효+활성만, 공간 미점유, 기본 가이드 유지; NOT_RUN.
- EX02 설정 CRUD/분류/순서·OFF/restart: V3-NAV-TV11, V3-NAV-TV14; 등록값/숨김/순서 복원, 실행되지 않음; NOT_RUN.
- EX03 URL/문서 변경·경로 소실·부적합 URI: V3-NAV-TV11, V3-NAV-TV15; 유효 대상만, 명시 조회, 스크립트/자동 접속 없음; NOT_RUN.
- EX04 외부 실행 명시/취소·파일 변경·경로 실패: V3-NAV-TV12; 승인 대상 재확인, 실행 전 실패/취소 구분, 자동 실행 없음; NOT_RUN.
- EX05 내부 모듈 host/API/build 불일치·의존 불명: V3-NAV-TV13; 호환/권리 불명 차단, host 계속 작동; NOT_RUN.
- EX06 권한 초과·철회·stale/replay: V3-NAV-TV13; 범위 밖 접근/재실행 차단, 승인 재사용 금지; NOT_RUN.
- EX07 원본/Save/공용 DB 직접 접근 및 path escape: V3-NAV-TV13; 기존 보호와 해시 유지, 직접 쓰기/우회 금지; NOT_RUN.
- EX08 timeout/crash/late result/resource abuse: V3-NAV-TV13; 안전 중단/격리, 결과 불명 구분, host 보호; 강제 격리 실증 필요; NOT_RUN.
- EX09 module update/rollback/permission change: V3-NAV-TV13, V3-NAV-TV14; 재검증 전 실행 차단, 기존 정상 설정·모듈 상태 보호; NOT_RUN.
- EX10 MCP OFF·tool listing·UI independence: COM-AC09, COM-AC10; 미지원/권한 없는 도구 미노출, UI 독립; NOT_RUN.
- EX11 Workspace approval/validation/export bypass: COM-AC05, COM-AC07, COM-AC08; A13/A14 및 별도 Export만, 기존 원본/출력 보존; NOT_RUN.
- EX12 V5 형식/조합/엔진/불명·권리/빌드: V5-TV-01, V5-TV-02, V5-TV-04, V5-TV-06; 분류와 실제 지원 구분, 미승인 DLL 실행 없음; NOT_RUN.
- EX13 V5 격리 관측·표시/상태·복구: V5-TV-03, V5-TV-05, V5-TV-07, V5-TV-14; 실제 독립 증거, 대사/표시 및 상태 복원, 승인 별도; NOT_RUN.
- EX14 V6 mock 수신/인증/위조·중복·역순: V6-TV-02, V6-TV-03, V6-TV-06, V6-TV-07, V6-TV-08; 모의 효과0, 입력 후보와 실행 승인 분리; NOT_RUN.
- EX15 V6 송신/실행/기기/비용·결과 불명: V6-TV-02, V6-TV-03, V6-TV-13, V6-TV-14; 독립 승인·한도/중단, 자동 재실행/보상 없음; NOT_RUN.
- EX16 권리·배포·비밀/개인정보: V3-NAV-TV13, V5-TV-02, V6-TV-02, V6-TV-14; 증거 및 권리 독립 확인, 배포 차단, 안전한 감사 정보; NOT_RUN.
Structural checks: 6/6/5 existing EXT IDs and 6 REQ–AC, 9 AC–TV associations; V5 35/17, V6 24/14 preserved; 7 host flows, 31 unique existing edges in approved 97, invalid0; ten forbidden pairs absent; 16 candidate fixture rows, unknown ref0. These local EX labels are not formal AC/TV, role additions or unique product test count. No new module, service, formal ID, dependency or test execution. Existing 40/97, menu 9/51,9/49,10/55, V4–6 counts open.
Master logical extension design complete; MP11 has no approved implementation framework or effect authorization. V3 Detail Plan must choose compatible manifest/host contracts, actual launcher/broker ownership, permission/IPC/trust/containment and test fixtures; V5 G14/V6 D06/D18 and R01–07 separately; all prior 7 technical risks/RIGHTS/A01–06/MP09 trace held. MP12 integrated audit next (formal trace, original protection, error/permission/rights regression, actual evidence kept separate). Master 11/12 only after sync. 
