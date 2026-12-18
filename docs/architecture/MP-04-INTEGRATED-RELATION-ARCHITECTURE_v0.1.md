# MP-04 — V1~V6 관계 아키텍처 통합 설계 v0.1
2026-12-07 KST | LOGICAL_DESIGN_REVIEW_COMPLETE / PHYSICAL_GRAPH_AND_VERIFY_OPEN

## 1. 기준과 범위
- [MASTER-PLAN-001](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709), [MP-02](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/ade8e25dfc9a8e0a00fe1552f6ce7b6be95df24a/docs/architecture/MP-02-INTEGRATED-ARCHITECTURE_v0.1.md), [MP-03](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7facca2e20eda397582b041577c617007fda31e5/docs/architecture/MP-03-INTEGRATED-DATA-ARCHITECTURE_v0.1.md).
- [PLAN-03-07](https://app.notion.com/p/42cc68f5db4c818481adf62cc9a361ec), [PLAN-02-04](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7), [PLAN-02-10](https://app.notion.com/p/42dc68f5db4c8141b90af7b4fec43202), [V2 REL](https://app.notion.com/p/42cc68f5db4c81cea4b0d9ca3d37e420), [V2 MM](https://app.notion.com/p/42dc68f5db4c8129b965dce77597db5c), [V2 MC](https://app.notion.com/p/42dc68f5db4c81c18e6cd91993b40f3e).
- [고정 계약/추적/합성 검증 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f48f4134ee254df50fe4e7487ff388bccd828ff8/docs/architecture/MP-04-RELATION-GRAPH-CONTRACT-MAP_v0.1.json) — blob ae98047dba0097b3b0e34f8f326ac5866f55e87e; MP-01 종료 정정본, V3 FIX-30 및 채택된 현행 재구성 원문 snapshot, V4~V6 고정 기준선 source pins 포함. 기존 역사 원문 회복 주장 없음.
- V1 승인 설계의 관계 및 허용표를 보존. 아래 신규 논리 구분, 키/알고리즘/출력 모델은 상위 설계 후보이며 정식 REQ/AC/TV/모듈/직접 호출 추가가 아님. 실제 그래프 DB 도입 없음.

## 2. 관계 모델과 역할 분리
| 개념 | 정의 및 책임 |
| --- | --- |
| Reference | 원문 명시 참조 및 target selector. 선언 존재와 대상 해결 성공은 별개. |
| Relation | 근거·관계 종류·방향·source context·revision을 보존하는 논리 연결. |
| Dependency | 확인된 필수/선택/외부/미확인 의존성. 포함/상하위/유사/참조 관계를 무조건 필수로 취급하지 않음. |
| Impact | 선택된 snapshot/가상 변경에 대한 직접/간접 영향 후보와 경로. 실제 변경/인과 확정 아님. |
| Graph | 특정 관계 목적의 view/projection. 저장 엔진과 독립, 화면에서 숨겨도 원본 edge 유지. |

I04 명시 참조 추출 → D02 관계/Evidence 정책 → A04가 I05 저장/게시 조율 → A08 공개 조회. A09는 route 및 복귀 문맥, D03은 검증된 규칙. V1 직접 업무 호출 97 유지; 위는 데이터 흐름/책임이며 I04→I05 같은 신규 직접 호출을 허용하지 않는다. V3 DRE/MA/GSE 등은 논리 소비 후보; A08 확장 또는 별도 책임 물리 배치 MP-05/Detail Plan. UI는 A08 계약, SQL/원본 파싱 직접 접근 금지.

## 3. RelationRef / Reference resolution
기존 PLAN03-07 필드: relation_id, from_record_id, target_type, target_data_id, target_record_id?, target_file_ref?, relation_kind, direction, resolution, evidence[], source_context, index_revision.
상위 확장 후보: graph namespace, exact from RecordRef/revision, declaration occurrence + raw span, target selector, candidate refs, resolution rule/version, selected target only if resolved, condition/state, coverage, source/record revision, evidence class, verification status. 동일 선언에서 복수 의미가 확인되면 kind를 보존; 반복 필드 occurrence 및 복수 대상 유지. 논리 edge key는 선언 주체+원문 발생 위치/문맥+kind+대상 selector 후보이며 실제 PK/영속 ID·이동 정책 미확정. 대상 선택 결과가 변할 때 원래 선언 자체와 분리하여 새 snapshot으로 게시.

| Resolution (기존 후보) | 판정 |
| --- | --- |
| RESOLVED | 확인된 schema/문맥과 대상 근거, 정확한 target RecordRef/FileRef |
| AMBIGUOUS | 복수 후보 또는 해결 규칙 불충분; 임의 winner 없음 |
| MISSING | 지원된 참조 규칙과 완전한 해당 탐색 범위에서 대상 부재 확인 |
| UNKNOWN | 접근 실패/미탐색/미확인 규칙/불충분 근거 |
| UNSUPPORTED | 알려진 미지원 형식/기능 |
직접 명시 문자열도 대상 식별이나 실제 실행 지원을 보장하지 않는다. 패턴/텍스트 유사/사용자 제안/AI 추론은 직접 원문 근거와 별도, confidence 숫자만으로 승격 금지. V3 COM-04 L1~L5와 COM-07 검증 상태 및 구현 상태 독립. 조건 만족/불만족/판정 불가(unknown≠false). 원문 출처/필드/span/fingerprint/parser version, 후보 선정 근거, 규칙/환경을 추적.

V1 REFERENCES/USES/EXCLUSIVE_TO 유지. V3-DRE-001의 Definition/Reference/Ownership/Requirement/Trigger/Modifier/Resource/Localization/Reward/Restriction/Interaction/Dependency/Conflict/Unknown 원래 명칭 보존. V1 kind와 V3 세부 유형의 1:1 대응/enum 통합은 검증 전 확정 금지. V2 Trigger/Condition/Target/Action/Effect/State/Resource/Result/Reference/Evidence는 논리 표현이며 게임 실제 필드명 아님.

### 관계 예시
- Hero skill .effect → effect .name → .buff_ids → buffs[].id (명시 문자열 및 대상 확인). equipment upgradeRequirementCode는 영웅/장비 문맥으로 해결. art .icon/.anim/.fx는 리소스 실제 존재/근거. Localization key 패턴은 후보. 실제 전투 실행 순서의 증거 아님.
- 동일 data_id가 Base/Local/Workshop/Custom에 있더라도 정확한 SourceRef/RecordRef 독립. 같은 source/context 정확 후보 우선 제시하되 자동 선택/게임 적용 승자 아님. 다른 source는 명시 의존성 또는 검증된 해결 규칙이 있어야 확정.
- 정방향은 선언 주체→참조 대상, 역방향은 동일 edge_id 역조회. 미해결 후보 역조회는 별도 표시(확정 edge와 합치지 않음). 실제 원문/스냅샷 근거 없는 target 링크는 이동 불가로 안내.

## 4. 논리 그래프 10개
| 그래프 | 버전 | 노드 | edge 및 판정 | 순환 정책 |
| --- | --- | --- | --- | --- |
| CONTENT | V1/V2/V3 | RecordRef / target selector / resource ref | definition, reference, ownership, modifier, restriction, reward, interaction, localization, resource; exact source+context; unresolved selector retained; same edge reverse query | data cycles may be valid; bounded traversal |
| MOD_DEP | V1/V2/V3 | source-qualified mod/version | required, optional, external, unknown; containment separate; declared dependency plus version/target/coverage; no name-based hard edges | required confirmed edges only SCC; missing/unknown separate |
| ORDER | V1/V2/V3 | mod/provider/profile | configured order, verified game order, proposed precedence; discovery order not engine order; hard precedence only verified/approved rule | contradictory constraints separate from dependencies; no actual apply |
| FLOW | V2/V3 | trigger, condition, target, action, effect, state, resource, result | condition/transition/effect; explicit order only; static ref != actual execution; true/false/unknown | loops/retrigger can be valid; no termination or causality claim |
| IMPACT | V3 | fixed snapshot refs or virtual overlay | forward prerequisites/reverse consumers/multi-hop paths; direction, evidence, path, condition, coverage, stale reason | visited set/depth/node/edge limits; no auto-edit |
| CREATIVE | V4 | plan/member/technique/scene/state candidates | plan membership, technique use, scene order, proposed dependencies; R002 affected revision/review; plans not runtime facts | plan cycles not engine proof; validate supported format |
| RUNTIME | V5 | session instance, state definition, observed event | observed state/transition, inference, scope; build/session/time/identity/evidence; separate actual vs simulated | repeated state not necessarily error; no write/persistence approval |
| EXTERNAL | V6 | source authority/event/action candidates | direction, authority, mapping, acknowledgment, result; auth, event identity, version, units, permission; mock first | feedback/dedup guard, no automatic retry/payout/action |
| TRACE | V1~V6 | REQ/AC/TV/qualified prior refs | direct/active, conditional, context, regression, deferred, prior reference; retain native role vocabulary and revision; no semantic equivalence | reference cycles not hard implementation dependency |
| ARCH | V1~V6 | module/call/import/dispatch node | approved direct allowlist, actual import, dispatch, candidate refs separately; 40/97 approved only; A05 A04-only; X01 split in actual code graph | approved direct graph acyclic; actual graph not tested |
10개는 물리 저장소/서비스 수가 아님. 기존 I05 relations/relation_candidates의 저장·검색 후보를 재사용, 모든 그래프를 SQLite에 영속화할지 여부는 후속 설계. TRACE/ARCH는 프로젝트 설계/검증 그래프이며 게임 데이터 Index에 섞지 않는다. V5/V6 isolated graph는 이전 버전 필수 의존성 아님.

## 5. Dependency / Load order
Dependency edge 방향은 consumer→prerequisite, precedence edge는 earlier→later; 두 그래프 방향을 그대로 혼합하지 않는다. 요구 관계에서 load order를 자동 도출하지 않으며 규칙 확인 후 조건부 precedence로 변환. 필수/선택/외부/미확인, 포함 관계, 버전 범위, source identity, 선언/사용자 계획/검증된 규칙을 구분. 선택/외부/미확인 edge를 일괄 hard dependency로 올리지 않는다. 탐색 실패는 missing 아님. 필수 확인 관계의 SCC(자기 루프 포함) 및 대상/버전 조건 분석; 순서 제약 그래프 별도 SCC/topological sort. hard cycle/모순은 자동 순서 확정 금지, 검증/승인 경계로 인계; 구체 SAVE_BLOCK/EXPORT_BLOCK 사유는 A14의 기존 정책으로 판정. V1 내부 계획/V2 수동 순서, V3 자동 최적화/추천 후보와 실제 매니저 적용 분리. Discovery→Configured→Game-confirmed→Effective 구분. 파일/ID/리소스 겹침은 충돌 후보, actual conflict/replaced/winner는 환경·검증 규칙 근거 필요. 추천 순서를 실제 적용으로 표시하지 않음.

## 6. Impact Analysis 및 순환 처리
1. 명시 scope, exact RecordRef, index_revision, source/record/workspace revision, coverage, filter/condition/rule version 및 실제/가상 context 고정. 빈 선택을 전체로 확대하지 않음.
2. 정방향으로 선행 참조, 역방향으로 참조 주체/소비자를 탐색. 변경 종류(필드/정의 ID/삭제/리소스/번역/출처/순서/규칙)에 맞는 edge kind 및 영향 규칙 선택. 조건 unknown은 후보 유지. 노드 도달만으로 실제 영향 확정 금지.
3. 직접 1-hop과 간접 multi-hop 분리. 경로/근거/조건/거리와 제외·미해결 표시. BFS/DFS + 방문 집합은 후보, 단순 방문으로 다른 근거 경로를 소실시키지 않도록 edge ID 수집, 동일 노드라도 조건/문맥이 달라지면 평가 key 분리; 경로 열거 상한/중복 제거/순환 표기 및 취소를 명시. 실제 depth/node/edge/time/memory 상한은 성능 검증 후.
4. 순환은 종류별 판정: 콘텐츠·발동 반복은 허용 가능, 필수 모드 의존/확정 precedence는 모순 검사, 아키텍처 직접 호출은 DAG, TRACE 참고/회귀 관계는 hard dependency가 아님. 순환을 잘라 숨기거나 임의 제거 금지. SCC/경로는 결과 근거로 표시.
5. 결과 후보: ImpactResult(input snapshot, change scope, direct/indirect refs, candidate paths, evidence, conditions, unresolved, coverage, truncation, stale reason). 분석/가상 overlay는 원본/Save/Workspace 불변. 실제 변경/적용은 A13 명시 승인과 validation, Export 별도. 가상 before/after diff의 Removed는 동일 범위와 확인된 부재, 미탐색/숨김은 unknown/비교 불가.
6. 변경 invalidation: A04/I05가 변경된 정의·선택 후보·역참조·LOC/resource 및 해당 projection 영향을 재해석, 동일 published snapshot으로 게시. 실패/stale scope 보존, cursor/revision 불일치 재조회. 이전 분석/연구 기록은 보존하고 재검증 필요 표시; 원문/권한/규칙 미확보 시 재현 보장 없음.

## 7. Graph UI 및 버전 확장
V2 기본 관계 목록/그래프/발동 흐름; V3 DRE 그래프와 고급 조건/영향/검색·비교; V4 테마/스토리/시스템/경제/던전 창작 계획의 멤버/기법/검수와 R002 revision 연결. V5 실제 상태 인스턴스/관측 이벤트의 session/build/time/identity/누락 구분, V6 external authority/direction/units/event/approval/outcome. 후속 런타임·외부 경로 실제 지원 미승인. V5 G11 그래픽 규칙 우선순위는 속성별 구체 범위 규칙(포함 비교 불가 시 충돌/기본/차단), 일반 모드 load order로 확장 금지. V6 피드백/중복·불명 결과 자동 재실행/보상 금지.

GraphView 후보: node/edge 원래 refs, labels, source, relation kind/resolution/evidence/condition, revision, visible/hidden/truncated counts, selection/filter, exact navigation target 및 back context. 간선/노드 숨김≠삭제. 실제 지원되는 route만 A09 이동. graph layout/interaction/legend/성능 상한 MP-06 및 Detail Plan. 접근성 있는 표/목록과 동일 근거 계약. 미확인 대상 placeholder와 후보 목록; 확인된 관계와 조건부/추정 스타일 구분. 실제 위치/색상/컴포넌트 미확정.

## 8. 개별 V3 DRE 추적
| REQ | 기능 | 논리 그래프 | 설계 대응 |
| --- | --- | --- | --- |
| V3-DRE-001 | 관계 유형 분류 | CONTENT | typed classification; multiple meanings retained |
| V3-DRE-002 | 정방향 참조 분석 | CONTENT | forward exact candidate lookup |
| V3-DRE-003 | 역방향 참조 분석 | CONTENT | reverse same edge |
| V3-DRE-004 | 다단계 관계 추적 | IMPACT | bounded traversal |
| V3-DRE-005 | 연쇄 효과 분석 | FLOW, IMPACT | conditional effect chain; no execution proof |
| V3-DRE-006 | 교차 모드 관계 분석 | CONTENT, MOD_DEP, ORDER | cross-source candidates; effective separate |
| V3-DRE-007 | 조건부 관계 분석 | FLOW, IMPACT | three-valued conditions |
| V3-DRE-008 | 변경 영향 범위 분석 | IMPACT | direct/indirect affected candidates |
| V3-DRE-009 | 관계 오류 및 순환 참조 분석 | CONTENT, MOD_DEP, FLOW | cycle type distinction |
| V3-DRE-010 | 관계 그래프 시각화 | CONTENT, IMPACT | graph projection with hidden/partial scope |
| V3-DRE-011 | 관계 검색 및 필터 | CONTENT, IMPACT | scope/filter/search |
| V3-DRE-012 | 관계 비교 분석 | CONTENT, IMPACT | comparable revision diff |
| V3-DRE-013 | 가상 변경 영향 분석 | IMPACT | virtual overlay only |
| V3-DRE-014 | 관계 패턴 탐색 | CONTENT, IMPACT | pattern candidate |
| V3-DRE-015 | 분석 결과 저장 및 연계 | IMPACT | history/handoff, no write |
DRE 15/15 정확 ID/원문 포인터 및 AC 참조 재조회, 추가 COM/MA/GSE/AMM 핵심 18개 참조. 관계 유형의 의미 검토 대상에 한정, 507개 전수 관계 의미 확정 아님.

## 9. 구조/합성 검증
| 검사 | 결과 |
| --- | --- |
| 논리 graph / MP-03 family | 10 / 미등록 참조 0 |
| DRE 15개 연결 | 15/15, 중복 0 |
| V1 승인 direct graph | 40 nodes / 97 edges / 40 visited / cycle 0 |
| V5 선정 논리 후보 | 35 / 37 / 35 visited / cycle 0 |
| V6 선정 논리 후보 | 24 / 28 / 24 visited / cycle 0 |
| 합성 reference algorithm | 5/5; 제품 AC/TV 아님 |
| 신규 승인 모듈/호출 간선 | 0/0 |

- SYN-01 forward cycle terminates — PASS (synthetic only)
- SYN-02 reverse uses same edge IDs and excludes unresolved — PASS (synthetic only)
- SYN-03 depth limit yields partial — PASS (synthetic only)
- SYN-04 same DataID cross-source is ambiguous, no selected target — PASS (synthetic only)
- SYN-05 confirmed hard dependency cycle distinct from optional edge — PASS (synthetic only)
SYN-04는 합성 ambiguous fixture의 속성 확인이고 실제 resolver 실행이 아님. SYN-05는 필수 관계만 뽑은 합성 DAG 검사. 실제 SCC 구현/전체 경로 열거/성능/파일 매핑/동적 dispatch 미검증. MP-01의 V3 508 역할/RC2 539(영역 고유448+상위91), V4 277/V5 115/V6 133 AC–TV는 trace 역할이고 실제 호출 아님. V3 433/V4 407/V6 123 prior refs는 참고/후보, hard edges로 승격 금지. V1 A05→A07 최대 허용표 보존(실행 A04-only), RefreshSource 명시 handler와 A16→A13 committed registry 유지. V1 실제 AST/import/dispatch, 전역 물리 의존성 IA-15 미검증.

## 10. 판정과 인계
MP-04 상위 논리 관계 설계 작성 및 구조 검토 완료. 기존 REL-AC01~07, V2-AC-C04~06 후보, 실제 제품 AC/TV NOT_RUN 유지. V2 G13~15, BL-R04 PARTIAL/BL-R05 82/16, PH-TV15 보류, V5 G14/V6 D06/D18, 7 위험/RIGHTS OPEN. RISK-IDENTITY/LOADORDER/RUNTIME 등 실제 검증 필요. 새로운 graph DB/스키마, API/함수/물리 호출, SCC/impact/실제 game behavior 승인 아님. 기존 코드/main/기준선 변경 없음; V1 Tasks 계속. MP-05 서비스 아키텍처(공개 Protocol, DTO, Capability, dependency injection, error/task/revision, graph query/analysis boundaries) 다음. MP-06 UI, MP-07 Workspace, MP-08 compatibility, MP-09 actual verification.
