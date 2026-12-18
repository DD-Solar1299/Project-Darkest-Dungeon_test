# PLAN-02 — Final review (design COMPLETE; execution NOT_RUN)

## 2026-12-05 KST — 최종 설계 종료 판정 (현행)

**PLAN-02 COMPLETE (DESIGN), PLAN-02-01~10 설계 완료.** 사용자 명시적 종료 지시 적용. 아래 이전 BLOCKED/PARTIAL 기록은 당시 이력이며 현행 상태를 의미하지 않는다. 실제 구현/기능 시험/전체 코드 AST 및 동적 작업 경로 실증은 NOT_RUN. 7개 기술 위험 OPEN, 외부 코드 권리 게이트 OPEN. 병합 승인 아님.

| 항목 | 설계 단계 판정 | 근거 및 후속 게이트 |
|---|---|---|
| 02-01 | COMPLETE | Library에서 32행 원본 조사 복구, 0/7/18/4/3 확인. 외부 복사 금지/권리 게이트 |
| 02-02 | COMPLETE | 승인 5개 계층 유지 |
| 02-03 | COMPLETE | 기존 40개 모듈 및 소유권, HERO-010 승인 반영 |
| 02-04 | COMPLETE | 97개 직접 허용 간선, 순환 0; 조회/편집 및 명시 공통 작업 흐름 D01/D02/D04. 실제 import/dispatch 검증 후속 |
| 02-05 | COMPLETE | 이관 계획 확정, path_resolver REPLACE; 실제 이관/권리 검사 후속 |
| 02-06 | COMPLETE | Result/오류·복구·취소 의미 D07 확정; DTO/시험 후속 |
| 02-07 | COMPLETE | thread/queue/lock/snapshot/취소 D02/D07 확정, 실제 동시성 시험 후속 |
| 02-08 | COMPLETE | RO, 승인 쓰기 경계, 내부 RO/reveal, fail-closed 보호·journal D05~07; 실증 전 쓰기 기능 미승인 |
| 02-09 | COMPLETE | 808 ID = 805 연결 완료 + 제외 2 + 공백 1; AC/TV 805개, 참조 33/55/503 및 26개 하위. 상세 수락조건/시험 담당 PLAN |
| 02-10 | COMPLETE | 현행 설계 결정 D01~08, P02-R01~20 전수 처분, PLAN03 영향/검증 인계 |

근거: [최종 설계 결정/이슈 처분](PLAN-02-10-FINAL-DESIGN-DECISIONS.md), [복구된 원본 조사](PLAN-02-01-REFERENCE-SOURCE-AUDIT.md), [요구사항 연결](PLAN-02-REQUIREMENT-TRACEABILITY.md), [AC/TV](PLAN-02-09-AC-TV-REVIEW.md), [추가 참조](PLAN-02-09-SUPPLEMENTAL-TRACEABILITY.md). 재조회 기준 5ac2c2def905b0c085e03a7454a07ab04ceed46f: 808 고유, 805 COMPLETE, AC/TV 805 NOT_RUN, owner/phase/gate 불일치 0, 추가·역사 참조 누락 0. 23개 검색 실행 경로 A05→A04-only 정합화. 기존 40/97 직접 업무 간선 유지, 공통 작업 경로는 별도 실증.

설계 단계의 미해결 결정은 D01~08로 처분하되, 실제 기술 위험과 라이선스의 해소를 주장하지 않는다. 이미 승인된 PLAN03-01~08의 상세 본문/상태는 유지, PLAN03-09/10 및 이후 담당 단계에서 필요한 실증/상세 계약 반영. 조건별 수락 기준 상세 검수 및 실제 게임·파일·환경 검증은 해당 단계의 gate. 기존 기능 승인, V1 범위, 원본/Save 보호, Workspace/Export 분리, main/merge 금지 유지. 독립 의미 검증의 완전성이나 새로운 기술 결과를 보증하지 않음.

## 이전 검수 및 종료 보류 이력 (당시 기록)

## 2026-12-05 — PLAN-02-09 R3~R7 (현행 진행 판정)

- R3~R6: 805/805 활성 요구사항의 주책임/협력/직접 호출/후속 PLAN 검토 후보를 기록. 총 278개 주책임 정정(126/193/216/270개 영역별 검토, 각각 23/83/41/131개 변경). [매트릭스](PLAN-02-REQUIREMENT-TRACEABILITY.md) R6 commit `28d7bdde63833c247c03d0f9c2f763347e774cc0`. 808 고유 ID, 2 제외, 1 GAP 유지. 40 모듈/97 허용 간선, 행 내 금지 간선 및 미등록 주책임 0. 기존 승인 구조 수정 없음.
- R7: AC 근거 위치 805/805 재조회, 11개 소스 파일 모두 조회 성공, 끊어진 위치/불일치 직접 링크 0, 3개 그룹 링크 해석 필요. TV 원본 ID 존재 확인; L-25/L-26 쓰기 게이트 추가. 이는 위치/식별자 검사이며 전체 개별 AC 충족성·TV 의미 판정 아님.
- [추가 추적표](PLAN-02-09-SUPPLEMENTAL-TRACEABILITY.md) commit `b704a8ee235ae1f90ab49ca3dc5460d42215a045`: 기존 Viewer 33 및 추가 55개 참조 주책임 후보, 역사 503행 분류/직접 대응 ID 인벤토리(230 직접 참조 후보, 56 NON_REQUIREMENT, 217 간접/미해결). 503 조건별 의미 검수 및 보조 호출/AC/TV 최종 판정은 남음. 신규 기능 승인 아님.
- HERO-010 사용자 판단: 가상 구성/조회 A06, 앱 사용자 역할군/태그 A11/I11 별도 저장 후보, 실제 게임 태그 수정 A13 Workspace 전용. 사용자 승인 전 확정 금지. HB-U01/U02 및 SM-001~012 현행 연결 유지. 나머지 R04/05/06/07/08/09/10 등 기존 설계/기술 게이트 보존.
- **PLAN-02-09 PARTIAL, PLAN-02 전체 BLOCKED 유지.** 행 책임 후보 검토 완료와 종료 승인 구분. 개별 AC/TV 적용성, 역사 보존 의미/확장 참조 및 위 미확정 정책을 완료 후 재판정. 구현/시험 NOT_RUN; PR #2 draft 유지, main 변경/merge 없음. 아래 R1/R2 및 초기 기록은 당시 상태의 이력.

## 2026-12-05 — PLAN-02-09 보완 R1/R2 (최신 진행 기록)

- [추적성 매트릭스](PLAN-02-REQUIREMENT-TRACEABILITY.md) R1 `20c45d72543b43cf723693cc94f7952feca7e7fc`, R2 `936738f454cd4a23eed3ff2d6019683243bbc630` 반영 후 재조회: 808행, 고유 ID 808개, 활성 805개, 범위 처분 3개. 주담당 미확정 0개, 행 수준 BLOCKED 0개, PARTIAL 805개. 기존 116개 미확정 책임 및 54개 AC 근거 위치 공란 해소. 개별 AC 후보 38, 그룹 8, 개별 번호 없는 파티 조건 1, 공동 AC 7. IMP-001~005는 기존 공동 AC-GROUP-IMP-FLOW로 연결; 번호별 기능 추정 금지. 기존 108개 명시 AC 번호 미기재 행의 의미 적합성 검토는 남음.
- P02-R02의 주담당 미확정 문제는 후보 연결 기준으로 해결. P02-R03은 AC 위치 보강 완료/개별 수락 적합성 PARTIAL. P02-R01은 기존 689개 자동 후보의 개별 의미 및 협력/AC/TV 검증 미완료로 OPEN. R1의 116개 연결도 최종 사용자 확인 및 잔여 계약 조건이 남음. 아래 최초 검수 수치는 과거 기록으로 보존.
- 모듈 연결과 검증 근거 보완만 수행. 40개 논리 모듈 및 97개 직접 호출 허용표 변경 없음; 신규 의존성/기능/코드/시험 없음. PLAN-03 승인 설계 변경 없음. PLAN-02 전체 종료 판정은 BLOCKED 유지. 미실행 시험 PASS 처리 금지.

2026-12-05 KST. Review ID P02-REVIEW-20261205. Notion authoritative. Existing draft PR #2 retained. Review is by ChatGPT, not an independent approval or a Codex/Windows runtime run.

## 1. Source baseline and coverage
- PR #2 original head 5706adae069fa99941f8c4724b41493b7cab91a0, base main f690cfc6a140fcba535ce1736ae03bd869b7f49b. AGENTS.md and ENV-06/07 read. No main push/merge/source code or dependency changes.
- Notion: [PLAN-02](https://app.notion.com/p/42cc68f5db4c81a09e92e89e1ba9928e), its 02-01–09 pages read (02-10 had no child at time of review); [PLAN-01 closure](https://app.notion.com/p/42cc68f5db4c81398c71e1a73bd57bf6), [reverse index](https://app.notion.com/p/42cc68f5db4c817c93a5d059298e752d); [SDD-CORE](https://app.notion.com/p/41cc68f5db4c811dbe02f4052abffb36), [SDD-BASELINE](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68), [API-COM](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def), [DATA-001](https://app.notion.com/p/418c68f5db4c8120805ec33a3a862dad), [DATA-002](https://app.notion.com/p/418c68f5db4c813d9fb7ddcec37d12e0); [PLAN-03](https://app.notion.com/p/42cc68f5db4c81bbbdfec29e96f46a4f) 03-01–08 read, approved states preserved. API and baseline contain old historical sections: latest explicit approval/scope overrides old drafts.
- PLAN-01 branch docs/plan-01-traceability head 44e3f9b6d13cea41f638f9c4bda24783c26ecb86: docs/architecture/PLAN-01-CLOSURE-RECORD-2026-12-04.md, GOAL-REQUIREMENT-INDEX, 808-AC-TV-RECONCILIATION, NONSKIN-TV-SEMANTIC-REVIEW, SKIN-TV-SEMANTIC-REVIEW, integrated inventory, historical 503 and Viewer 33 references and AC documents. See traceability artifact for exact blob hashes.
- [ENV-06-DD1-TECHNICAL-VERIFICATION](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/fce9e16abfbedffd69f2821b60b2f91dfae4899a/docs/audit/ENV-06-DD1-TECHNICAL-VERIFICATION.md): located on chore/env-04-codex-review, not PR #2. Read historical evidence: real build 27064903, 18,604 game files, 26,562 Workshop files, 92/93 XML, manifest 15,869 size matches/61 mismatches/5 missing, WAL probe only. No fresh local game test.
- PLAN-02-01-REFERENCE-SOURCE-AUDIT.md referenced by Notion but not present in PR head/main tree or checked branches (chore/env-04-audit, chore/env-04-codex-review, chore/sdd-v1-environment, docs/plan-01-traceability, feature/backend-scaffold). Original 32-row table not located; prior counts 0/7/18/4/3 not independently verified. Do not infer missing rows.
- Uploaded DDTools_Source_0.2.0.zip and SkinPacker-main.zip directly read, no extraction or execution of app. Hero Viewer interface Draft/Backend response and two analysis summaries read as historical evidence, not current contract.
- Notion versus GitHub snapshot: parent and child status consistent on 02-01–04 complete, 05–08 confirmation deferred, 09 partial, 10 pending; Notion parent additionally has Codex handoff. Design DEP-02 graph identical in both. Full semantic diff of all Notion sources vs GitHub not complete. No Notion design changes.
- No access to actual local Windows installation or runtime fixtures from repository checkout; no new runtime/fixture/game-engine tests. Source ZIP syntax inspection only. Full AST scan of repository not completed; bulk retrieval exceeded tool call limit.

## 2. Review by PLAN
| ID | Design review | Finding/remaining |
|---|---|---|
| 02-01 | PARTIAL | Prior audit evidence located; 32-row source audit unavailable. Legacy code and ZIP sampled. |
| 02-02 | PASS (document only) | Five logical layers; modular monolith in-process appropriate, source external not import layer. Shared/Bootstrap crosscutting, no requirement to instantiate 40 classes. Actual package migration pending. |
| 02-03 | PARTIAL | 40 logical modules, 20 contract responsibilities A01–19+I13 accounted for, ModBuilder alias A16 consistent. Capability, lifecycle and state ownership clarifications below. |
| 02-04 | PARTIAL | Direct graph count and DAG pass; missing registration/notification choreography and capability paths; full code AST/hidden dependency checks not run. |
| 02-05 | PARTIAL | Most migration choices sound; legacy path resolver omitted from explicit matrix; license and source audit gate. |
| 02-06 | PARTIAL | Result/error families sensible; enum/cancel and item-level semantics need contract decision. |
| 02-07 | PARTIAL | GUI/worker, serial writer, generation, cancellation sound; cross-process locks and snapshot lifetime need contract. |
| 02-08 | PARTIAL | RO/staging/journal/approval principles preserved; safe filesystem execution and external editor boundary need clarification; no writes tested. |
| 02-09 | PARTIAL | 808 IDs joined, 689 active heuristic primary candidates, 116 unresolved; 805 semantic decisions not complete. |
| 02-10 | PARTIAL | Final review performed within access/time bounds; closure gate failed; unresolved BLOCKER/HIGH. |

## 3. Architecture / dependency evidence
Independent calculation of DEP-02 table: 40 nodes, 97 directed edges, DFS back-edge count 0, Notion graph equals snapshot. This is document-level PASS only. Explicit graph excludes shared contracts, composition/DI, event/callback, dynamic imports; not a proof of runtime DAG or permissions. X01 is a combined logical unit; split shared/bootstrap for code analysis. P03 UI runtime / I07 metadata / A12 contract coherent. A13 Workspace owner and A16 ModCreation planning / A17 Export coordination / I08,I09 adapters distinct. Shared pure models and Domain rules must not acquire Qt/SQLite/IO. I13 is MCP adapter not business implementation. API-COM logical services count matches 19 A modules + I13, but API method-level ownership incomplete. Application can depend on pure domain and injected shared Protocols; adapter never imports UI/application implementation. Python/PySide6/SQLite feasible in principle; Windows target version evidence historical, not fresh execution. No new dependency recommended without approval.

Observed paths on original PR head (textual static inspection, not AST):
- backend/discovery/path_resolver.py:16–32 all 3 methods stub; source_discovery.py:32–38 only exists/resolve/append, discover/find_game_root stubs 40–61.
- backend/models/data_record.py:31 UUID factory uuid4, not persistent ID; file_ref.py:26 model; relation.py:32–36 confidence/evidence-type only (empty details not checked by that validator); hero.py:42 projection; spine.py:11 metadata.
- backend/parser/loader.py:9–18 missing path returns None, errors="replace"; darkest_parser.py:31–42 three stubs; spine_meta.py:25–33 stub with old "port from DDTools" comment; independent implementation supersedes comment.
- backend/processing/normalizer.py:15–30 stub; 32–44 provisional _A/_B/_C/_D fallback vs current approved workspace→explicit default→sorted first rule.
- backend/index/store.py:16–32 stub; hero_service.py:17–58 ten stub methods; workspace_service.py:25–31 stub.
- src/dd_viewer/bootstrap.py:2–17 Qt smoke only, not DI service composition; __main__.py delegates bootstrap. Target shared/frontend/backend packages not yet created. Existing legacy imports backend.* visible; planned migration exception, not target DEP-AC08 pass.
- tests/test_models.py five model tests; tests/test_phase1_not_implemented.py four characterization tests expecting unimplemented behavior. Historical 9/9 not acceptance. No frontend implementation, SQLite store, MCP adapter or Workspace protection to verify. No executed runtime call/hidden dependency audit.

### Design-specific findings
- A05→A07→A13→I08 and A06→A07→A13→I08 are reachable in explicit graph. This is a potential capability exposure, not proof of write bypass. Separate read-only localization resolve Protocol from edit workflow; DI restrict injected interfaces, ensure MCP capabilities and final effect gates.
- A01 register/apply→rescan: PLAN-03-01/02 require A04 orchestration, but A01 only I01/A11; A04→A02→I02 exists. Define caller-side orchestrator or approved explicit edge after graph check; no implicit callback.
- MB-01: API-COM save successful registration event → ModCreation list upsert; A16→A13 allowed, reverse A13→A16 absent and would cycle. Use explicit committed-event projection/consumer or query committed Workspace registry (candidate); idempotent event/outbox, distinguish auto-save recovery. Decide ownership before implementation.
- PLAN-03-05 A05 only A04 contract vs PLAN-02-04 A05→A07 permitted. Allowed vs required distinguish. A04 index aggregation vs A07 localization resolve must have consistent read path/snapshot. A03 delegation wording 03-03 should mean A04 orchestration of I06/I07 rather than A03/ I03 reverse calls.
- API-COM historical Mod Builder paragraph routes Effect/Buff edit to standalone codex settings, superseded by latest explicit V1 baseline excluding standalone codex. Do not reintroduce v2; mark old statement superseded rather than deleting history. API-COM Result candidate ok/partial/error vs TASK cancellation/ERR status; PLAN04 define canonical enum and commit cancellation semantics.
- P03 not required to be standalone class; 40 roles are logical boundaries, not folder proliferation. I12 worker/logging and I11 settings/favorites may be separate internal components. I05 identity map persistence must survive index recreation (03-05 explicitly notes).
- Original related-file opening must not launch unrestricted editor on RO game files. Historical Hero Backend response suggests OS explorer via Frontend; DDTools file opener starts external editor. Provide internal read-only view or OS directory reveal only, edit via Workspace. No promise OS shell protects originals outside app.

## 4. External reference source audit (sampled; 32-row reclassification pending)
| Source path | Observation | Proposed disposition under existing policy |
|---|---|---|
| DD_Skin_Tester/installation.py and DD_효과검색기/installation.py | duplicate path/config functions; os.replace settings | ADAPT behavior only, shared discovery, license gate |
| DD_Skin_Tester/spine21.py:40–41 | allows 2.1.25/2.1.27 | REFERENCE; independent runtime/metadata implementation |
| DD_Skin_Tester/assets.py, web/renderer.js, web/app.js | reference file resolution/replay; old analysis confirms browser runtime | REFERENCE, no code copy; target compatibility unverified |
| DD_Skin_Tester/save_reader.py | historical DSON decode | HOLD until Save sample and license |
| DD_효과검색기/indexer.py | parsing/search behavior | ADAPT behavior candidate; preserve raw fields, no unapproved copy |
| DD_효과검색기/file_opener.py:24–32 | subprocess.Popen shell=False, editor invocation | REPLACE direct original editing with safe navigation |
| skinpacker/core/slots.py:10 | E–Z allocation constant | REFERENCE, not engine slot bound |
| skinpacker/core/scanner.py:82–100,195 | modfiles allowlist, error handling | REFERENCE; compare manifest separately, no winner inference |
| skinpacker/core/builder.py:96,170,280,1119–1132 | output game/mods, manifest write | REPLACE output boundary; no installation path write |
| skinpacker/core/safety.py:11,25,34 | linklike/within/relative helpers | REFERENCE; hardlinks and TOCTOU still require own design/fixtures |
| skinpacker/gui/workers.py | source file exists, Qt worker design candidate | REFERENCE; no integration test |
License: DDTools includes Python/Tcl-Tk/PyInstaller notices under both licenses directories. SkinPacker includes THIRD_PARTY_NOTICES.md and GPL/LGPL/Python/PyInstaller texts; not sufficient proof of app code reuse authorization. No source copied or dependencies added. Original 32-row disposition 0 REUSE/7 ADAPT/18 REFERENCE/4 REPLACE/3 HOLD retained as prior record only. Local ZIP AST parse: DDTools 16/16 .py; SkinPacker project 27 .py excluding bundled .venv/build/dist/.git (all passed within initial 477/477 archive .py parse); syntax only, not imports/test/license. Do not count bundled dependencies as project source. Previous ENV tests are not rerun. Translation tool source unavailable.

## 5. Issue register (proposed identifiers; not GitHub issue creation)
Issue ID / Severity / Document / code path / requirement / finding / evidence / proposed action / target / status. “Confirmed” indicates documentary/code observation; suggested remediation requires user approval for substantive design change. No reported actual bypass or runtime failure.
| ID | Severity | Document/code | Requirement | Finding and evidence | Proposed correction | Target PLAN | Status |
|---|---|---|---|---|---|---|---|
| P02-R01 | BLOCKER | 02-09 / traceability | all 805 active | confirmed: full semantic validation not done; 689 candidates, 116 blocked | review each approved clause against primary/support, dependency, AC/TV, stage; sign off | 02-09/10 | OPEN |
| P02-R02 | HIGH | 02-09 / traceability | 116 rows with BLOCKED | no heuristic primary within candidate flow; not evidence of 116 design flaws | inspect each clause, update candidate/flow only if justified | 02-09 | OPEN |
| P02-R03 | HIGH | PLAN-01 AC rows / traceability | 805 active | 751 linked line IDs match, 643 explicit AC/candidate references; 54 no direct line, 108 matched without explicit AC identifier | resolve group links and exact AC conditions, check TV and scope; no invented IDs | 02-09 | OPEN |
| P02-R04 | HIGH | 02-03/04; 03-06; API-COM | COM-AC05/07/09/10, MCP, LOC | potential read→write authority via A05/A06→A07→A13; no implemented bypass | separate read/edit Protocol and authorization at effect boundary; test permission path | 02-04/04/06/09; 03-06 | OPEN approval |
| P02-R05 | HIGH | 02-04/07; 03-01/02 | SRC-001–004, P-01–32 | confirmed graph A01 no A04/A02; 03-02 expressly flags direct call | define explicit orchestration, generation/revision, cancellation; rerun graph | 02-04/03/04 | OPEN approval |
| P02-R06 | HIGH | API-COM / 02-04/07 | MB-01, CSET-016/020 historical refs | save→registration contract but A13→A16 forbidden; adding reverse produces cycle | committed registry query/event projection, idempotence and recovery; keep v1 scope | 02-04/06/08 | OPEN approval |
| P02-R07 | MEDIUM | 02-04; 03-03/05/06 | COM-AC01/03/12 | A05→A07 allowed but 03-05 only A04; A03 delegation ambiguity | distinguish allowed vs required calls, define snapshot-bound read paths and orchestration | 03/04 | OPEN |
| P02-R08 | HIGH | 02-08; API-COM; legacy Hero response; DDTools file_opener.py:24–32 | COM-AC05/06; REQ-HERO-001 | external editor on original bypasses app write intent; old design not current approval | read-only internal view / reveal folder, edit copy only, no unrestricted write API | 04/05/06 | OPEN approval |
| P02-R09 | HIGH | 02-08; 03-01; I08/I09 | SAFE-AC02/03/04/05/09, COM-AC05/07/08 | safety design requires operational handle-based or equivalent verified strategy; path prefix/recheck alone insufficient against link/rename race | define root identity, reparse/hardlink rejection, safe creation and same-volume staging, revalidate handles and deny if cannot prove safe; fixture test Windows only | 06/09; 03-01 | OPEN gate |
| P02-R10 | HIGH | 02-07/08; 03-05 | TASK-AC04/05, SAFE-AC04–07 | in-process locks alone not enough across two instances; SQLite/files not one atomic unit | single app or cross-process locks, durable immutable snapshot pointer, idempotent journal and recovery, approval bind dependency fingerprint/target state; fail closed | 06/09 | OPEN gate |
| P02-R11 | MEDIUM | 02-06/07; API-COM | ERR-AC01–08, TASK-AC03/07 | candidate statuses differ ok/partial/error vs CANCELLED; item partial/cancel after commit ambiguous | canonical result enum plus operation status, missing/empty/unsupported separate, safe errors and bounded retries | 04 | OPEN |
| P02-R12 | MEDIUM | 02-05 / backend/discovery/path_resolver.py | SRC-001–004; resource | path_resolver.py absent from explicit matrix though ENV-06 includes backend/discovery/*.py | add explicit REPLACE/ADAPT decision, consolidate into discovery/resource; all 3 methods stub | 02-05/03 | OPEN approval |
| P02-R13 | HIGH | 02-01/05 | external 32 rows; P1-TV-RIGHTS | 32-row source audit unavailable, external code license unresolved | obtain exact original report, version/path/license/review classification; keep hold on copy | 02-01/05 | OPEN |
| P02-R14 | MEDIUM | API-COM old Mod Builder paragraph; SDD-BASELINE | ADV-004, CSET, V1 scope | old codex routing conflicts latest explicit baseline; superseded not scope change | add historical supersession marker if user approves; no standalone codex v1 | 02/04/08 | OPEN |
| P02-R15 | MEDIUM | 02-04/05; legacy backend/* | DEP-AC01/02/03/08 | code target not migrated; complete AST/hidden import audit not done | Codex checkout pinned head; AST incl relative/type-checking, import graph SCC, dynamic/event review and package tests | 03/04/05 | OPEN |
| P02-R16 | MEDIUM | 02-01/03/05; legacy models, loader, normalizer | COM-AC01/12, HV-RANGE-001–003 | UUID factory, replace decoding, weak evidence validator, A-D fallback and stubs; current 03 policies correct direction | implement under approved PLAN03, regression fixture; no direct raw-value guess | 03/04/07 | OPEN |
| P02-R17 | MEDIUM | 02-08/03-01 | path protection / SRC | approved 03-01 allows explicit read-only Base/mods nesting; 02-08 protects write areas, clarify nesting vs all RO roots | preserve RO structural nesting only with ownership/exclusion; reject write overlap; no arbitrary nested roots | 03/06 | OPEN clarification |
| P02-R18 | LOW | 02-02/03/05; ENV-06 | architecture | I12 Worker/Logging and X01 shared/bootstrap combined logical IDs may confuse physical placement | retain IDs; map package/contract and explicit owner, do not create unnecessary classes | 04/05 | OPEN |
| P02-R19 | MEDIUM | 02-09 / historic 33,503,55 | historical clauses | reference links preserved, individual semantic reverse mapping not verified | verify changes, exclusions, approval and historical aliases | 02-09 | OPEN |
| P02-R20 | LOW | traceability | all rows | large generated MD, some source excerpts shortened; not authoritative requirements | use full original link and stable commit/blob anchors in semantic review, split into reviewed groups if needed | 02-09 | OPEN |

## 6. AC and verification results
Status vocabulary PASS/FAIL/PARTIAL/NOT_RUN/BLOCKED. Document calculation is separate from execution. No existing AC marked as passed.
| ID/range | Document review | Actual test |
|---|---|---|
| DEP-AC01 | PARTIAL legacy text imports | NOT_RUN AST |
| DEP-AC02 | PASS explicit logical graph only; implementation unverified | NOT_RUN code graph |
| DEP-AC03 | PARTIAL target separation; no target shared/domain yet | NOT_RUN |
| DEP-AC04 | PARTIAL bootstrap smoke present, DI absent | NOT_RUN |
| DEP-AC05 | PARTIAL potential A07 authority path | NOT_RUN |
| DEP-AC06 | PARTIAL design, no safety fixture | NOT_RUN |
| DEP-AC07 | PARTIAL event gaps; dynamic analysis incomplete | NOT_RUN |
| DEP-AC08 | PARTIAL legacy migration pending | NOT_RUN |
| ERR-AC01–08 | PARTIAL policy and Result candidate | NOT_RUN all |
| TASK-AC01–08 | PARTIAL policy, prior WAL limited probe | NOT_RUN all |
| SAFE-AC01–10 | PARTIAL policy, prior single-file hash/WAL not full test | NOT_RUN all |
| COM-AC01–12 | PARTIAL 20 responsibility coverage, contracts not implemented | NOT_RUN all |
| 02-09 semantic closure | BLOCKED 805 not reviewed/approved individually | NOT_RUN |
| ZIP Python syntax | PASS limited AST syntax for 16 DDTools + 27 SkinPacker project files | Not runtime |
| Fixture/actual implementation/game engine | no new execution | NOT_RUN |

## 7. PLAN-03 impact (approved documents not edited)
| PLAN | Impact / action candidate | Priority |
|---|---|---|
| 03-01 Source/Discovery | A01→A04 registration orchestration; RO nested ownership and safe identity handles; DS-AC03/04/05 | HIGH |
| 03-02 Scanner | explicit refresh orchestration, expected source revision/generation; avoid callbacks to service; SCAN-AC07 | HIGH |
| 03-03 Parser | A04 orchestrates dedicated LOC/resource adapter; strict raw/encoding already approved, no redesign; PAR-AC03/07 | MEDIUM |
| 03-04 Normalization/Identity | persistent source/record IDs and Evidence already addressed, protect identity map lifecycle; ID-AC01/05/06 | MEDIUM |
| 03-05 Index | A05 A04-only vs A07 read protocol, immutable snapshot/cursor, WAL/cross-process ownership, identity backup; IDX-AC04–07/09 | HIGH |
| 03-06 Localization | separate read-only resolve from edit capability; preserve fallback and LOC2/roundtrip gate; LDB-AC02/06 | HIGH |
| 03-07 Relation | no new conflict; use consistent snapshot; REL-AC03/05/06 | MEDIUM |
| 03-08 Resource | no new conflict; keep independent runtime, exact source/handle and resource fingerprint; RES-AC02/03/06/08 | MEDIUM |
03-09 fixture plan and 03-10 integration inherit these items. Do not revoke approved 03-01–08. PLAN03 read-only work can continue where unaffected; do not implement changed edge/capability contract until approved.

## 8. Seven risks (all OPEN)
| Risk | Existing evidence | Release/closure gate | Owner |
|---|---|---|---|
| RISK-IDENTITY | UUID factory legacy; 03-04/05 candidate | persisted IDs on restart/rescan, duplicate context, move/reorder and evidence fixtures | 03/04 |
| RISK-RUNTIME | Spine headers, reference supports 2.1.25/27; actual replay not verified | sample resource/FX/texture, supported runtime/release/Windows packaging; independent implementation | 03/07 |
| RISK-LOC2 | XML and byte observations only | real versioned LOC2/hash/collision/multi-dialogue/token roundtrip | 03/08 |
| RISK-WRITE | historical WAL probe + one source hash, no Workspace engine | Windows isolated path/reparse/hardlink/rename/race, failure injection, journal/revision/recovery, no originals touched | 06 |
| RISK-PACKAGE | manifest/XML examples; mismatch observed | supported package metadata and manifest, failure recovery, isolated game recognition before accepted export | 08/09 |
| RISK-LOADORDER | multiple sources, no winner proof | game/profiles controlled override test; no automatic winner until validated | 03/08 |
| RISK-SAVE | file names only; reference decoder | copied Save sample parse, entity/class/missing fields and original invariance | 03/07 |
OPEN risks alone do not prevent architecture closure if gated. Current blockers are semantic coverage, unresolved design boundaries and evidence limitations, not mere risk count.

## 9. Conclusion
BLOCKED, not READY_TO_CLOSE. Explicit user handover authorizes closure only if gates met. Preserve existing Notion approvals, PR draft and all risks. No code changes, game writes, merge, approval or new dependency. Required next action: review 805 rows (first 116 unresolved and AC groups), approve or reject proposed design corrections, retrieve external audit, complete actual static evidence at pinned head and repeat final review; downstream runtime gates remain separate. Rollback doc commits via normal revert PR if merged; no direct main change.


## R8–R12 최신 잔여 검수 (2026-12-05 KST)
- HERO-010 A06/A11/I11/A13 분리안 사용자 승인 및 Notion 원문 반영 완료. 이전 승인 대기 표현은 당시 이력이다.
- 활성 805/805 ID의 담당·후속 PLAN·AC/TV 근거 행 연결 및 구조 재검사. R8에서 41행 TV 식별자 보강(기술 시험 계획), R12에서 29행 기존 조건 보강. COM-X02 A03, COM-X03 A04 책임 정정. 제외 ADV-004/LOC-014, 번호 공백 FAV-004 유지.
- 스킨 270행 AC/TV 원문 조건 대조, 77 승인 AC 참조 및 개별 정의 HS-TV10~61 보존. HS-TV01~09 그룹 참조 유지. RES-05 UNKNOWN 별도 판정불가 적용.
- 기존 Viewer 33/33, 추가 참조 55/55, 역사 503/503 연결 경로 작성(미연결 0, GAP 29행·대체/제외 26행 원문 근거 연결), MCP 22 및 HS P2 4 참조 연결. 이는 기능 수 증가 또는 역사 의미 독립 검증 완료를 뜻하지 않는다.
- 근거: PLAN-02-REQUIREMENT-TRACEABILITY.md, PLAN-02-09-AC-TV-REVIEW.md, PLAN-02-09-SUPPLEMENTAL-TRACEABILITY.md; 검수 기준 커밋 e683ee46a5fb0f7e5c095f8bd7251c23517718de.
- **판정: 연결표 작성 및 구조 검증 완료 / PLAN-02-09 공식 종료 PARTIAL 유지.** 일반화된 AC의 개별 수락조건 충분성에 대한 독립 최종 확인이 남아 있다. 전체 PLAN-02의 기존 R04~R10 설계 경계/권리·보호·오케스트레이션 검증 및 실제 기술 시험 게이트도 해소된 것으로 처리하지 않는다. 기존 기준을 완화하지 않음. 805행 PARTIAL, 시험 NOT_RUN, 신규 기능/의존성/코드 승인 없음. Draft PR #2, main 변경/merge 없음.
