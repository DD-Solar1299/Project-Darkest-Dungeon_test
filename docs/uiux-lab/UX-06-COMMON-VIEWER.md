# UX-06 — Common Viewer 공통 설계 v0.1

2026-12-07 · Draft / 사용자 시각 검토 대기. UI-MASTER-001 2026-12-02 역할 분리, SDD-VIEW-001 FIN/CL-A, API-COM-001 및 PLAN-05 승인 설계 유지. UX-03 컴포넌트 선정 및 UX-04 토큰, UX-05 AppShell 활용. SDD V1~V3 기준선·요구사항 ID·우선순위·AC/TV·기술 게이트·제품 코드·서비스 계약 변경 없음. V1 영웅 및 필수 참조/공통 기능에만 적용; 대분류 몬스터/골동품/던전/마을/도감 상세는 후속 버전, 공통 설계로 구현 확대 금지.

## CV-01 역할 및 공통 영역

| 코드 | 역할 | 표현 |
| --- | --- | --- |
| CL | Common List | 전체 탐색, 목록/카드/테이블, 검색·필터·정렬, Pin/Favorite |
| CS | Common Selection | 간소화된 검색 Dropdown, 이전/다음, 목록 바로가기, 정확 ref 유지 |
| CV | Common Viewer | 시각화/Preview, 전용 조작 및 조회 |
| CB | Common Build | 구조/수치/가상 구성, 검증값과 직접 입력 분리 |
| CC | Common Codex | 설명/관계/전용 콘텐츠 조회 |
| CK | Common Skin | 외형/리소스, 슬롯·FX·호환성 |
| CE | Common Editor | 실제 Workspace 편집/검증/저장 의도 |
| CD | Common Data | 공통 식별·출처·Raw·Localization·User Changes·Related·FileRef |
| CN | Common Navigation | 정확 레코드 전달, 이동/복귀/지원 여부 |
| CU | Common UI | 상태, 오류/빈/미확인, 권한·revision·포커스 |

역할 코드 기존 UI Master 사용. Viewer에 전체 탐색 목록 중복 배치 금지. 대분류별 화면 구성은 기존 메뉴 책임을 따르며 동일 소분류 강제 금지. 영웅 카드 독립 메뉴 아님. 아래 와이어프레임·탭 위치·이전/다음 순서 등 시각/상세 동작은 AI 제안이며 사용자 검토 대상.

## CV-02 CL — Common List

```text
┌──────────────── Main Content ───────────────────────────────────┐
│ [목록 제목]  [검색어 / ID ______] [검색] [초기화]                 │
│ [화면 출처 ▼] [정렬 ▼] [↑/↓] [Grid | Table]                       │
│ [선택 범위 및 결과 상태]                                        │
│ ┌─ Pin 그룹 ────────────────────────────────────────────────┐  │
│ │ Card / Row: 이름 + Data ID + Source + Pin + ★ + 상세 조회   │  │
│ └────────────────────────────────────────────────────────────┘  │
│ ┌─ 일반 그룹 ───────────────────────────────────────────────┐  │
│ │ 카드/테이블 반복 · 가상 스크롤 또는 페이지 로딩 후보         │  │
│ └────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

| 요소 | CMP | 근거 | 표시/동작 |
| --- | --- | --- | --- |
| SearchInput | 01-05 | VIEW-COM-003, Q01~21 | 공통 SearchService 현재 유형, 이름/ID/Localization; 실제 기본 자동 300ms 후 IME commit, Enter 모드 선택, 이전 요청 취소/generation guard, Q-01~52 원문 유지 |
| SourceFilter | 02-01/02/03 | COM-X06,B01~04,Q16 | 적용된 전역 4개 출처와 화면 필터 교집합; 모드 관리는 독립 필터 |
| SortControl | 02-01/03-04 | VIEW-COM-001, Q24, HL-006/D02 | 이름/ID/Source 및 화면별 허용 정렬; 양방향, 안정 tie-break; 영웅 수치 누락 양방향 마지막 및 실제 0 구분 |
| List/Grid/Table | 05-01/02/03,06-05/06/08 | VIEW-COM-001, Q29 | 데이터 유형에 맞는 표시, 가상/페이지 검증 후 선택; 페이지 loaded count와 전체 결과 구분 |
| RecordIdentity | 05-05/06 | COM-X03 | 이름, Data ID, 출처·모드, exact RecordRef 별도; 동명/동일 ID 자동 병합 금지 |
| Pin/Favorite | 03-03/04 | VIEW-COM-002,T09/10,HL008/D05/06 | Pin은 view+exact ref, 고정 그룹 우선·내부 정렬; 필터 대상·숨김 시 유지·재시작 복원; Favorite 별도 exact target |
| Detail / Open | 03-07 | NAV001~006 | 상세 대상 resolve; 영웅은 카드 팝업(HL004)에서 전용 이동, UX-07에서 설계 |
| Records | 07-08 | B/UI-SB009,Q26/29 | 결과 / 전역 조회 범위 내 해당 유형 전체, 미확인≠0 |

공통 샘플은 Grid/Table 비교 및 직접 Viewer 진입 예시, 영웅 HL001 6열·횡스크롤, HC 팝업, HL005~008 Save 필터·스탯 정렬 및 fallback 구현을 대체하지 않는다. UX-07에서 그대로 반영. Q 전체 검색 계약은 제품 요구사항이며 샘플은 Enter/버튼 부분 일치 검색만 구현(자동/IME/검색식/전체 언어/인덱스/가상 스크롤 미구현). UI 글꼴/디자인 토큰은 UX-04.

## CV-03 CS — 공통 선택 및 이전/다음

```text
[이름/ID 검색] [Record Dropdown: 이름 · Data ID · Source · Mod ▼]
[‹ 이전] [다음 ›] [목록 바로가기]     [Favorite]
[선택 이름] [정확 ID] [Source] [READ ONLY / EDITABLE] [상태]
[전용 콘텐츠 영역: CV / CB / CC / CK / CE]
[Basic | Source | Raw Data | Localization | User Changes | Related Data | FileRef]
```

CS는 CMP-01-05/02-01/03-03/03-07/05-06 사용, 영웅 Selector의 roster Portrait 요구는 UX-07. Dropdown은 전역 범위에서 exact 후보 선택, 이전/다음은 마지막 CL 결과의 검색·필터·정렬·Pin 순서를 사용하는 **신규 상세 설계 후보**. 제품에서 목록 문맥이 없는 직접 진입 및 순서/경계/변경 scope의 선택 유지 정책은 사용자 검토 및 각 화면 Plan/AC 확인. 이 샘플은 순환하지 않으며 선택이 목록 밖이면 이전/다음 비활성, 다른 출처로 자동 치환하지 않음. 데이터가 현재 전역 범위 밖이면 선택 ref 보존하고 조회 표시 중단·범위 안내; 실제 정책 확정 아님. 동일 영웅 6개 메뉴 이동에서 exact ref 유지(CN); Viewer 기본/확장 화면 및 스킨/빌드의 전용 선택 상태는 UX-07. Viewer에서 전체 리스트를 다시 만들지 않음.

## CV-04 CD — 상세 정보 블록

| 정보 | CMP | 근거 | 내용 |
| --- | --- | --- | --- |
| Basic | 05-05/06 | VIEW-COM-004,COM-X03/08 | 표시 이름, Data ID, exact RecordRef, Source, 해당 유형 기본값 및 근거·상태 |
| Source | 05-05/06 | COM-X01/03 | 출처/모드/상대 경로, record/index revision 구분, 권한 |
| Raw Data | 05-07 | VIEW-COM-004,COM-X02/09 | 원문 보존, 읽기/복사, 원본 편집 금지 |
| Localization | 05-02/05 | COM-X05,X01 A안 | 선택→참조→영어→data_id, 중복 단계 생략; 원문/사용자 표기 분리, 누락/파싱 실패/모호 별도 |
| User Changes | 09-04/05-07 | VIEW-COM-004,COM-X09 | 연결 Workspace 변경 비교, 원본/변경/가상값 구분, 변경 없음과 미검증 구분 |
| Related Data | 05-01/03-07 | VIEW-COM-005,NAV006,COM-X04 | 실제 Direct ID/파일 근거, 관계 유형/출처/근거/지원 상태; 사용자 관계와 AI 후보 분리 |
| FileRef | 05-02/03-07 | COM-X08,REQ-HERO-090~092 | 검증 파일 참조, 경로/유형/출처/존재 여부, 내부 RO File Viewer 및 검증 OS 경로; 미확인/접근 거부 구분 |

Basic/Source/Raw/Localization/User Changes/Related Data는 기존 요구사항, FileRef는 공통 FileRef 표시(탭 형태는 제안). 탭 일괄 강제 아님: 화면별 필요한 위치·구성 선택. Localization은 게임 표시 언어이며 UI 언어 선택→영어→내부 번역키와 분리. 표시 fallback과 검색 대상/언어 설정도 별도. 숫자 0/없음/미확인/미지원 구분. 실제 파일 경로나 게임 수치를 사용하지 않은 6개 합성 레코드(동일 ID 두 출처, 참조/영어/ID fallback, 0 및 null 포함). Workspace toggle은 권한/비교 표시만 모의하며 실제 Workspace 복사 또는 편집 서비스가 아님. 원본 4개/Save RO; 설정 CE와 Workspace 권한 둘 다 충족 시에만 편집 상태 표시, 제품은 추가 capability·revision·승인 검사 필요. CB 가상 구성은 실제 모드 편집/commit 아님.

## CV-05 CN — 데이터 이동 및 관계

| 상황 | 처리 |
| --- | --- |
| 확인 관계 + 지원 route + exact ref | A09 resolve 후 지원 화면의 해당 데이터 선택 |
| 확인 관계 + 미구현 목적지 | 사유 표시/비활성, 등록 관계 유지 |
| 미확인/AI 후보 | 특정 데이터 이동·자동 관계 생성 금지 |
| 동일 Data ID 다른 출처 | RecordRef 별도 유지, 임의 Override 금지 |
| Back | 이전 query/filter/sort/view/scroll/selection 복원, 현재 전역 출처·dirty 유지 |
| 이전 레코드 삭제 | 해당 목록 이동 및 안내, 임의 대체 금지 |
| stale cursor/revision/generation | 재조회 및 오래된 결과 표시; 다른 응답 반영 차단 |

RecordRef 기존 entity_type,record_id,data_id,source,source_mod_id,revision. NavigationContext 기존 origin_route, exact ref, query/filter/sort/scroll, workspace/build_ref 및 index_revision. 화면 문자열을 식별자 대신 쓰지 않음. 샘플 route/fixture ref는 실제 Registry/DTO ID가 아님. history 100 제한. 요청 취소/비동기 generation 및 revision guard는 순수 모델 검사로만 검증; 실제 서비스/Qt 이벤트 미연동. 단순 route 이동에 dirty 폐기 금지, 작업 종료/프로젝트 이탈에 기존 저장/폐기/취소 확인 적용. 삭제 복귀·stale은 모델 검사, 실제 인덱스 변경/삭제는 미실행.

## CV-06 CU — 상태/권한/반응형

| 상태 | 표현 |
| --- | --- |
| OK | 실제 확인된 값, 정상 결과 |
| Loading | 진행률 미확인 로딩(가짜 % 금지) |
| Empty | 정상 0건/선택 없음/필터 없음 구분 |
| Partial | 정상 항목과 미확인 필드·근거 분리 |
| Error | 실패, 근거 및 가능한 재시도 |
| Stale | 이전 결과와 새 revision 필요 |
| Unsupported | 미지원 사유, 다른 데이터로 이동하지 않음 |
| ReadOnly/Editable | 권한 별도, Dirty/저장/완료/Export와 독립 |

기존 PLAN-05-09 Result/verification/permission/state 계약 유지. 샘플은 상태 select에 의한 시각 모의, 로딩/오류/빈/미지원에서는 상세 미표시; 부분/stale은 상태 문구 및 합성 기존 값 표시. 실제 오류 종류, 부분 결과 및 재시도는 Service 계약에 따라 표현. 앱 프레임은 UX-05의 간략 외형(240/56px, 1000px 자동 축소 후보, 1920/1280/800 프리셋), AppShell 실제 파일과 통합하지 않음. 좁은 화면 단일 열/스크롤, 긴 한글·영어·ID 줄바꿈/Tooltip 후보, DPI·UI 배율 검증 UX-09/UAT. 합성 샘플의 전역 출처 체크는 즉시 적용 모의, 제품은 B04 UX-05 staging/완료/취소 유지.

## CV-07 계약 및 다음 인계

기존 공개 Application Service만 호출: P02→A06 조회, A05 검색(A05→A04-only), A09 Navigation, A10 Favorite/Pin, A11 설정 및 P01 공개 Source/Diagnostics 상태. 기존 allowlist 그대로, 신규 서비스/업무 간선 없음. UI 직접 SQLite/Parser/FS 접근 금지. Result/Page, exact RecordRef, evidence, permission, verification, generation 및 revision 구분. Source/index/record/workspace revision 독립. 상세 DTO/Qt widget 시그니처는 기존 PLAN/실제 코드 첫 소비에서 확인하며 이 문서가 승인된 계약을 대체하지 않음.

- [인터랙티브 HTML 고정 커밋](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e0ac46f960ee9a9f53d278559581cfc9586281b5/docs/uiux-lab/common-viewer.html): Grid/Table, 이름/ID 검색, 출처 교집합, Pin/Favorite, exact Dropdown, 이전/다음/Back, 6역할 슬롯, 7정보 블록, 게임 표시 fallback, 상태/테마/크기, 세션 재시작 모의. 실제 저장/FS/게임/애니메이션/계산/검색 엔진/Qt 미연동.
- 순수 JS 모델 27/27 통과: duplicate data IDs retain distinct exact refs; search both sources; local source filter intersects scope; no cross-scope record; pin first and favorite independent; filtered pin retained; selected language; reference language fallback; english fallback; id fallback; actual zero and unknown distinct; role shares exact ref; back restores search/sort/scroll/dirty; scope exclusion keeps exact ref without substitution; back retains current global scope; previous boundary no wrap; next follows visible order; evidence plus supported route resolves exact ref; unsupported destination preserves current route; unverified relation blocked; deleted back goes list; matching generation revision ref accepted; late response rejected after selection; stale revision rejected; original editor remains read only; workspace permission independent of viewer route; all sources off valid. JS 구문 통과. 실제 browser DOM/Notion embed/Windows Qt DPI/접근성/실제 서비스/UAT NOT_RUN. Pin/Favorite 재시작은 메모리 모의; 실제 지속성 검증 아님. 상세 UI 사용자 미승인. UX-03 선정 초안 유지.
- 다음 UX-07 영웅 6개 소분류 화면(각 원문 및 최신 X01 A안 포함)에서 CL/CS/CD/CN/CU 재사용, HL/HC·HV·HB·HD·HS·HSET 전문 요구사항을 개별 배치하고 기존 P0~P2·기술 게이트 유지. Figma 보류, Main 병합 없음.

## 근거 원문

- [SDD-VIEW-001](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a)
- [UI-MASTER-001](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1)
- [REQ-COM-001](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee)
- [REQ-COM-002](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8)
- [API-COM-001](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def)
- [PLAN-05-04 Navigation](https://app.notion.com/p/42dc68f5db4c8157beb0cde4c3ed1f7a)
- [PLAN-05-07 Search / Favorites](https://app.notion.com/p/42dc68f5db4c81b2b160f25465e2436c)
- [PLAN-05-09 상태](https://app.notion.com/p/42dc68f5db4c817fb630e77269f74003)
- [PLAN-04-07 Favorites / Pin / Settings](https://app.notion.com/p/42cc68f5db4c816fa577fb4250f6af23)
- [COMMON-HERO-001](https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79)
- [SDD-HERO-LIST-001](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1)
- [UX-05 AppShell](https://app.notion.com/p/42fc68f5db4c81378aaad314028d663b)
- [UX-04 Design System](https://app.notion.com/p/42fc68f5db4c8126b9a0e85356ecf46c)
