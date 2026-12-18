# MP-09 — 통합 기술 검증 계획 및 추적 감사 v0.1
2026-12-07 KST | IN_PROGRESS / SCOPED_TRACE_PLAN_PREPARED
Sequential after MP07/08. [Verification map](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/5d549f9c5f6ddf3700b97b5ef3a3d91a6cb511b9/docs/architecture/MP-09-VERIFICATION-TRACE-AND-GATE-MAP_v0.1.json) · [V2 NAV/ERR crosswalk](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/3e0449049cbd4dc71fa5567f71c2947706beb0e5/docs/architecture/MP-09-V2-NAV-ERR-TRACE-CROSSWALK_v0.1.json). No new product execution.

## Structural and trace audit
- V3 118 existing TV refs: prior 104 (72 fixture review, 31 regression, 1 deferred) + 5 EXT + 9 existing BAA. V4 ERR 4 existing TV incl contextual/conditional. Total122 unique entries, original roles and source pointers preserved. 72 TV linked application conditions pinned from prior source; missing linked AC condition0. Not executable fixture authoring or a semantic full audit. V3 23 remaining TVs outside scoped mapping; PH-TV15 deferred within mapped scope.
- X01–10, WSX01–12, MX01–14 =36 candidate scenario rows, all NOT_RUN, no new official IDs. Preserve separate scope and parent gate roles; no automatic PASS from related test.
- G13 V2 49×16=784 candidate cells compared to current menu: missing/extra rows0, missing dimensions0; mandatory/optional/N/A classification not approved.
- G14 V2 93 unique registered rows read against MP01 evidence. G15 24 inline, 25 grouped, 1 individual unnumbered, 14 output policy, 28 reuse, 1 group original open. 43 output/reuse rows require individual AC detail; exact scope remains larger than register. See [V2 trace](https://app.notion.com/p/42dc68f5db4c81878da5f44d7175ceff). 19 NAV direction rows and eight ERR categories mapped to approved scope, inherited common AC and candidate expected behavior, not invented canonical REQ/AC/TV. New ID0. V2 exact canonical relations and full G13 applicability remain open.
- 93/93 existing register coverage is not proof of all V2 functional requirements. Keep CV-11 source gap, FAV004 gap, 50 E04 nonleaf/insufficient, BL-R04/05 and IA-15.

## Technical evidence and gate plan
[PLAN-06-09](https://app.notion.com/p/42dc68f5db4c81e4b008f6ab8e5740d7) recorded as of inspected source: A01 DEFERRED (Windows safety), A02 limited complete (long-duration and resources unverified), A03 static bounds partial and actual render NOT_RUN/rights, A04 matched-sample intake blocked, A05 observed-only partial (game/load/package unverified), A06 synthetic evidence only; actual Save identity/decode/roster pending. Separate ongoing technical verification may update these; this is not a fresh independent probe or latest automation execution audit.
| gate | affected scope | required evidence |
|---|---|---|
| IDENTITY | Source/index/relations/migration | exact identity, same ID different sources, revision and missing refs, stable IDs |
| WRITE | Workspace/Import/migration/export writes | isolated Windows path/handle/ACL/lock/reparse/TOCTOU, durable snapshot/journal/pointer and recovery, approval; original hashes |
| RUNTIME | Spine/FX/media/preview | rights and exact runtime/build, static vs actual render/visual/performance separated |
| SAVE | V2 report/V3 PH | authorized isolated test slot and exact read-only manifest/hash, decode and actual roster; no writes |
| LOC2 | translation/advanced localization | matched XML/LOC2 source/build/pipeline; compiler separately approved, hash/token/occurrence/display |
| LOADORDER | mod analysis/manager | known build/DLC/control profiles, verified game effective behavior; recommendations only before proof |
| PACKAGE | Custom Mod Export | exact supported metadata/closure/package and controlled installation recognition separately |
| RIGHTS | external code/media/addons/AI inputs | license, provenance and authorized use, independent from technical PASS |
Reuse prior TV-W01–16 and SAFE/COM contracts; Windows physical write gate not lifted. V1 independent Tasks continue. BM01 static evidence only; BM02 blocked input; DSL issue #47 lexical candidate, not actual engine proof. Existing PH-TV15/G14(V5)/D06/D18/P04-I02–08 unchanged. Candidate test priority: protection/identity → commit/recovery → data/source parsing → feature-specific rules/runtime/Save/load/package → UI/migration/release regression. Respect separate A06→A05→A04→A03→A02 verification workflow, not duplicated here. Actual execution requires appropriate environment, authorized fixtures, scoped approval and evidence.
Results: record version/commit/environment/input hashes and scope, exact steps and expected/observed, PASS/FAIL/PARTIAL/NOT_RUN/BLOCKED, affected gate, evidence link; no blanket pass or inferred role promotion.

## Remaining work before MP09 logical closure
1. V2 current canonical trace disposition: distinguish actual existing individual AC vs shared evidence vs missing individual AC; 43 output/reuse rows, NAV19/ERR8, remaining nonleaf references. No historical recovery or fabricated ID; if no existing equivalent, register proposed detail for approval/assignment in appropriate V2 Detail Plan.
2. G13 screen-specific required/optional/N/A review from actual approved contracts; do not infer from proposed menu label; unsupported marked with reason. G14/G15 semantic limitations remain.
3. Document gate/fixture dispositions for remaining scoped detail and affected version inheritance; verify no false PASS. Actual product execution stays in Verify/technical work, not a precondition to master logical planning except as specified.
MP07 and MP08 logical complete; MP09 IN_PROGRESS, Master 8/12 Review. MP10 not marked started in this record. No code/main/Tasks/Figma/license edits. No new formal IDs, modules, edges, or scope/priority change.
