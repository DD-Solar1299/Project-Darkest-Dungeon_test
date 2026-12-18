# DP2-04 — 몬스터·골동품 상세 설계 v0.1
2026-12-07 KST | DOMAIN_DESIGN_DRAFT_COMPLETE / USER_REVIEW / TECHNICAL_VERIFY_OPEN

## 1. 기준과 범위
[DP2-04 상세 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/dc09d09302396e8c222131148a0b82cfc631ac92/docs/architecture/DP2-04-MON-CUR-SCREEN-DATA-TRACE_v0.1.json), [DP2-03 공통 계약](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/15d0c20756e7d53b9d5a586ef1a88d852539ab9a/docs/architecture/DP2-03-SCREEN-NAV-ERR-MIGRATION-CONTRACT_v0.1.json), [DP2-02 기존 추적](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/390a46c153a23baa9e8be3453042ddc0fed48e93/docs/architecture/DP2-02-REQ-AC-TV-TRACE_v0.1.json). Notion MON/CUR 공통 및 11개 소분류 원문 직접 대조. 승인 기능 범위와 기존 정식 ID 보존. 11화면 × 16 기능=176, M95/O75/E6/N0, 분류 변경0. MON-001~005/CUR-001~007 개별 12개 기존 원문과 화면 연결, MON-006~020 15개 후보 및 CUR-G01~12 그룹은 공식 발급/개별 의미 확정 아님. CUR-008/009 공동 출력 원문을 개별 역사 정의로 분리 추정 금지.
최신 CL-02/03/07, NAV A/C, RES R003~005 및 보상 07-2 적용. 모든 물리 배치, DTO, 시험 사례는 Plan 제안. 실제 게임 파서/규칙·스키마·서비스 코드·파일/권리·게임 인식 시험 미수행, 기존 위험7 및 RIGHTS OPEN. V1·main 변경 없음.

## 2. 11개 화면 계약
| 화면 | 승인 범위 | 입력 | 출력 |
|---|---|---|---|
| [몬스터 목록](https://app.notion.com/p/42dc68f5db4c810295cbc3830ec7969f) | 목록/카드, 난이도별 독립 보존 및 근거 그룹 비교, 선택 객체 NAV 5 방향 | Source scope, query/filter/sort/view, selected RecordRef, index revision | Page<Monster projection>, exact selection, verified difficulty group, unknown group |
| [몬스터 뷰어](https://app.notion.com/p/42dc68f5db4c81ffb38dc759c24baede) | AI·특수 행동·보상 조회 및 담당 설정에서 검증된 편집 | Monster RecordRef + revision + difficulty + SkillRef/ResourceRef | field evidence, skill range, AI nodes, rewards, support status |
| [몬스터 구성](https://app.notion.com/p/42dc68f5db4c8132ab0dc2cdc64ed0b0) | 몬스터 중심 출현 조회, Encounter 배치 편집은 던전 담당 | Monster RecordRef + verified reverse refs + EncounterRef + revision | Encounter projection, formation/condition/weight evidence |
| [몬스터 도감](https://app.notion.com/p/42dc68f5db4c81d58d37e94481b5e529) | 몬스터 중심 관계 조회 | Monster ref, relation filters, revision | RelationRef list/graph + evidence + target support |
| [몬스터 스킨](https://app.notion.com/p/42dc68f5db4c819f991acf67995a0eba) | 이미지·애니메이션·FX 조회 및 검증된 스킨 편집 | Monster ref, exact ResourceRef, WorkspaceRef/revision if edit | resource manifest, preview state, ChangePreview, ValidationReport |
| [몬스터 설정](https://app.notion.com/p/42dc68f5db4c81438f00e8bb3946aa99) | 고유 정의·AI/특수·스킨/보상 검증 편집, Encounter 별도 | exact owner ref, WorkspaceRef, expected revision, supported field change | ChangePreview, impact, saved revision, ValidationReport |
| [골동품 목록](https://app.notion.com/p/42dc68f5db4c8105aa3ec49c8da72cc4) | 목록·카드·테이블 및 결과별 필터, NAV 4 방향 | scope/query/filter/sort/view, selected Curio ref, revision | Page<Curio projection>, exact selection, evidence-based filters |
| [골동품 뷰어](https://app.notion.com/p/42dc68f5db4c81a79492f662662aad38) | 조건·결과·가중치·검증 확률 조회, 편집 담당 설정 경유 | Curio ref, investigate or exact supported item ref, revision | conditions, branches/results, loot/effect refs, dialogue, raw weight/probability state |
| [골동품 도감](https://app.notion.com/p/42dc68f5db4c81bbadd2d7b0d579f73b) | 기벽·장신구·아이템·영웅 관계 및 발동 흐름 | Curio ref, relation filters/direction, revision | RelationRef list/graph, condition evidence |
| [골동품 스킨](https://app.notion.com/p/42dc68f5db4c818cb1a7e8ff8b80d1d0) | 이미지 조회·비교·검증 편집, 애니메이션/FX 기술 검증 | Curio ref + ResourceRef + workspace/revision | manifest, image diff, ChangePreview, ValidationReport |
| [골동품 설정](https://app.notion.com/p/42dc68f5db4c8172be6be34fa4d49dcd) | 상호작용·조건·보상·효과 참조 검증 편집; 출현 던전 담당 | owner Curio ref + WorkspaceRef/revision + branch/ref + supported intent | ChangePreview, impact, saved revision, ValidationReport |

### 몬스터 목록 — LIST
- 표시 및 조작: 검색·정렬·던전/종족/Encounter/Boss·출처/DLC·난이도·크기·영웅 전용/소환 필터(확인된 필드만); 카드/목록; 선택 이미지·이름·ID·출처·난이도·종족·크기; 관련 작업 메뉴; Raw/LOC/Source/Compare/Export
- 서비스/행동: 읽기·비교, 선택 관련 이동·A18; 쓰기 없음
- 기존 ID: MON-001, MON-002, MON-003, MON-004; 확장 후보(정식 아님): MON-006, MON-007, MON-020.
- 시험 후보: 동일 DataID Base/Mod 및 난이도별 레코드 → 출처별 독립 보존, 실제 근거 그룹만 비교; 던전/종족/Encounter/Boss 및 미확인 필터 → 실제 참조만 포함, 미확인 별도; 선택 이동 및 복귀 → 5 방향 exact context 및 검색·필터·보기·스크롤 복원.
- 기술 게이트: 분류·난이도 그룹·이미지·ID 안정성. NOT_RUN.

### 몬스터 뷰어 — DETAIL
- 표시 및 조작: 이미지/지원 미리보기·이름/ID/Source/DLC/난이도/종족/크기·점유; Stats/Resistances; 스킬 수치·사용/대상 위치/진영/범위/조건/효과; AI 조건·우선순위·가중치·발동 흐름; 소환/변신/부활/사망/강제행동/보스 단계/아군 활용/리소스 변화(근거 있는 경우); 보상·드롭·수량·조건·가중치; Raw/Related/LOC/Compare
- 서비스/행동: 선택·비교·근거 확인, owner handoff·A18; 직접 쓰기 없음
- 기존 ID: MON-001, MON-005; 확장 후보(정식 아님): MON-008, MON-009, MON-010, MON-011, MON-013, MON-014.
- 시험 후보: 스킬 범위/점유 및 특수 대상 미확인 → 확인된 토큰만 시각화, 미확인 Raw 표시; AI/보스 단계·소환 → 정의 조건/순서 근거 보존, 시뮬레이션 금지; 몬스터 보상과 Encounter 보상 → 실제 소유권·수량·조건·가중치 구분; 누락/미지원 값 → 0 추정 금지, 동일 근거 출력.
- 기술 게이트: 실제 파일·범위/점유·AI·특수 행동·보상. NOT_RUN.

### 몬스터 구성 — RELATION
- 표시 및 조작: 선택 몬스터·던전/지역 필터; Dungeon/Region/Interior/Encounter/Spawn/Formation 목록·역참조; 함께 출현하는 몬스터·실제 배치/점유·Weight/Condition/Summon/Boss; 정확 던전 구성 이동
- 서비스/행동: 조회/필터/관계 이동만; 던전 구성에서 편집
- 기존 ID: MON-004, MON-005; 확장 후보(정식 아님): MON-012.
- 시험 후보: 두 Encounter의 직접 참조 및 동일 ID 다른 Source → 정확 역참조, 모호/누락 분리; Formation/weight 근거 미확인 → 확인 배치만 표시, 확률 추정 금지; 출현 편집 요청 → 던전 담당 이동, 자체 쓰기 없음.
- 기술 게이트: 실제 Encounter/Spawn/Formation/소환 규칙. NOT_RUN.

### 몬스터 도감 — RELATION
- 표시 및 조작: 관계 유형/방향/출처 검색; Skill/Effect/Buff/Debuff/Quirk/Disease/Item/Trinket/Hero/Monster/Dialogue 목록; 정·역·교차 참조, 그래프/발동 흐름; 파일/LOC/Raw 근거
- 서비스/행동: 조회/정확 이동·A18, 담당 설정 handoff
- 기존 ID: MON-005, QUIRK-004; 확장 후보(정식 아님): MON-015.
- 시험 후보: Skill→Effect→Buff 실제 chain → 각 edge 근거 및 누락 보존; 동일 모드에만 존재하는 기벽/영웅 → 관계 생성 금지; 미지원 대상 → 이유와 이전 문맥 보호.
- 기술 게이트: 실제 참조 해석. NOT_RUN.

### 몬스터 스킨 — MEDIA
- 표시 및 조작: 리소스 선택, 이미지/animation/FX/Skeleton/Mesh 확인 참조; 정적/지원 runtime 미리보기; 파일·경로·출처·형식·누락·권리; 교체/추가 후보·diff/Validation; 팔레트/병합/재생 검증 전 확정 금지
- 서비스/행동: ResourceService read, WorkspaceService edit, Validation, runtime release; rights gate
- 기존 ID: MON-001, MON-005; 확장 후보(정식 아님): MON-016, MON-017.
- 시험 후보: 동명 FX 두 Source, Atlas/PNG 누락 → 정확 참조 및 누락/미지원 구분; 형식/팔레트/병합/권리 미확인 → 미지원 편집 차단, 미리보기≠게임 인식; 교체 중 저장 실패 → 원본과 마지막 정상 revision 보호.
- 기술 게이트: A02/A03, TV-D08, 몬스터 포맷·runtime·rights. NOT_RUN.

### 몬스터 설정 — EDIT
- 표시 및 조작: Workspace 명시 진입; 기본/스탯/저항/스킬·범위/AI·특수/보상/리소스 참조/번역/Raw; 몬스터 소유 Loot table/ref·아이템·수량·조건·가중치, 공유 영향; Form/Table/Reference/지원 Raw·diff·Validation; 공통 신규/복사/템플릿/Import/수동 Batch
- 서비스/행동: A13 save/A14 verify/A16 compose/A17 explicit export; 공용 정의 도감, LOC 공통
- 기존 ID: MON-001, MON-005; 확장 후보(정식 아님): MON-018, MON-019.
- 시험 후보: 동일 ID 출처와 미인식 속성 → 선택 ref만 변경, unknown 보존; 공유 Loot 수정 → 영향 미리보기·승인, Encounter 소유 편집 거부; 공용 Effect 복사 후 선택 참조 변경 → 등록 규칙 검증, 부분 실패 정상 완료 금지; stale/필수 누락/저장 실패 → 정상본 보호, SAVE_BLOCK/EXPORT_BLOCK 구분.
- 기술 게이트: 소유·스키마·AI·Loot·roundtrip·쓰기·패키지. NOT_RUN.

### 골동품 목록 — LIST
- 표시 및 조작: 검색/정렬/던전·Interaction Item·Game Type·Viewer Category·출처/DLC·결과·강제 기벽 필터; 목록/카드/테이블 동일 dataset; 이미지/이름/ID/지역/유형/출처/결과 요약·Pin/Favorite; 선택 상세/비교/관련 작업
- 서비스/행동: 조회/비교/4방향 이동/A18
- 기존 ID: CUR-001, CUR-002, CUR-003, CUR-004; 확장 후보(정식 아님): CUR-G01~12 (group only).
- 시험 후보: 동일 ID 다른 출처 → 독립 표시; 던전/아이템/결과 필터 → 실제 근거만, 미확인 별도; Game Type vs Viewer Category → 원본값과 내부 분류 분리; 관련 작업 이동/복귀 → 4 방향 exact context.
- 기술 게이트: Curio 원문·분류·아이템·결과 관계. NOT_RUN.

### 골동품 뷰어 — DETAIL
- 표시 및 조작: 이미지/이름/ID/Source/DLC/Game Type/지역/LOC/상태; 기본 조사와 아이템 사용 분리; 조건/대상/특수 상태; 결과 선택·효과 적용·Loot 내부·조건부 확률 단계별 표, 원본 가중치와 검증 확률 별도; Loot/Buff/Debuff/Effect/기벽/질병; 조사/아이템 대사·occurrence·fallback; Raw/Related/LOC/Compare
- 서비스/행동: 상호작용 선택·정확 참조·owner handoff·A18; 직접 쓰기 없음
- 기존 ID: CUR-005, CUR-006, CUR-007; 확장 후보(정식 아님): CUR-G01~12 (group only).
- 시험 후보: 기본 조사 및 두 아이템 조건/결과 → 분기별 독립 결과·대상·효과; weight와 하위 loot/효과/조건부 확률 미확인 → raw 값만, 임의 합산/곱셈/정규화 금지; LOC 누락 및 복수 occurrence → 정확 대사/언어 fallback/누락 구분; 강제 기벽 조건 → 실제 관계/근거만 표시.
- 기술 게이트: 상호작용 parser·조건·가중치/확률·LOC2. NOT_RUN.

### 골동품 도감 — RELATION
- 표시 및 조작: 기벽/장신구/아이템/영웅 목록; 던전/질병/효과/버프/전리품/대사 확인 근거 시; 강제·특별 조건, 정/역/교차 참조, 그래프·발동 흐름·원문 근거
- 서비스/행동: 조회·정확 이동·A18, 담당 설정 handoff
- 기존 ID: CUR-007, QUIRK-003, QUIRK-006; 확장 후보(정식 아님): CUR-G01~12 (group only).
- 시험 후보: 기벽→골동품 강제 조건 → CUR-007 골동품 중심과 QUIRK-003 기벽 중심 구분; 같은 모드 장신구/아이템/영웅 → 근거 없으면 edge 금지; 삭제/미지원 대상 → 이유·복귀 보호.
- 기술 게이트: 실제 참조/강제 조건. NOT_RUN.

### 골동품 스킨 — MEDIA
- 표시 및 조작: 이미지/ResourceRef 목록·경로/출처; 원본/변경 비교; 누락/형식/권리/지원 상태; 검증된 교체·추가 후보, Workspace·Validation; palette/merge/animation/FX 검증 전 확정 금지
- 서비스/행동: ResourceService 조회/비교, Workspace 지원 교체, Validation
- 기존 ID: CUR-001; 확장 후보(정식 아님): CUR-G01~12 (group only).
- 시험 후보: 동명 이미지 두 Source 및 누락 → 정확 참조 및 누락 상태; 검증 이미지 교체와 미지원 animation → 지원 범위 분리; 저장 실패/권리 불명 → 정상본·원본 보호.
- 기술 게이트: 이미지 등록·animation/FX·rights·쓰기. NOT_RUN.

### 골동품 설정 — EDIT
- 표시 및 조작: Workspace 명시 진입; 기본/유형/조사/아이템 사용/조건·대상/결과/효과·기벽·질병 참조/대사·리소스 참조/Raw; 조사 및 아이템 보상 table/ref·아이템·수량·지급 조건·가중치·공유 영향; Form/Table/Reference/지원 Raw·diff·Validation; 공통 신규/복사/템플릿/Import/수동 Batch
- 서비스/행동: A13/A14/A16/A17; 공용 도감, 번역 자원 관리자, 스킨 담당
- 기존 ID: CUR-001, CUR-004, CUR-005, CUR-006, CUR-007; 확장 후보(정식 아님): CUR-G01~12 (group only).
- 시험 후보: 조사/아이템 분기 하나만 수정 → 다른 분기 및 unknown 보존; 공유 Loot 및 던전 출현 수정 → 공유 영향 승인, 출현은 던전, 공용 Loot 전용 편집 보류; 효과/번역/자원 참조 → 실제 owner·token·참조 검증; stale/필수 누락/저장 실패 → 원본·정상본 보존 및 Export 차단.
- 기술 게이트: 실제 조건·보상·roundtrip·쓰기·패키지. NOT_RUN.


## 3. 대표 와이어프레임 (공통 AppShell 내부)
### 몬스터 목록/뷰어
```text
[검색 / 던전 / 종족 / 난이도 / 출처 / 보기]
┌─────────────────────────┬──────────────────────────┐
│ 목록/카드                │ 선택 몬스터 [관련 작업 ▾] │
│ Base A / Mod A           │ 이미지·이름·ID·난이도     │
│ 난이도별 별도 ref        │ 그룹 근거 / 비교          │
│ 미확인 분류 별도          │ Source / LOC / Raw        │
└─────────────────────────┴──────────────────────────┘
[몬스터 뷰어 — READ ONLY]
┌─────────────────────────┬──────────────────────────┐
│ 이미지/지원 미리보기     │ 능력치 / 저항 / 점유       │
│ 스킬 목록               │ 선택 스킬 수치·조건·효과   │
│ 사용/대상 위치 표시      │ 실제 토큰·근거 / 미확인    │
├─────────────────────────┴──────────────────────────┤
│ AI 행동 | 특수 메커니즘 | 보상 | Related | Raw | LOC │
└────────────────────────────────────────────────────┘
```
스킬 범위는 확인된 원문 사용 위치/대상 위치/진영/대상 유형·점유에만 기반. 예시 칸은 실제 전투 판정 아님. AI 그래프는 정의된 조건/우선순위/분기·참조 시각화, 시뮬레이션/예측 V3. 몬스터 구성은 등장 역참조/Formation 읽기, 배치 변경은 던전.

### 골동품 목록/뷰어
```text
[검색 / 던전 / 아이템 / 유형 / 결과 / 출처 / 카드·표]
┌─────────────────────────┬──────────────────────────┐
│ 골동품 카드/목록/테이블  │ 선택 골동품 / 관련 작업 ▾ │
│ 실제 결과 요약           │ 원본 유형 ≠ 내부 분류      │
└─────────────────────────┴──────────────────────────┘
[골동품 뷰어 — READ ONLY]
┌─────────────────────────┬──────────────────────────┐
│ 이미지 / ID / Source     │ [기본 조사] [아이템 사용] │
│ 실제 아이템 선택          │ 조건 / 대상 / 특수 상태    │
├─────────────────────────┴──────────────────────────┤
│ 결과 분기 | 원본 가중치 | 검증 확률 | 조건 | 참조      │
│ 전리품/효과/기벽·질병 | 조사/아이템 대사 | 근거        │
│ Raw / Related / LOC / Compare                      │
└────────────────────────────────────────────────────┘
```
결과 선택·효과 적용·Loot 내부·조건부 확률은 서로 다른 단계. 실제 분모·배타성·조건·적용 의미가 검증되기 전 원본 가중치만 표시, 확률/기대 보상 추정 금지. 필터 결과도 확인된 참조만 포함, 미확인 따로.

### 도감·스킨·설정 공통 템플릿
```text
[도감]   관계 유형/방향 | 참조 목록 | 그래프/조건/근거
[스킨]   ResourceRef 목록 | 원본/변경 미리보기 | 경로/지원/검증
[설정]   Workspace / revision | Form/Table/Reference/Raw
         변경 미리보기 | 영향받는 참조 | Validation | 명시 저장
```
공용 데이터 정의 편집은 도감 설정, 전문 참조 변경은 전문 설정. 동일 모드 존재만으로 관계/소유 단정 금지. 스킨 런타임·팔레트·병합·등록 형식은 실제 검증 후 지원, 미리보기와 게임 인식 분리.

## 4. 편집 책임
| 작업 | 담당 |
|---|---|
| 몬스터 고유 정의·AI·고유 스킬 | 몬스터 설정 |
| 몬스터 소유 드롭/전투 보상 | 몬스터 설정 + 공유 영향 |
| 골동품 조사/아이템 결과·보상 | 골동품 설정 + 공유 영향 |
| 출현/Encounter/Formation | 던전 구성; Encounter 고유 보상 던전 설정 |
| 공용 Effect/Buff/Skill 등 | 도감 설정; 전문 설정 참조 선택 |
| 번역 문자열 | 자원 관리자 > 번역 및 폰트 / 동일 LocalizationService |
| 전문 스킨 | 각 스킨; 공용 이미지 정의 도감 설정 및 자원 관리자 준비 |
| 공용 Loot 전용 편집/신규 공용 테이블 생성 상세 | 보류 |
| 문서 출력 | A18 |
| 게임 수정/검증/패키지 | A13/A14/A17 별도 명시 승인 |
공통 제작/복사/템플릿/Import 및 수동 Batch는 CL-03 지원 범위 내 재사용. 소유권 불명·미확인 필수 규칙은 의미 변경/출력 제한. 원본 4종 및 Save RO. 신규 공용 Loot 전용 생성·편집기는 보류. 동일 공용 ID 변경 전 영향 표시, 선택 콘텐츠만 변경할 경우 검증된 신규 ID 복사 후 전문 참조 변경. 저장·검증·Export 분리.
```text
정확한 owner/지원 확인 → Workspace copy + expected revision
→ 변경 diff·영향·권리·unknown 보존 → 명시 적용/저장
→ A14 revision/의존성 재검증 → A16 저장본 통합 → A17 명시 최종 출력
실패: 이전 정상본 보호; 안전 초안 저장과 Export 차단 구분
```

## 5. 데이터 및 서비스 계약
기존 RecordRef/DataRecord/SourceRef/FileRef/RelationRef/Evidence/ResourceRef/WorkspaceRef/ChangePreview/ValidationReport/ReportDataset 재사용. UI logical projection 이름은 제안이며 실제 파일 schema 아님.
| Projection | 필드 묶음 |
|---|---|
| MonsterProjection | identity/name/LOC/source/difficulty/group evidence; stats/resistances/size/occupancy; skill launch/target/conditions; AI actions/conditions/weight/order; special action/phase/ref; Encounter/Spawn/Formation refs; Loot owner/condition/item/quantity/raw weight; resources/dialogue/relations |
| CurioProjection | identity/name/LOC/source/type/viewer category/region; interaction mode/item/conditions/target; result branch/effect/loot/quirk/disease; raw weight + verified probability/denominator/condition/evidence; dialogue occurrence/fallback; resource and reverse references |
정확 Source/ref/revision/evidence, 실제 값과 미확인·누락·미지원 분리. 원본 token/span 보존. A09 route resolve만; A12 자원 조회, A13 변경, A14 검증, A16 통합, A17/A18 출력 경계 유지. 신규 서비스/간선/DB/API 확정 없음.

## 6. 추적·검증·인계
- 12개 기존 ID 모두 화면 연결, 38개 화면별 시험 설계 후보. 9개 승인 NM 방향(몬스터5/골동품4) 원문 재사용; 실제 route id 및 실행 미검증. DP2-02 기존 AC/TV 후보 유지; 정식 신규 번호 0.
- CUR-008/009 공동 출력 요구사항, EXP-CUR-001~014 및 EXP-MON-001 DP2-08. 공략형 몬스터 기본 2페이지(기본/스탯/스킬; AI/출현/특수/보상) 자동 확장; 골동품 지역 제목/페이지·기본 2카드/페이지·홀수/긴 카드 분할. 기존 PPT 제공 기록 유지; 실물 정밀 renderer 검증 별도. 공략/상세/비교/검증형, PPTX/XLSX/DOCX/TXT, 페이지형에만 물리 페이지, 동일 source/revision, 직접 Viewer A18 출력 및 Report 공유. 패키지 A17 별도.
- DP2-05: 던전/Encounter/Formation/출현 및 고유 보상 담당. DP2-06: 공용 정의/QUIRK-001~006 및 공용 스킨/관계. DP2-07: 자원 관리자·번역/폰트·모드 생성. DP2-08: 문서 출력. DP2-09: 실제 parser/resource/AI/weight/roundtrip/쓰기/패키지 검증 계약. 
- DP2-02 역사·정식 추적 OPEN, DP2-03 물리 배치 검토 OPEN. 이 설계는 사용자 검토 전 상세 초안이고 시험 NOT_RUN. 후속 DP2-05 독립 착수 가능.
