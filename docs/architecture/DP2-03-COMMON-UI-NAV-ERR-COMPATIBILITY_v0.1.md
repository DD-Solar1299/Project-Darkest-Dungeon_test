# DP2-03 — V2 공통 UI/UX·NAV·ERR·호환 상세 설계 v0.1
2026-12-07 KST | CONTRACT_DRAFT_COMPLETE / USER_REVIEW / DOMAIN_SUPPORT_AND_VERIFY_OPEN

## 1. 근거 및 변경 경계
- [G13 승인 행렬](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/604eb8808d76e4a5e6876a490daf22fe5099696b/docs/architecture/MP-09-G13-SCREEN-APPLICABILITY-APPROVED_v0.3.json), [NAV/ERR 재사용](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e2c0f656be0bb4cc07db3c927bdb022ce4526c6d/docs/architecture/MP-09-V2-NAV-ERR-AC-REUSE-REVIEW_v0.2.json), [DP2-02](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/390a46c153a23baa9e8be3453042ddc0fed48e93/docs/architecture/DP2-02-REQ-AC-TV-TRACE_v0.1.json).
- [상세 JSON 계약](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/15d0c20756e7d53b9d5a586ef1a88d852539ab9a/docs/architecture/DP2-03-SCREEN-NAV-ERR-MIGRATION-CONTRACT_v0.1.json). 49 화면 × 16 기능 =784: M397/O342/N17/E28/U0. 분류 변경 0, M/E 배치 누락 0. O 208 물리 노출 제안 / 134 도메인 상세 검토 유보. O 유보는 기능 삭제가 아님. M도 기존 지원 범위 내 적용, 별도 컨트롤 강제 아님.
- [UI-MASTER](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1), [PLAN-05-09](https://app.notion.com/p/42dc68f5db4c817fb630e77269f74003), [PLAN-05-04](https://app.notion.com/p/42dc68f5db4c8157beb0cde4c3ed1f7a), [PLAN-04-06](https://app.notion.com/p/42cc68f5db4c8135a13bdb214eefc8a8), [CL-06](https://app.notion.com/p/42dc68f5db4c81968fb5f738ad1b320a), [RES R003~005](https://app.notion.com/p/42ec68f5db4c81fd8f4ad90fe4165673), [ERR R001](https://app.notion.com/p/42ec68f5db4c810191e2e6e29434aa86).
- 모든 물리 배치·구체 타입·시그니처는 Plan 검토안. 실제 도메인 데이터/Route ID/스키마/지원 상태 미검증. Figma 사용 없이 텍스트 와이어프레임 제공. 기존 우선순위/ID/승인 범위 및 V1 불변.

## 2. AppShell wireframe
논리 구조 (PLAN-05 기존 치수 후보 Toolbar56/Status36/Sidebar240·56 참고, 신규 픽셀 확정 아님).
```text
┌─────────────────────────────────────────────────────────────────────────┐
│ [Logo/Home]  현재 메뉴 경로   [통합검색] [언어] [☆] [설정] [종료]        │
├──────────────────┬──────────────────────────────────────────────────────┤
│ [≡]              │ 화면 제목 / Source / READ ONLY 또는 EDITABLE          │
│ 데이터 파일   ▸  │ [검색] [정렬] [필터] [보기]   선택 문맥별 작업          │
│ 즐겨찾기         ├─────────────────────┬────────────────────────────────┤
│ 영웅          ▾  │ 목록 / 카드 / 장면  │ 선택 상세 또는 작업 패널        │
│ 몬스터        ▾  │                     │ 정확 RecordRef / 출처 / 상태  │
│ 골동품        ▸  │                     │ [관련 작업 ▾]                   │
│ 던전          ▸  │                     │ 상세 | Raw | Related | LOC     │
│ 마을          ▸  │                     │ Compare / Validation (해당 시) │
│ 도감          ▸  │                     │                                │
│ 도구          ▸  │                     │                                │
├──────────────────┴─────────────────────┴────────────────────────────────┤
│ 버전 | Source 선택/경로 | Records | Workspace/Task | 오류 n | 돌아가기   │
└─────────────────────────────────────────────────────────────────────────┘
```
Toolbar, Sidebar, StatusBar 고정. 사이드바 전체 단일 스크롤. 다중 고정과 임시 Hover 독립, 활성 메뉴 독립. 좁은 폭 자동 아이콘 모드, 수동 설정 보존; 재확장 시 기존 고정 복원. 포커스·키보드 접근, 사용자 단축키 기본 미지정, 충돌 경고. 최소화 시 미디어/리소스 소비 동작 정지, 백그라운드 작업 상태는 기존 Task 계약에 따라 보호; 앱 종료 dirty 확인. 기존 계획의 수치들은 검증 후보이며 UI font scale, DPI, 창 너비를 별개로 시험.
- MainContent: list/detail split 또는 작업 전체 폭, 좁을 때 detail 단독/목록 복귀. 선택/검색/필터/스크롤을 보존. 실제 차트, 장면, 전문 입력 레이아웃은 DP2-04~08.
- 공통 검색 엔진 재사용, 전역 Source 범위 vs 화면 필터 분리. 정렬 안정화·revision cursor 재조회. Pin/Favorite/Sidebar 고정 분리. 프로그램 표시 언어 변경 시 라벨 갱신, Route/ID 불변.
- 모든 component intent → 기존 Controller/Service → Result/TaskEvent. UI 직접 원본 읽기·쓰기/파일 경로 조작 금지. Permission READ ONLY/EDITABLE, 데이터 상태, verification, dirty/operation을 독립 축으로 표시.
- 16 기능 공통 컴포넌트, 위치, 인터랙션, AC/TV 후보는 JSON components 및 784 cells 참조.

## 3. 화면 레이아웃 구성
| 프로필 | 기본 영역 | 상세/작업 영역 | 편집 경계 |
|---|---|---|---|
| source (SOURCE) | 출처 목록 | 출처·경로·검사 상세 | 원본 RO; 검증된 Workspace 복사만 |
| workspace (WORK) | Workspace 목록 | revision/변경 이력·복구/검증 | 명시 저장/복구/검증된 Workspace |
| package (OUTPUT) | 패키지 구성 목록 | 최종 검증·출력 미리보기 | 오류 대상 담당 설정 handoff only |
| list (LIST) | 검색/필터·목록·카드 | 선택 요약 및 전문 화면 이동 | 선택 대상 담당 설정 handoff |
| viewer (DETAIL) | 선택 레코드·기본 상세 | Raw/Related/LOC 및 시각화 | 선택 정확 ref 담당 설정 handoff |
| virtual (VIRTUAL) | 가상 구성 입력 | 결과·원본 비교 | 가상 Build 변경만; 실제 설정은 별도 |
| codex (RELATION) | 목록·관계 | 근거·대사/효과·Raw | 읽기 전용; 담당 설정 handoff |
| skin (MEDIA) | 리소스/팔레트 선택·미리보기 | 파일/경로/지원·검증 | 지원되는 전문 Workspace 작업만; 권리/runtime gate |
| editor (EDIT) | Form/Table/Reference 또는 지원 Raw | 변경 비교·검증 | 전문/공용 소유 정의만 Workspace, 미지원 사유 |
| encounter (RELATION) | 출현 테이블 목록 | 구성/근거·던전 참조 | 던전 구성 담당, 몬스터 자체 배치 편집 아님 |
| layout (LAYOUT) | 장면/배치 편집 및 선택 | 속성·원본 비교·검증 | 승인된 던전/마을 배치 Workspace만 |
| hamlet (SCENE) | 마을 장면·시설 선택 | 선택 시설/전체 영역 요약 | 마을 구성/설정 담당 handoff |
| raw (RAW) | 유형별 원본 목록 | 원문·출처·참조 및 지원 미리보기 | 담당 설정 handoff; 원본 RO; Loot 전용 편집 보류 |
| mm (WORK) | 설치 모드·프로필·내부 순서 | 충돌 후보/근거·검증 | 내부 계획/설정만; 공식 적용 별도 안전 승인 |
| mc (WORK) | 제작 작업 목록·구성/병합 | 통합 검증·Scene Composer·제작자 가이드 | A13 Workspace, 작업 통합·명시 저장, A14 검증 |
| doc (OUTPUT) | 선택 범위·템플릿·필드 | 문서 미리보기/검증 | 문서 레이아웃/설정만; 게임 데이터 편집 N |
| rpt (REPORT) | 분석 범위·지표 | 표/차트·근거·시점 | Save RO; 분석 설정만, 게임 편집 N |
| resource (RESOURCE) | 자원 목록·번역 및 폰트 | 미리보기·참조·지원 편집·검증 | 지원 형식 및 권리·소유권에 따른 Workspace 작업만 |
49 화면별 적용표 (M/O/N/E는 승인 원문 유지; 물리 제안 별도):
| 대분류 | 화면 | 레이아웃 | 검색 | 정렬 | 필터 | 목록 | 카드 | 상세 | Raw | Related | Source | LOC | Pin | Favorite | Compare | 편집진입 | Validation | Export |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 데이터 파일 | 기본 게임 | SOURCE | O | O | O | M | N | O | O | O | M | N | O | O | O | E | M | O |
| 데이터 파일 | 로컬 모드 | SOURCE | O | O | O | M | N | O | O | O | M | N | O | O | O | E | M | O |
| 데이터 파일 | Steam Workshop Mods | SOURCE | O | O | O | M | N | O | O | O | M | N | O | O | O | E | M | O |
| 데이터 파일 | 사용자 커스텀 모드 | SOURCE | O | O | O | M | N | O | O | O | M | N | O | O | O | E | M | O |
| 데이터 파일 | Workspace Copy | WORK | O | O | O | M | N | M | O | O | M | O | O | O | M | M | M | M |
| 데이터 파일 | 모드 내보내기 | OUTPUT | O | O | O | M | N | M | O | O | M | N | N | N | O | E | M | M |
| 영웅 | 영웅 목록 | LIST | M | M | M | M | M | M | O | O | M | M | M | M | O | M | O | M |
| 영웅 | 영웅 뷰어 | DETAIL | M | M | O | O | O | M | M | M | M | M | M | M | O | E | O | M |
| 영웅 | 영웅 구성 | VIRTUAL | O | O | O | O | O | M | M | M | M | M | O | O | M | E | O | M |
| 영웅 | 영웅 도감 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 영웅 | 영웅 스킨 | MEDIA | O | O | O | O | O | M | O | O | M | O | O | O | M | M | M | O |
| 영웅 | 영웅 설정 | EDIT | O | O | O | O | O | M | M | M | M | M | O | O | M | M | M | M |
| 몬스터 | 몬스터 목록 | LIST | M | M | M | M | O | M | O | O | M | M | M | M | O | E | O | M |
| 몬스터 | 몬스터 뷰어 | DETAIL | M | M | O | O | O | M | M | M | M | M | M | M | O | E | O | M |
| 몬스터 | 몬스터 구성 | RELATION | O | O | O | M | O | M | O | M | M | O | O | O | O | M | O | O |
| 몬스터 | 몬스터 도감 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 몬스터 | 몬스터 스킨 | MEDIA | O | O | O | O | O | M | O | O | M | O | O | O | O | M | M | O |
| 몬스터 | 몬스터 설정 | EDIT | O | O | O | O | O | M | M | M | M | M | O | O | M | M | M | M |
| 골동품 | 골동품 목록 | LIST | M | M | M | M | O | M | O | O | M | M | M | M | M | E | O | M |
| 골동품 | 골동품 뷰어 | DETAIL | M | M | O | O | O | M | M | M | M | M | M | M | O | E | O | M |
| 골동품 | 골동품 도감 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 골동품 | 골동품 스킨 | MEDIA | O | O | O | O | O | M | O | O | M | O | O | O | M | M | M | O |
| 골동품 | 골동품 설정 | EDIT | O | O | O | O | O | M | M | M | M | M | O | O | M | M | M | M |
| 던전 | 던전 목록 | LIST | M | M | M | M | O | M | O | O | M | M | M | M | M | E | O | M |
| 던전 | 던전 뷰어 | DETAIL | M | M | O | O | O | M | M | M | M | M | M | M | M | E | O | M |
| 던전 | 던전 구성 | LAYOUT | O | O | O | O | O | M | O | M | M | O | O | O | M | M | M | O |
| 던전 | 던전 도감 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 던전 | 던전 스킨 | MEDIA | O | O | O | O | O | M | O | O | M | O | O | O | O | M | M | O |
| 던전 | 던전 설정 | EDIT | O | O | O | O | O | M | M | M | M | M | O | O | M | M | M | M |
| 마을 | 마을 모습 | SCENE | O | O | O | O | O | M | O | M | M | O | O | O | O | E | O | O |
| 마을 | 마을 뷰어 | DETAIL | M | M | O | O | O | M | M | M | M | M | M | M | M | E | O | M |
| 마을 | 마을 구성 | LAYOUT | O | O | O | O | O | M | O | M | M | O | O | O | M | M | M | O |
| 마을 | 마을 도감 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 마을 | 마을 스킨 | MEDIA | O | O | O | O | O | M | O | O | M | O | O | O | O | M | M | O |
| 마을 | 마을 설정 | EDIT | O | O | O | O | O | M | M | M | M | M | O | O | M | M | M | M |
| 도감 | 기벽 / 질병 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 도감 | 버프 / 디버프 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 도감 | 장신구 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 도감 | 아이템 / 자원 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 도감 | 효과 / 효과검색기 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 도감 | 영웅의 기상 / 절망 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 도감 | 일지 | RELATION | M | M | O | M | O | M | M | M | M | M | M | M | O | E | O | M |
| 도감 | 원본 데이터 조회 | RAW | M | M | O | M | O | M | M | M | M | M | M | O | O | M | O | O |
| 도감 | 설정 | EDIT | O | O | O | O | O | M | M | M | M | M | O | O | M | M | M | M |
| 도구 | 모드 관리 | WORK | O | O | O | M | O | M | O | M | M | O | O | O | M | E | M | O |
| 도구 | 모드 생성 | WORK | O | O | O | M | O | M | O | M | M | O | O | O | M | M | M | M |
| 도구 | 내보내기 | OUTPUT | O | O | O | M | O | M | O | O | O | O | N | N | O | N | M | M |
| 도구 | 리포트 | REPORT | O | O | O | M | O | M | O | O | M | O | O | O | M | N | O | M |
| 도구 | 자원 관리자 | RESOURCE | M | O | O | M | O | M | O | M | M | O | O | O | M | M | M | M |
Home/즐겨찾기는 별도 화면(49 소분류에 합산하지 않음). 설정은 Toolbar 진입. 도구 순서 모드 관리/모드 생성/내보내기/리포트/자원 관리자. Scene Composer·제작자 가이드 모드 생성 내부, 자원 관리자 > 번역 및 폰트, 자원/Export 문맥 가이드 링크. 문서 내보내기 A18와 게임 모드 내보내기 A17 분리.

## 4. NAV — 선택 객체의 관련 작업
```text
[몬스터 목록] ─ 선택 ─ [선택 객체 카드]
                         Source: 정확한 선택 출처
                         [관련 작업 ▾]
                         ├ 몬스터 뷰어
                         ├ 몬스터 구성 (출현 참조)
                         ├ 몬스터 도감
                         ├ 몬스터 스킨
                         └ 몬스터 설정 (권한/Workspace 조건)
            ← Back: 기존 검색·필터·정렬·보기·스크롤·선택 복원
```
| 기존 NM | 출발 → 목적 | 문맥 |
|---|---|---|
| NM-036 | 몬스터 목록 → 몬스터 뷰어 | exact 선택·Source/revision, 지원 확인 |
| NM-085 | 몬스터 목록 → 몬스터 구성 | exact 선택·Source/revision, 지원 확인 |
| NM-086 | 몬스터 목록 → 몬스터 도감 | exact 선택·Source/revision, 지원 확인 |
| NM-087 | 몬스터 목록 → 몬스터 스킨 | exact 선택·Source/revision, 지원 확인 |
| NM-088 | 몬스터 목록 → 몬스터 설정 | owner, Workspace and permission required; no auto write |
| NM-042 | 골동품 목록 → 골동품 뷰어 | exact 선택·Source/revision, 지원 확인 |
| NM-089 | 골동품 목록 → 골동품 도감 | exact 선택·Source/revision, 지원 확인 |
| NM-090 | 골동품 목록 → 골동품 스킨 | exact 선택·Source/revision, 지원 확인 |
| NM-091 | 골동품 목록 → 골동품 설정 | owner, Workspace and permission required; no auto write |
| NM-047 | 던전 목록 → 던전 뷰어 | exact 선택·Source/revision, 지원 확인 |
| NM-092 | 던전 목록 → 던전 구성 | exact 선택·Source/revision, 지원 확인 |
| NM-093 | 던전 목록 → 던전 도감 | exact 선택·Source/revision, 지원 확인 |
| NM-094 | 던전 목록 → 던전 스킨 | exact 선택·Source/revision, 지원 확인 |
| NM-095 | 던전 목록 → 던전 설정 | owner, Workspace and permission required; no auto write |
| NM-053 | 마을 모습 → 마을 뷰어 | facility vs whole context; do not force unsupported facility target |
| NM-096 | 마을 모습 → 마을 구성 | facility vs whole context; do not force unsupported facility target |
| NM-097 | 마을 모습 → 마을 도감 | facility vs whole context; do not force unsupported facility target |
| NM-098 | 마을 모습 → 마을 스킨 | facility vs whole context; do not force unsupported facility target |
| NM-099 | 마을 모습 → 마을 설정 | facility vs whole context; do not force unsupported facility target |
한 카드/선택 패널에서만 관련 작업 메뉴를 제공하고 모든 행에 반복 버튼 금지. 확인 참조는 인라인, 우클릭만으로 접근하게 만들지 않음. NM-001~005 기존 5개 영웅 방향, 8개 보류, NM-009 V3 별도, NM-109 Home 오류와 NM-028 Export 오류 출발지 구분. 신규 19 방향의 실제 endpoint 화면 이름 대조 19/19; 실제 Route ID 검증 아님.
상태 흐름: intent → exact ref + capability → A09 metadata resolve → support/owner/permission → dirty guard → snapshot previous UI context → load target. 실패 시 history push/선택 덮어쓰기 금지. Back은 새 revision 조회, 삭제된 ref의 지원 목록 및 안내, 다른 ref 임의 대체 금지. 일반 이동 중 dirty 자동 저장/폐기 금지; 명시적 작업 종료 시 기존 저장/폐기/취소 정책 재사용. A09는 데이터 조회/쓰기 하지 않음. 공통 AC COM-AC01/04/07/12 + 기존 PLAN NAV01~06; 19개 parameter fixture로 분리.

## 5. ERR — Home과 StatusBar 동기화
```text
┌ Home ─────────────────────────────────────────────────────┐
│ 게임 버전 / 로드 모드 / 미완료 제작 / 완료 제작 / 경로       │
│ 미해결 오류 [전체 n]      경고 [별도]      [상세 목록]       │
│ 경로  데이터  모드  모드 관리  스킨  번역  Workspace Export │
│ 분류 | 원인 | 정확 대상 | 발생 횟수 | 최근 시각 | 상세 이동   │
│ ...                                                       │
│ 기존 야영지 이미지(제공/지원 상태), 기존 외부 링크            │
└───────────────────────────────────────────────────────────┘
StatusBar 오류 n ← 동일 Diagnostics projection revision → Home n
```
A19/I12 기존 로그/오류 projection 재사용, 별도 Home 오류 저장소 금지. 논리 dedup key = 기존 의미 오류 코드/원인 fingerprint + exact 대상(RecordRef/SourceRef/WorkspaceRef/작업 ref 등); 구체 스키마·fingerprint는 DP2-09. 언어 변경이나 재발 이벤트 수가 새 issue count를 만들지 않음. 동일 원인 다른 정확 대상은 별도. 여러 원인이 동일 항목에 있을 때 원인별 독립. WARNING·미지원·UNKNOWN을 ERROR와 혼동 금지; 실제 오류 집계에만 포함. 상태 미조회/부분이면 정확한 n 단정 금지. 발생/재발/유효 재검사에 의한 해결 이벤트 후 동일 projection revision publish; 늦은 이벤트가 최신 상태를 덮지 않게 제어(구체 구현 DP2-09). 로그 삭제/숨김/보존 만료·fallback·취소는 해결이 아니다. 민감 경로/Save/비밀정보 보호. 실제 적용/수정은 담당 설정과 Workspace. V3 분석·자동 추천·일괄수정 제외.
| 유형 | 기존 오류 코드 후보 | 상세 진입 |
|---|---|---|
| 경로 | SOURCE/IO | 경로 등록 설정 또는 관련 Source 상세 |
| 데이터 | PARSE/IDENTITY/RELATION | 해당 Record/File Viewer 또는 원본 조회 |
| 모드 | SOURCE/PARSE/IO | 선택 Mod Source/데이터 상세 |
| 모드 관리 | RELATION/VALIDATION | 모드 관리의 해당 비교/계획 항목 |
| 스킨 | RESOURCE/VALIDATION | 정확 리소스/전문 스킨 화면 |
| 번역 | LOC/PARSE | 자원 관리자 > 번역 및 폰트 또는 관련 원본 조회 |
| Workspace | WORKSPACE/AUTH/VALIDATION | 동일 Workspace 상세/검증/복구 |
| Export | EXPORT/VALIDATION/AUTH | 정확 패키지/문서 출력 작업 또는 오류 상세 |
기존 LG/B/COM/ERR의 개별 fixture 및 8개 공통 Home 통합 fixture는 JSON errors. COM-V2-19 임시 그룹 유지, 신규 정식 AC/TV 발급 0.

## 6. 버전 호환
| 영구 데이터 | 계승·검증 정책 |
|---|---|
| 등록 Source/경로 | 기존 SourceID·경로·상태 보존, 경로 유효성 재검사, 미해결 재지정 |
| 설정/언어/단축키/개인 UI | 기존 지원 값 보존, 신규 키만 기본값; 미지원 원래 값 보존 |
| Favorite/Pin | 각 독립 저장 및 route/RecordRef 정확 연결; unresolved tombstone |
| 저장 검색/필터/가상 영웅 구성/사용자 역할·태그 | 원래 값·참조 유지, 미지원 필터/삭제 참조 별도 |
| 모드 순서/프로필 | 내부 계획 유지, 실제 적용 상태 재검사·추정 금지 |
| Workspace | 명시 저장 revision·변경 이력·복구 초안 분리 및 보존 |
| 번역 자료/승인 번역 | 단어장·어투집·규칙·TM·프롬프트·원문·출처·승인 상태 보존 |
| 사용자 템플릿/기존 Export | 지원되는 형식/버전 확인, 기존 출력 불변 |
| Index/Cache | 파생 데이터만 재생성, 실패 시 정상 상태 보호; 영구 데이터 대체 금지 |
| 외부 AI 권한 | 기존 승인 범위 이내, 신규 자동 승인 금지, MCP 기본 OFF |
논리 alias 예시(실제 저장 ID 미확인):
| 이전 논리 위치 | V2 목적 |
|---|---|
| 도감 > 기벽 | 도감 > 기벽 / 질병 > 기벽 |
| 도감 > 질병 | 도감 > 기벽 / 질병 > 질병 |
| 도감 > 스킬 | 도감 > 원본 데이터 조회 > 스킬 |
| 도감 > 나레이션 | 도감 > 원본 데이터 조회 > 나레이션 |
| 도감 > 사운드/영상 | 도감 > 원본 데이터 조회 > 사운드/영상 |
| 도구 > 번역 도구 | 도구 > 자원 관리자 > 번역 및 폰트 |
| 영웅 6개 소분류 | 동일 역할·정확 저장 식별자 유지 |
| 리소스 관리자 (V2 R001/R002 역사 명칭) | 자원 관리자 (V2 R003) |
| Scene Composer (이전 후보 배치) | 도구 > 모드 생성 > Scene Composer |
| 제작자 가이드 | 도구 > 모드 생성 > 제작자 가이드 |
스키마/앱 버전 탐지 → 호환 및 변경 미리보기 → 사용자 확인 → 검증된 백업 → 별도 복사본 변환 → 참조/개수/revision/hash·권한 검증 → 성공한 후보만 활성화 → 재실행 검증. 실패 시 이전 정상본 유지 및 사유/재시도, 부분 실패 활성화 금지. 영구 참조 미해결 보존, 임의 DataID 매칭 금지, Index/Cache 재생성, V1 복귀는 보존 이전 데이터 이용, 자동 역변환 제외. 원본 게임/모드/Save와 기존 Export 불변. 백업 실패, 디스크 부족, 권한, 중단, 손상, revision 충돌, 미매핑, 반복 이관, index 실패, schema 미지원 10 fixture 후보. 실제 V1 저장 파일·schema·alias 조사 및 Windows safe-write 검증 별도. 신규 권한 자동 승인 금지 MCP 기본 OFF.

## 7. 검수·인계
49/49, 784/784, 분류 변경0, 필수/조건부 placement 누락0, 19/19 화면 이름 endpoint, 오류8/8, 계승10개 영역/논리 alias10(실제 ID0). 16 공통 기능·17 프로필 등은 설계용 분류(새 공식 ID 아님). 사용자 검토, 도메인별 실제 지원·O 배치, canonical REQ/AC/TV 및 49개 개별 화면 실제 시험, DPI/keyboard, migration 실데이터·schema 확인 OPEN. DP2-02 정식/전수 및 역사 예외는 별도 OPEN. 위험7 및 RIGHTS OPEN. 모든 제품 시험 NOT_RUN. 코드·main 변경 및 V1 기능 변경 없음.
DP2-04는 기존 계약을 이용해 독립 상세 설계 착수 가능; 이번 결과를 실제 제품 PASS 혹은 사용자 승인으로 승격하지 않음.
