# UX-07-01 — 영웅 목록 및 영웅 카드 와이어프레임 v0.1

2026-12-07 · Draft / 사용자 시각 검토 대기. PLAN-07 기존 조건부 설계 종료 COMPLETE/APPROVED 유지. SDD-HERO-LIST-001 v1.1 HL001~008/HC001~007(15), D01~13 및 X01 A안 현행 우선. P1 기능 / 공통 보호 P0, 기존 V01~10/T01~09·기술 게이트·SDD V1~V3·제품 소스·서비스 간선 불변. UX-04 토큰, UX-05 간략 AppShell, UX-06 CL/CD/CN/CU 재사용. Figma 사용 보류 준수. 카드 독립 메뉴 아님.

## HL-WF-01 — 목록 화면

```text
[영웅 목록] [검색: 이름 / ID / 등록 이름 / 별칭] [검색] [초기화]
[출처 ▼] [Save 슬롯 ▼] [정렬 ▼] [↑/↓] [Grid | 횡스크롤]
[조회 상태 / Records / 선택 범위]
┌─ Pin 그룹 (현재 정렬) ──────────────────────────────────────┐
│ [Pin ★] [Pin ★] [Pin ★] ...  최대 6열                      │
│ [영웅 이미지 영역 / 우하단 이름] [ID · Source · Mod]        │
└─────────────────────────────────────────────────────────────┘
[일반 그룹 · 동일 정렬 · 충분한 폭 6열]
[클릭 → Hero Card Modal]
```

| 요소 | 근거 | UI 및 동작 |
| --- | --- | --- |
| Grid / Horizontal | HL001,D09,V01 | 충분한 폭 6열, 좁은 폭 열 감소; 횡스크롤 고정 폭 후보; 보기 모드·스크롤 복귀 |
| Image | HL002,D08,V02 | standing→Viewer 렌더→대체 이미지, 개별 실패 안내·정확 출처·늦은 응답 거부; roster portrait와 별도 |
| Name / ID / Source | HL003,D03,D07,X01,V03 | 이미지 우하단 표시명, Data ID·Source·Mod 별도; 선택→참조→영어→ID, 누락/오류/모호 구분; 동일 ID 복수 출처/동일 SourceType 다른 모드 보존 |
| Hero Card | HL004,V01 | 정확 RecordRef 클릭→화면 대부분 차지하는 Modal, 로컬 토글 초기화 |
| Search | HL005,D07,V03 | 현재 언어·영어·ID·등록 기본 이름/별칭·사용자 표기, 대소문자 무시 부분 일치, 임의 별칭 금지; Q 공통 SearchService 정책 유지 |
| Sort | HL006,D01/02,V04 | 이름 기본 오름차순, ID/Source/기본 레벨1 스탯/확인 관계 집계, 역순; 누락 양방향 마지막, 0 별도, 동률 이름→ID→출처→record_id 고정 |
| Filter | HL007,D03/04,V05 | 전역 Source 적용 범위와 화면 출처 필터 교집합, Save 별도 RO 슬롯/현재 보유 클래스, 출처 불명/실패 구분 |
| Pin / Favorite | HL008,D05/06,V06 | 출처별 exact ref, Pin 상단 내부 현재 정렬·검색/필터 대상·재실행 유지, Favorite 독립·카드/목록/공통 동기화 |

레이아웃 후보(100% 논리 px): 카드 최소 폭 156, 내부 8, gap12, 이미지 높이 최소176, 최대 6열, 횡스크롤 카드160. UX-05 Sidebar240/56, Main 내부16 적용. 예시 1920/1280은 6열, 800은 4열(가용폭 산술 기준), 실제 Windows DPI·최소 글꼴·스크롤바·장문 이름 측정 필요. Pin 그룹은 샘플에서 동일 grid의 상단 우선 배치(별도 구분 제목은 후보). 원본 목록은 실제 6열을 기준으로 하며 6개 레코드만 조회하는 의미 아님. 대량 가상/페이지는 기존 Q29. 카드 위치 고정 및 이름 강조는 별도.

## HL-WF-02 — 검색 / 정렬 / Save

정렬 UI 후보 16개 키: 이름, ID, Source, Max HP, DMG 평균, Protection, DODGE, SPD, ACC, CRIT, Virtue Chance, 관련 장신구 수, 버프 수, 디버프 수, 대사 수, 스킨 수. 실제 제공 키는 기존 HL006 및 검증된 projection만. D01 집계: 확인된 관련 exact ref, 전체 전투 스킬 참조의 고유 효과/버프 유형별, 고유 대사 항목, 확인된 스킨/팔레트. 중복 제외/불완전 미확인, DMG 양 끝 확인 시 정렬용 평균, 카드 표시는 min/max. UI 제품이 직접 파싱/업무 정렬/현재 페이지 후처리하는 구조 금지; HTML은 전부 합성 집합에서 순수 로직만 시연. 검색 기본 자동 300ms after IME commit, Enter 설정·취소·generation 유지; HTML Enter/버튼 부분 일치만. X01 표시 fallback과 검색 입력은 별도.

Save 필터: 실제 슬롯→현재 보유 클래스, 사망/해고/과거 제외, 복수 캐릭터 동일 클래스 중복 없음. source/record 미확인 별도 표시, 자동 연결 금지. 파싱 실패시 오류 및 필터 해제 선택, 일반 목록 독립 유지. HTML은 합성 슬롯/실패/검증 미확인 시나리오, 실제 세이브 불러오기·쓰기 없음. 실제 A06 기술 증거 및 소비 경로는 별도 검증. 전역 범위 변경 UI는 UX-05 그대로(샘플 전역 네 출처 고정, 화면 출처 필터만 조작). Workspace는 다섯 번째 원본 출처 아님.

## HC-WF-01 — Hero Card

```text
┌─ Hero Card · 정확 이름/ID/Source/Mod ─ [READ ONLY] [★] [×] ┐
│ [□ 이름 강조] [☑ 배경] [☑ 이미지] [□ 경로]                  │
│ ┌──────── Guild Header (없으면 기본 배경) ────────────────┐ │
│ │  Hero Image     이름 강조 / 선택 정보 / 경로(옵션)      │ │
│ └────────────────────────────────────────────────────────┘ │
│ 기본 능력치 (기본 Lv.1) 4×2                                  │
│ [HP] [DMG min–max] [PROT] [DODGE]                           │
│ [SPD] [ACC] [CRIT] [Virtue Chance]                          │
│ 저항력 4×2 (아이콘 + 이름 + 값)                             │
│ [Stun] [Debuff] [Move] [Blight]                             │
│ [Disease] [Bleed] [Deathblow] [Trap]                         │
│ [뷰어] [구성] [도감] [스킨] [설정]  [Workspace Copy]         │
└────────────────────────────────────────────────────────────┘
```

| 요소 | 요구사항 | 동작 |
| --- | --- | --- |
| 큰 Modal / 이름 강조 | HC001,D10,V07 | 현재 열린 카드만 로컬 설정, 이름 체크→강조+배경 활성, 배경 독립 숨김, 이름 해제는 강조만 제거 |
| Guild Header | HC002,D08,V07 | {HeroID}_guild_header.png→기본 배경; 실제 원본/리소스는 서비스 |
| 4개 표시 토글 | HC003,D10,V07 | 이름·배경·이미지·경로 독립; 이름 ON만 배경 연동; identity 헤더는 정확 대상 안전 확인용 |
| BaseStats | HC004,D01,V08 | Max HP, DMG, Protection, DODGE, SPD, ACC, CRIT, Virtue Chance; 기본 Lv1, 0/null 구분, 검증된 단위 |
| ResistanceGrid | HC005,V08 | Stun, Debuff, Move, Blight / Disease, Bleed, Deathblow, Trap; 이름+아이콘+값 4×2 |
| Navigation | HC006,D11,V09 | Viewer/Build/Codex/Skins/Settings, Custom→Settings, exact ref/revision 유지, 미지원 비활성·사유, 복귀 상태 보존 |
| WorkspaceCopy | HC007,D12/13,V10 | 복사 preview/확인/취소/결과, Base 전체 금지, 기본 Skip, 실제 쓰기 서비스 경계 |

Modal 크기 후보: viewport 폭 88%, 최대 1040px, 높이 최대90vh/스크롤; 실제 데스크톱 기준은 AppShell main/OS geometry 및 DPI 검증. 카드 초기 토글 후보 name OFF, background ON, image ON, path OFF; 이름 강조는 정보 헤더와 분리. 능력치 4×2 배치는 UX-04와 정합화한 후보, 저항 4×2는 기존 요구. 이름·아이콘 정확 자산은 미확정, 자체 기호/합성 패턴, 실제 guild header 또는 standing 이미지 아님. 단위는 샘플 예시, 실제 raw/normalized/evidence는 backend 검증값만. 고정 포커스 복원·Esc·키보드/스크린리더 미검증. 카드 내 토글/모달 자체 history에 넣지 않음, 상세 route 전환만 CN. HTML은 5개 모의 목적지, 실제 지원 상태 확인은 제품에서 수행.

## HC-WF-02 — Workspace Copy

1. 정확 RecordRef 및 원본 출처 확인.
2. 관련 파일 + 확인된 필수 의존성 / 전체 모드 선택(모드만, Base 전체 금지).
3. 출처·목적지·파일 목록·필수 그룹·누락·충돌/기본 Skip 표시. 실제 파일 존재/권한/revision/fingerprint 검증.
4. 명시 확인→A13 기존 서비스 요청; 원본 변경 금지, 필수 집합 불완전 게시 차단, 독립 그룹 부분 성공만.
5. copied/skipped/failed/conflict 등 항목별 결과. 실패만 최신 preview 재검증 후 재시도. Skip 기존 보존 및 통지, overwrite 별도 승인.
6. 성공한 지원 Workspace 영웅 설정으로 전달. 미구현 결과 유지/복수 대상 선택. 최초 명시 commit 전 registry 등록 금지, Export 별도.

HTML은 합성 파일/경로 및 결과만 표시. 필수 의존성 누락 차단, Skip/성공/독립 실패 결과 시연, 실패 재시도 및 성공 Settings 전달은 intent만. Skip 필수 파일의 적합성은 합성 가정에 한함. 실제 충돌 동일성·의존 집합·쓰기·승인·경로 보호·등록 검증 없음. 명시 저장, 모드 생성 registry, Export를 자동 호출하지 않음. 외부 Drop 및 가상 Build 공유와 다른 흐름.

## HL-WF-03 — 공통 서비스와 상태

기존 FE/API/PLAN-07-03: P02 독립 A05 검색(A05→A04-only), A06 get_hero_list/get_hero projection, A10 Pin/Favorite, A09 navigation, A11 설정, P03/A12 render, A13 copy 기존 allowlist 준수. 실제 지원 여부/Result/Page/record/source/index/metadata revision 및 request generation 독립. 카드 response 정확 ref/revision/generation 불일치 폐기. 정상 빈/partial/error/stale/loading 별도. 원본 및 Save READ ONLY, 실제 작업 Workspace만, Export 별도 승인. 새 서비스/ID/업무 간선 없음.

## 검증 및 인계

- [인터랙티브 HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/b02dd3f493d66cde5abdacf0c56df7d089bb85e0/docs/uiux-lab/hero-list-card.html) · 12 합성 레코드, 동일 ID 3건(같은 SourceType의 다른 모드 포함), Grid/Horizontal/폭/테마, 16 정렬 키, 검색/출처/Save 모의, Pin/Favorite, 카드 4 토글·8+8, 5 route intent, copy preview/Skip/실패/차단. 기존 15 요구사항 및 D01~13을 설계 매핑했으나 실제 구현/제품 수락은 아님.
- 순수 모델 44/44 통과: 12 fixtures / exact distinct identity; six columns maximum / responsive reduction; standing-render-placeholder fallback; guild header / default background fixture; selected/ref/en/id fallback; same ID three distinct refs including same source type; local same ID separate mods; registered alias search; user display search independent of display fallback; unique related ref count and unknown; DMG average separate from min/max; missing last HP false; missing last HP true; zero not unknown; pin priority favorite independent; filtered pin retained; current owned only and duplicate character dedup; ambiguous save ref not auto selected; failed save retains general list; name on enables background; background can hide independently; name off leaves background untouched; new card local default; eight stats and eight resistances; exact route 영웅 뷰어; restore list 영웅 뷰어; exact route 영웅 구성; restore list 영웅 구성; exact route 영웅 도감; restore list 영웅 도감; exact route 영웅 스킨; restore list 영웅 스킨; exact route 영웅 설정; restore list 영웅 설정; unsupported route retains context; base whole copy forbidden; mod whole and related allowed; whole preview includes scope and files; missing required blocks mock report; default skip + copied + failed separated; matching detail response; late detail rejected; 1280/1920 six columns and 800 four columns; horizontal scroll restored by snapshot. JS 구문 통과. 실제 browser/Notion embed/Windows Qt·DPI/IME/접근성/게임 데이터/Spine/Save/FS/서비스/UAT 미실행. V01~10 및 T01~09 판정 NOT_RUN 유지. 모델 재시작은 session memory 예시. 실제 UAT 또는 지속성 PASS 아님.
- 새 시각 후보(160px 카드, 176px 이미지, Modal 88vw/1040, 초기 토글/아이콘, 정렬 키 표현) 사용자 검토 대기. 실제 게임 자산 사용 없음. 사용자 표에 있는 영웅 이름을 실제 게임 원문으로 단정하지 않고 합성 이름 사용.
- 다음 UX-07-02 영웅 뷰어 기본/확장. 기존 PLAN-07·SDD 동결·제품 작업·main 변경 없음. Draft PR #53 유지.

## 근거
- [SDD-HERO-LIST-001](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1)
- [FE-HERO-LIST-001](https://app.notion.com/p/42ac68f5db4c81baa7dbcda9b5012b83)
- [API-HERO-LIST-001](https://app.notion.com/p/42ac68f5db4c81098113c81810ce0a1e)
- [TEST-HERO-LIST-001](https://app.notion.com/p/42ac68f5db4c815fb4aed0fb0e2d7e7d)
- [PLAN-07](https://app.notion.com/p/42ec68f5db4c8182b30bc3cbf1b9e25d)
- [COMMON-HERO-001](https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79)
- [DATA-HERO-NAME-001](https://app.notion.com/p/424c68f5db4c8146a765c7e18efce99e)
- [UX-06 Common Viewer](https://app.notion.com/p/42fc68f5db4c81518b66c9e019e8b1a7)
