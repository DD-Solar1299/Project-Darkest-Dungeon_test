# DP2-05 — 던전·마을 상세 설계 v0.1
2026-12-07 KST | DOMAIN_DESIGN_DRAFT_COMPLETE / USER_REVIEW / TECHNICAL_VERIFY_OPEN

## 1. 기준과 범위
[상세 계약 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8b2294260e99b4dcf7e2d35add5487c1b8055a0c/docs/architecture/DP2-05-DUN-HAM-SCREEN-DATA-TRACE_v0.1.json) · [DP2-03 공통 계약](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/15d0c20756e7d53b9d5a586ef1a88d852539ab9a/docs/architecture/DP2-03-SCREEN-NAV-ERR-MIGRATION-CONTRACT_v0.1.json) · [DP2-04 인계](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/dc09d09302396e8c222131148a0b82cfc631ac92/docs/architecture/DP2-04-MON-CUR-SCREEN-DATA-TRACE_v0.1.json).
Notion 던전/마을 공통 및 12개 소분류, REQ-WORLD-001, RESP, CL-03, EXP-DUN/HAM, HD-001/004 원문 대조. 12화면 ×16 =192, M96/O90/E6/N0, 승인 분류 변경0. REQ-WORLD-001 네 그룹의 16개 기존 ID 유지, 개별 원문 의미 미확인. DUN/HAM G/C/AC 후보는 기존 그룹 보존, 정식 신규 번호 발급 없음. QUIRK-002, HD-001/004 연결은 기존 주체/소유권 보존. 47개 시험 설계 후보, 실제 실행0. NAV10 방향. UI 배치/DTO/구체 동작은 Plan 검토안, 게임 스키마/규칙/실제 Route ID/지원 범위 확정 아님. V1 동결/main·제품 변경 없음.

## 2. 화면별 상세 계약
| 화면 | 승인 범위 | 입력 | 출력 |
|---|---|---|---|
| [던전 목록](https://app.notion.com/p/42dc68f5db4c81e5ba01d79e154e7347) | 목록·카드·테이블 및 콘텐츠 수·조건별 필터 | Source scope, query/filter/sort/view, index revision, selected DungeonRef | Page of Dungeon projection; typed counts with scope/coverage, exact selection |
| [던전 뷰어](https://app.notion.com/p/42dc68f5db4c8116a16ff7dca7826ed1) | 방·복도·고정 구조와 출현 규칙 시각화, 퀘스트·해금 조회 | exact DungeonRef/InteriorRef/QuestRef, source/revision | definition and topology/constraint projection, quest/reward refs, support/evidence |
| [던전 구성](https://app.notion.com/p/42dc68f5db4c816ab603d26ab71628a0) | Encounter·Mash·Battle·몬스터·골동품·보스 구성 조회 및 검증된 편집 | exact owner refs, WorkspaceRef/revision, selected layout element/formation, change intent | layout projection, ChangePreview/affected refs, ValidationReport, saved revision |
| [던전 도감](https://app.notion.com/p/42dc68f5db4c813793f0f8b157831156) | V2 공통 관계 조회 | DungeonRef/InteriorRef, relation type/direction, revision | RelationRef list/graph with file evidence and target support |
| [던전 스킨](https://app.notion.com/p/42dc68f5db4c810ba369caab60fb97d1) | 환경 이미지 조회·비교·검증된 편집, animation/FX 기술 검증 | DungeonRef, exact ResourceRef, WorkspaceRef/revision for edit | manifest/preview/compare, ChangePreview, ValidationReport |
| [던전 설정](https://app.notion.com/p/42dc68f5db4c81b5be1fe09ee898ace5) | 목표·조건·보상·해금·Quest Window 검증 편집, 기존 형식 신규 제작 목표 | owner ref, WorkspaceRef, expected revision, supported field intent | ChangePreview/impact, saved revision, ValidationReport |
| [마을 모습](https://app.notion.com/p/42dc68f5db4c8127af34d745422412a1) | 게임 형태 마을 시각화·건물 선택·확대·비교 | HamletRef/source/revision, scene view transform, optional Building/FacilityRef, optional verified SaveSnapshot | scene projection + exact selection + definition comparison; Save overlay only with evidence |
| [마을 뷰어](https://app.notion.com/p/42dc68f5db4c8104ae69cb26c64532d7) | 건물·시설·강화·District·Estate·Town Event 상세 조회 | Hamlet/Building/Facility/Event exact ref + revision; optional verified SaveSnapshot | definition projection, upgrade/event/reward evidence, separate campaign state |
| [마을 구성](https://app.notion.com/p/42dc68f5db4c81649470f8bbf62e6e54) | 건물 배치·시설·이벤트·FX 연결 조회 및 검증 편집 | owner Hamlet/Building ref + WorkspaceRef/revision + layout change intent | scene layout projection, ChangePreview, validation, saved revision |
| [마을 도감](https://app.notion.com/p/42dc68f5db4c81cfa72ec205cb51020b) | 일반·대기·상태·기벽·시설·이벤트 대사 및 발동 조건/관계 조회 | Hamlet or Facility/Event exact ref, relation/dialogue filters, revision | Dialogue and RelationRef projections + evidence |
| [마을 스킨](https://app.notion.com/p/42dc68f5db4c8145b157d130ebb5d930) | 배경·건물·시설·이벤트 이미지 비교·검증 편집, animation/FX 검증 | Hamlet/Facility ref, exact ResourceRef, WorkspaceRef/revision for edit | manifest/preview/diff, ChangePreview, ValidationReport |
| [마을 설정](https://app.notion.com/p/42dc68f5db4c817c90d4db257994e323) | 시설·강화·비용·해금·이벤트 조건 및 효과 참조 검증 편집, 기존 형식 신규 건물/District/이벤트 목표 | owner ref, WorkspaceRef, expected revision, supported field intent | ChangePreview, impact, saved revision, ValidationReport |

### 던전 목록 — LIST
- 표시 및 조작: 검색·정렬·출처/DLC/난이도/해금 정의 필터; 카드/표 동일 projection; 이름·ID·LOC·Source; 몬스터/골동품/보스/퀘스트 개수, 집계 범위/근거·미확인 구분; 선택 상세·비교·관련 작업
- 서비스/행동: 조회·비교·5 NAV 방향·A18, 쓰기 없음
- 기존 그룹 참조: DUN-001~004 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 동일 ID 다른 Source → 독립 표시, 정확 선택; 일부 출현 참조 누락 및 집계 → 확인 수/부분/미확인 구분, 누락을 0으로 치환 금지; 해금 조건과 Save 상태 → 기본 정의와 확인된 캠페인 상태 별도; 선택 관련 작업과 Back → 5 방향 정확 context, 이전 필터·선택 복원.
- 기술 게이트: 실제 던전 식별·참조·개수/분모 및 Save 별도. NOT_RUN.

### 던전 뷰어 — DETAIL
- 표시 및 조작: 이미지·기본 정의·Region/Unlock/Quest/Quest Window; 고정 방/복도/Interior와 확인된 랜덤 생성 규칙 분리; Monster/Boss/Curio/Encounter/Mash/Battle/Loot/Dialogue 참조; Raw/Source/Evidence/Compare·LOC; Save는 별도 읽기 projection
- 서비스/행동: 노드 선택/정확 관계 이동·담당 설정 handoff·A18; 생성 예측 없음
- 기존 그룹 참조: DUN-001~004, INT-001~003 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 고정 구조와 랜덤 규칙만 존재하는 던전 → 고정 연결만 지도, 랜덤은 조건/규칙표, 실제 생성 지도 단정 금지; Quest Window·해금/목표/보상 → 원문 조건 및 단위·참조 일치; Encounter·Monster/Curio 참조 모호 → 후보/누락 표시, 임의 연결 금지; 선택 노드와 Raw/출력 → 동일 ref/revision/evidence 유지.
- 기술 게이트: 방·복도/Interior/Quest/출현 규칙 실제 파일·엔진. NOT_RUN.

### 던전 구성 — LAYOUT
- 표시 및 조작: 구성 트리 Region/Quest/Interior/Encounter; 확인된 방·복도 연결/Formation 슬롯·점유, 배치·조합·출현/조건·원본 가중치; Monster/Curio/Boss exact 참조 선택; Encounter 고유 보상 구성/테이블 참조와 던전 설정 동일 레코드; 복사/비교·검증된 배치 편집 후보
- 서비스/행동: A13 Workspace edit; A14 validate; visual layout shared; A16/A17 handoff; own Monster/Curio definition routed out
- 기존 그룹 참조: DUN-001~004, INT-001~003 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 다중 슬롯·크기/점유 및 미지원 규칙 → 검증된 점유만 편집, 겹침/범위 불명은 보류; Encounter/Mash/Battle 및 보스 참조 → 선택 정확 ref·근거, 참조 실패 표시; 몬스터/골동품 정의 수정 요청 → 출현만 던전 편집, 자체 정의 해당 설정 이동; Encounter 보상과 설정 화면 전환 → 동일 Workspace ref/revision/초안 보호, 공유 영향 미리보기; 복사/배치 수정 중 stale 또는 실패 → 원본과 이전 정상본 보존, 필수 오류 출력 차단.
- 기술 게이트: 실제 배치/슬롯/참조/가중치/등록·roundtrip. NOT_RUN.

### 던전 도감 — RELATION
- 표시 및 조작: 관계 목록·그래프·기본 발동 흐름; Monster/Boss/Curio/Quest/Quirk/Trinket/Disease/Item/Provision/Loot/Effect/Buff/Dialogue/Hero는 실제 근거 있을 때; 정·역·교차 모드·Raw/LOC/Source
- 서비스/행동: 공통 RelationService 조회, exact NAV/Back·A18, 담당 편집 handoff
- 기존 그룹 참조: DUN-001~004, INT-001~003 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 실제 Dungeon→Encounter→Monster chain → edge별 근거·출처·누락 보존; 동일 모드 존재만 하는 Hero/Quirk → 관계 생성 금지; 미지원 또는 삭제 참조 → 이유 및 정확 복귀.
- 기술 게이트: 실제 참조 해석/역참조. NOT_RUN.

### 던전 스킨 — MEDIA
- 표시 및 조작: 대표 이미지/방·복도·전투 배경·벽/바닥/장식·문/장애물·선택 화면 리소스(확인 형식만); 원본/변경 이미지 비교, 출처/경로/참조/누락·권리; 사운드 도감 연계; 개체 스킨 각 전문 화면; 병합/FX 재생 검증 별도
- 서비스/행동: A12 resource, A13 supported replacement, A14 validation, runtime release; rights gate
- 기존 그룹 참조: DUN-001~004 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 동명 방/복도 리소스 다른 Source → 정확 ref 및 누락 분리; 몬스터·골동품 개체 스킨 요청 → 담당 전문 스킨으로 연결, 환경 스킨과 분리; 미지원 animation/FX/병합 및 저장 실패 → 사유, 원본·정상본 보호, 미리보기≠게임 인식.
- 기술 게이트: 실제 환경 리소스 등록·runtime·rights. NOT_RUN.

### 던전 설정 — EDIT
- 표시 및 조작: Workspace 명시 진입; Region/Unlock/Quest/Quest Window/Interior/Encounter/Spawn/Loot/특수 조건/LOC/Resource 참조; 던전·퀘스트 완료 및 Encounter 자체 보상 테이블/ref·아이템·수량·조건·가중치, 공유 영향; Form/Table/Reference/지원 Raw, diff/검증; 기존 형식 신규/복사/템플릿/Import/수동 Batch
- 서비스/행동: A13/A14/A16/A17; 동일 구성 레코드; 공용 정의 도감, LOC 자원 관리자
- 기존 그룹 참조: DUN-001~004, INT-001~003 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 퀘스트/해금 속성 중 하나 변경 → 나머지 및 unknown 보존; 공유 Loot 및 몬스터 소유 보상 변경 → 공유 영향·승인, 몬스터 자체는 담당 화면; 신규 던전 템플릿 필수 참조 미확인 → 안전 초안과 게임 등록 성공 분리, 출력 차단; stale/저장 실패 → 정상본 보호, SAVE_BLOCK/EXPORT_BLOCK 분리.
- 기술 게이트: 스키마·등록·보상·조건·roundtrip·쓰기/패키지. NOT_RUN.

### 마을 모습 — SCENE
- 표시 및 조작: 배경/건물/오브젝트 실제 좌표/표시 순서·리소스 근거; hover 건물 요약·클릭 선택/상세; 확대·축소/이동; 출처별 추가·변경 비교; 전체 영역 또는 시설 선택 scope 명시; 관련 작업 메뉴; Save 해금/강화 별도
- 서비스/행동: 조회/zoom/pan/선택·5 NAV 방향; 위치 편집 없음
- 기존 그룹 참조: HAM-001~006, BUILD-001~003 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 실제 좌표/리소스와 누락 건물 → 확인 좌표만 장면, 누락/미지원 별도 목록·안내; zoom/pan 후 시설 선택 → scene transform과 게임 좌표 분리, 정확 ref; 전체 영역/선택 시설 및 미지원 목적지 → 5 방향 지원 범위에 맞는 context, 임의 다른 시설 금지; 정의상 해금 vs Save 상태 → 실제 상태 미확인 표시, 기본 정의 변경 없음.
- 기술 게이트: 좌표/표시 순서/hit-test/FX/Save 실제 검증. NOT_RUN.

### 마을 뷰어 — DETAIL
- 표시 및 조작: 선택 전체/시설·기본 정보/이름/ID/Source; 건물·시설 기능/이용 조건, Upgrade 단계/Cost/Unlock, District 건설 조건·비용·효과, 확인 Estate 데이터; Town Event 조건·시점·원본 가중치·대상·효과·보상·기간·대사/리소스; Raw/Related/LOC/Compare; 건물 상세 내부 배치 후보
- 서비스/행동: 조회/비교/관련 이동·A18, 담당 설정 handoff
- 기존 그룹 참조: HAM-001~006, BUILD-001~003 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 시설 강화 단계/비용 및 누락 → 실제 단계·자원/수량·조건, unknown≠0; District/Estate 유형 또는 참조 미확인 → 독립 데이터 유형 추정 금지; 이벤트 조건·가중치·기간 → 정의와 실제 발생 구분, 확률/시점 추정 금지; Save 강화·자원·이벤트 → 프로필/시점/근거 별도, 미기록 보존.
- 기술 게이트: 시설/강화/이벤트/비용·Save 해석. NOT_RUN.

### 마을 구성 — LAYOUT
- 표시 및 조작: 시각 배치 canvas/객체 트리; 선택 건물 위치/크기/표시 순서/클릭 영역 후보; Drag&Drop·좌표 입력·기준 revision 초기화 후보; 건물/시설/강화/District/Event/FX/자원 참조; 원본/모드/Workspace 비교; 마을 설정 동일 레코드; 도감 인벤토리와 공통 배치 컴포넌트
- 서비스/행동: A13/A14, common layout UI only; A16/A17, no unverified serialization
- 기존 그룹 참조: HAM-001~006, BUILD-001~003 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 화면 확대 상태에서 좌표 변경 → view transform은 게임 좌표에 영향을 주지 않음; 크기/표시 순서/클릭 영역 미검증 → 근거 없는 충돌/배치 허용 판정 금지; 시설/이벤트/FX 연결 변경 → 정확 참조 및 owner, 공용/전문 리소스 분리; 마을 설정 전환/취소/stale → 동일 Workspace 및 기존 작업 보호, 자동 저장/폐기 금지; 도감 인벤토리 컴포넌트 재사용 → 도메인 별 스키마·논리 수용량 검증, 마을 값과 혼용 금지.
- 기술 게이트: 좌표/좌표계/표시 순서/hit-test/등록·도메인 규칙. NOT_RUN.

### 마을 도감 — RELATION
- 표시 및 조작: 상황별 대사 분류, 기본 이름/LOC·occurrence·fallback; 제한·강제 이용·특별 행동 조건; Hero/Quirk/Disease/Building/District/Event/Item/Resource/Trinket/Effect/Buff/Dialogue/FX 실제 관계, 정·역·교차 모드 목록/그래프/흐름; 영웅 도감은 영웅 중심, 마을 도감은 상황 중심
- 서비스/행동: 공통 Localization/RelationService, exact route·A18, 번역/정의는 담당 편집
- 기존 그룹 참조: HAM-001~006, BUILD-001~003, QUIRK-002, HD-001, HD-004 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 일반·대기·상태·기벽·시설·이벤트 대사 → 확인된 분류·occurrence 보존, 대기 대사 누락 검사; 기벽→시설 강제/제한 조건 → QUIRK-002 역조회와 마을 중심 분리, 실제 조건 근거; 영웅 전용 이벤트·건물과 대사 → HD-001/004 동일 원본 참조, 독립 권위 저장소 없음; LOC 누락/동일 ID 다른 Source → 정확 참조 및 fallback, 자동 번역/관계 추정 금지.
- 기술 게이트: 대사 발동·LOC2·참조 실제 검증. NOT_RUN.

### 마을 스킨 — MEDIA
- 표시 및 조작: 마을 배경/건물 외부·내부/시설 아이콘/이벤트 이미지/환경 오브젝트/강화별 외형 후보; FX Object/Hover/Click FX 참조와 지원 미리보기; 원본/변경 비교·경로/출처/누락/권리; 리소스 자체와 배치·발동 조건 분리; 병합/재생 검증 후
- 서비스/행동: A12 read, A13 supported resource replacement, A14; runtime/rights
- 기존 그룹 참조: HAM-001~006, BUILD-001~003 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 강화별 이미지/동명 리소스 → 확인 ref 및 버전만 연결; Hover/Click FX 형식 미확인 → 참조와 재생 지원 별도, 임의 지원 금지; FX 조건/배치 변경 요청 및 저장 실패 → 구성/설정 담당, 원본·정상본 보호.
- 기술 게이트: 리소스 구조·FX/runtime/rights. NOT_RUN.

### 마을 설정 — EDIT
- 표시 및 조작: Workspace 명시 진입; Hamlet/Estate/Building/Facility/District/Upgrade/Unlock/Town Event; 이용 조건·자원 비용·효과·Quirk/Hero/Dialogue/FX 참조; 마을 이벤트/시설 보상 table/ref·아이템·수량·조건·공유 영향; Form/Table/Reference/지원 Raw·diff/검증; 기존 형식 신규/복사/템플릿/Import/수동 Batch
- 서비스/행동: A13/A14/A16/A17; 배치 구성과 동일 레코드, 공용 정의 도감·번역 자원 관리자
- 기존 그룹 참조: HAM-001~006, BUILD-001~003 (기존 그룹만, 개별 leaf 확정 아님).
- 시험 후보: 강화/비용/해금 하나 수정 → 다른 필드 및 unknown 보존; 이벤트/시설 공유 보상 수정 → 영향 표시·승인·정확 참조; 신규 건물/District/Event 등록 불명 → 안전 초안, 필수 게임 등록 미검증 출력 제한; stale/저장 실패·Save 변경 요청 → 정상본 보호, Save RO, 저장/출력 차단 분리.
- 기술 게이트: 시설/이벤트/등록/비용·보상·roundtrip/쓰기·패키지. NOT_RUN.


## 3. 대표 와이어프레임
### 던전 목록 / 뷰어
```text
[검색 / Source / 지역 / 난이도 / 해금 조건 / 카드·표]
┌─────────────────────────┬──────────────────────────┐
│ 던전 목록/카드           │ 선택 던전 [관련 작업 ▾]  │
│ 이름/ID/출처             │ 몬스터/골동품/보스/퀘스트 │
│ 확인된 콘텐츠 수         │ 집계 범위·근거·미확인     │
└─────────────────────────┴──────────────────────────┘
[던전 뷰어 — READ ONLY]
┌─────────────────────────┬──────────────────────────┐
│ 구조 보기               │ 선택 방/복도/Interior    │
│ 고정 구조 / 생성 규칙   │ Encounter/Mash/Battle    │
│ [방]──[복도]──[방]       │ 출현 조건·가중치·참조     │
├─────────────────────────┴──────────────────────────┤
│ Quest / Quest Window / Unlock / Boss / 보상          │
│ Raw / Related / LOC / Source / Compare               │
└────────────────────────────────────────────────────┘
```
위 연결은 예시 도식이며 실게임 지도 아님. 고정 연결만 시각화, 무작위 생성 규칙은 조건/규칙표로 표시, 실제 생성 예측 V3. Save 진행은 별도 검증된 캠페인 projection.

### 던전 구성 (편집)
```text
[Workspace / revision / 선택 Region·Quest·Interior]
┌─────────────┬────────────────────┬─────────────────┐
│ 구성 트리   │ 시각 배치           │ 속성 / 참조      │
│ Encounter   │ [4][3][2][1]        │ 선택 슬롯·점유   │
│ Mash/Battle │ 확인된 배치/연결    │ 조건·원본 weight │
│ Boss/Curio  │ 변경 미리보기       │ Encounter 보상   │
└─────────────┴────────────────────┴─────────────────┘
[변경 비교 / 영향 범위 / Validation / 명시 저장]
```
슬롯 수·점유·배치 제약은 예시가 아니라 실제 규칙 검증 후 활성화. 몬스터/골동품 개체 정의는 해당 전문 설정. Encounter 고유 보상 구성/참조는 던전 구성·설정 동일 Workspace 레코드. 상세 보상 규칙은 던전 설정.

### 마을 모습 / 마을 뷰어
```text
[Source / 원본·변경 비교 / 전체 영역·선택 시설]
┌─────────────────────────────┬─────────────────────┐
│ 마을 배경 및 시설 scene      │ 선택 시설 카드       │
│ [건물 A]      [건물 B]       │ 이름·기능·출처       │
│      [시설 C]               │ [관련 작업 ▾]        │
│ zoom / pan (view only)      │ 해금 정의 / Save 별도 │
└─────────────────────────────┴─────────────────────┘
[마을 뷰어 — READ ONLY]
│ 건물/시설 │ 강화·비용·해금 │ District/Estate │ Town Event │
│ 조건·대상·효과·기간·보상·대사·FX·참조·근거                 │
```
실제 마을 이미지/건물 좌표/클릭 영역/표시 순서는 미검증. 위 배치는 예시, 좌표가 확인되지 않으면 목록 및 지원 사유로 대체.

### 마을 구성 (편집)
```text
[Workspace / revision / 원본·변경 비교]
┌─────────────┬────────────────────┬─────────────────┐
│ 객체 트리   │ 시각 배치 canvas    │ 선택 객체 속성   │
│ 건물/시설   │ [A] [B] [C]        │ 위치/크기/순서   │
│ 이벤트/FX   │ zoom/pan, 선택      │ 시설·FX 참조     │
└─────────────┴────────────────────┴─────────────────┘
[변경 비교 / 검증 / 명시 저장]
```
Drag&Drop/좌표 입력/초기화는 제안. view transform ≠ 게임 좌표. 마을·던전·인벤토리 공통 배치 UI 재사용, 각 도메인 schema/좌표계/슬롯/수용량/검증 별도.

## 4. 데이터 및 편집 책임
| 작업 | 담당 |
|---|---|
| 출현/방·복도/Encounter/Mash/Battle/Formation/조합 | 던전 구성 |
| Quest/Unlock/Quest Window/목표·상세 규칙·던전/퀘스트 완료 보상 | 던전 설정 |
| Encounter 고유 보상 구성 및 참조 | 던전 구성·설정 동일 Workspace 레코드; 상세 보상 규칙은 던전 설정 |
| 몬스터 자체 전투 보상/고유 정의 | 몬스터 설정 |
| 골동품 자체 조사·아이템 상호작용·보상 | 골동품 설정 |
| 마을 건물/시설 위치·크기·표시 순서·이벤트/FX 연결 | 마을 구성 |
| 시설/강화/비용/해금/이벤트 상세·시설/이벤트 보상 | 마을 설정 |
| 환경/건물 리소스 자체 | 해당 전문 스킨; 자원 관리자 준비; 공용 이미지 도감 설정 |
| 공용 Effect/Buff/Skill/기벽 등 | 도감 설정, 전문 설정 참조 변경 |
| 번역 문자열 | 자원 관리자 > 번역 및 폰트, 동일 LocalizationService |
| 공용 Loot 전용 편집 및 신규 공용 테이블 생성 상세 | 보류, 공유 변경 영향 표시 |
| Save | 읽기 전용 검증된 캠페인 projection |
| 출력 | A17 게임 패키지/A18 문서 분리 |
| 논리 projection 제안 | 필드 묶음 |
|---|---|
| DungeonProjection | identity/LOC/source/region/difficulty; unlock/quest window/objectives/conditions; fixed topology vs generation rules; Interior/Encounter/Mash/Battle/Formation/Monster/Curio/Boss refs; weight/raw condition/verified probability only; quest/Encounter-owned rewards and loot refs; resources/dialogue/relations; typed counts/scope/coverage |
| HamletProjection | identity/LOC/source; scene/background/Building/Facility refs with verified position/size/order/hit region; upgrade/cost/unlock/effect; District/Estate confirmed data; Town Event condition/target/time/weight/duration/reward; dialogue context/occurrence; resource/FX refs and relationship evidence |
| LayoutProjection | exact owner and element refs, original coordinate values/unit/frame if verified; view transform independent of persisted layout; domain-specific constraints/support and edit capability; selected element and change preview with revision/affected refs; validation status and unknown fields preserved |
기존 RecordRef/SourceRef/FileRef/Evidence/RelationRef/ResourceRef/WorkspaceRef/ChangePreview/ValidationReport/ReportDataset/SaveSnapshot 재사용. 새로운 권위 저장소/서비스/간선 없음. A13 단일 쓰기, A14 검증, A16 저장본 통합, A17 명시 최종 출력. A18 문서 독립. 원본 4종 및 Save RO, 안전 초안과 SAVE_BLOCK/EXPORT_BLOCK 분리. CL-03 지원된 신규/복사/템플릿/Import/수동 Batch만, 자동 밸런스 V3, 신규 경제·시스템 V4.
공유 보상 변경 전 영향 범위 표시. 가중치와 확률 구분. 실제 조건/분모/배타성 미확인 시 원본값만 표시. 화면 겹침이 게임 충돌과 같다고 단정 금지.

## 5. 추적·검증·인계
| 그룹 | 기존 원문 기능 | 화면 연결 |
|---|---|---|
| DUN-001~004 | 던전 이름/ID/Localization/Source·Unlock 조건·Interior 이동·Quest Window 설정 표시 | 던전 목록, 던전 뷰어, 던전 구성, 던전 도감, 던전 스킨, 던전 설정 |
| INT-001~003 | 내부 데이터·Encounter·Monster Spawn Table·Monster Viewer 이동 | 던전 뷰어, 던전 구성, 던전 도감, 던전 설정 |
| HAM-001~006 | 기본 설정·Localization·일반/상태 대사·Quirk 관련 대사·Hero 대기 대사·FX Object·Building 이동 | 마을 모습, 마을 뷰어, 마을 구성, 마을 도감, 마을 스킨, 마을 설정 |
| BUILD-001~003 | Building 이름/ID/Source·관련 Quirk 상호작용·관련 Dialogue | 마을 모습, 마을 뷰어, 마을 구성, 마을 도감, 마을 스킨, 마을 설정 |
16개 역사 ID의 그룹 근거 유지; 개별 정식 의미/AC/TV 미해결. 47개 화면별 fixture 후보. 기존 AC/TV 공통 계약 재사용, 해당 분야 개별 시험 기준은 DP2-09/10과 검토. NAV NM-047/092~095 및 NM-053/096~099의 선택/Source/revision/Back 보호; 마을 전체·시설 범위 구분. 제품 시험 NOT_RUN.
- DP2-06: 도감 인벤토리 공통 배치, QUIRK-002 및 공용 정의·참조 편집.
- DP2-07: Resource/LOC/제작 연계. 전문 스킨의 실제 포맷·권리 미확인 유지.
- DP2-08: EXP-DUN-001 및 EXP-HAM-001 공략형 기본 각 3페이지(던전 기본/구조, 출현 구성, 퀘스트/보상; 마을 전체/시설, 강화/비용, District/Estate/Event), 자동 확장·마을 개별 시설, 공략/상세/비교/검증형 PPTX/XLSX/DOCX/TXT, 페이지형에만 페이지 적용, A18 직접 출력. Save는 사용자 보유 복사본 기반 RO 및 검증 후 지원, 자동 수집/감시 제외.
- DP2-09: parser/identity, layout/slot/좌표/FX, 조건·보상, Save, write/package/rights 기술 검증. 일곱 위험 및 RIGHTS OPEN.
- DP2-02 정식 전수 추적, DP2-03~05 물리 UI 사용자 검토와 실제 지원/스키마/시험 OPEN. DP2-06 독립 착수 가능.
