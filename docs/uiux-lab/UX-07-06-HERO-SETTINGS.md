# UX-07-06 — 영웅 설정 Hero Settings v0.1

2026-12-07 · Draft / 사용자 시각 검토 대기. 현행 영웅 설정 SDD(REQ-HERO-SETTING-001 역사 원문), HSET001~014/CORE001~009/SET01~10/SET02-01~10, NEW001~014 체크리스트(별도 요구 분모 아님), PLAN-07-08/09, COMMON-HERO-001, D08-B, HD-U01/U02 A안, 12-07 만화 출처 정책, RES01~03 및 CR C05/C06/NM-009. 기존 ID/우선순위/SDD V1~V3/40모듈·97간선/7 위험/69 overlay/제품 코드 불변. UX-04 색상, UX-05 V1 간략 AppShell, UX-06 CE/CD/CN/CU, UX-07-02 v0.2 및 UX-07-03~05 재사용. 전투 시뮬레이션 독립, V1/V2 역사 유지. Figma 보류.

## 화면
```text
[정확 Hero / Source] [Workspace Copy] [신규 제작 마법사]
[Workspace ID / revision / READ ONLY 또는 EDITABLE] [제작 목적]
┌─ 편집 영역 ─────────┬─ 필드 / 목록 / 편집기 ─────────┬─ 변경 / 검증 ─────┐
│ 14개 내부 영역       │ 원본 | 저장본 | 현재 변경      │ Diff / Undo/Redo │
│ 기본 / 능력치 / 스킬 │ 실제 지원 필드 및 참조         │ 진단 / 의존성     │
│ 콘텐츠 / 리소스     │ 공통 UI/Image/GIF 호출         │ 제작 가이드       │
│ Localization / 파일 │ 앱 만화/관계 별도 관리         │ 오류 문맥 이동    │
└──────────────────────┴───────────────────────────────┴─────────────────┘
[ChangePreview / 명시 commit / 검증 / 저장본 복원 / 전달]
```
내부 메뉴는 소분류 추가 아님. 1920/1280/800, sidebar56, bar48/32, 내부 180px+1.6:1, 1000 미만 단일열 후보. 실제 Qt/배율/키보드/DPI/장문 검증 별도.

## HSET 추적 (14개)
| ID | 우선순위 | UI / 계약 |
| --- | --- | --- |
| HSET-001 | P0 | 기본 정보: Hero ID · 클래스명 · 기본 이름 · 게임 태그 · 설명 · 제작 메타데이터 |
| HSET-002 | P0 | 능력치: HP · ACC · DMG Min · DMG Max · CRIT · DODGE · PROT · SPD · 기절 저항 · 중독 저항 · 출혈 저항 · 이동 저항 · 질병 저항 · 약화 저항 · 죽음의 일격 저항 · 함정 저항 · 성장 · 지원 특수 능력치 |
| HSET-003 | P0 | 전투 스킬: Skill ID · 이름 · 설명 · 아이콘 · 레벨 · 공격 유형 · launch 원문 · target 원문 · 대상 진영 / 유형 · ACC / DMG / CRIT · 이동 · 제한 / 조건 · EffectRef · 강화 · Animation / FX / Sound · 특수 기제 |
| HSET-004 | P0 | 야영 스킬: Skill ID · 이름 · 설명 · 아이콘 · 시간 비용 · 대상 · HP / Stress 회복 · 효과 · 조건 / 제한 · 대사 |
| HSET-005 | P0 | 효과: Effect ID · 발동 조건 · 대상 · 확률 · 지속 · 중첩 · Buff / Debuff · 상태 변화 · 관련 참조 |
| HSET-006 | P0 | 장비: 무기 / 방어구 · 이름 · 설명 · 이미지 · 수치 · 강화 단계 · 비용 · 조건 · Art |
| HSET-007 | P1 | 전용 콘텐츠: 장신구 / 세트 · 기벽 / 질병 · 아이템 · 마을 이벤트 · 특수 이벤트 (야영/전투/던전) · 몬스터 / 보스 / 인카운터 · 퀘스트 · 특수 메커니즘 |
| HSET-008 | P1 | 마을 건물: 이용 가능 여부 · 제한 · 비용 · 회복 · 효과 · 대사 · 공용 건물 참조 |
| HSET-009 | P1 | 대사·스토리: 전투 / 야영 / 탐험 / 마을 / 특수 대사 · 일지 · 파티 이름 · 구성원 / 배치 · 번역 · 앱 만화 / 관계 (별도) |
| HSET-010 | P1 | 리소스: Skill / Action · Animation · Skeleton · Atlas · Texture · FX · Icon · Portrait · Background · Sound |
| HSET-011 | P0 | Localization: 문자열 ID · 언어 · Occurrence · 원문 / CDATA · 누락 생성 · 참조 언어 · 검색 / 중복 · 변경 비교 |
| HSET-012 | P0 | 변경 관리: Raw Data · User Changes · Diff · History · Undo / Redo · Reset · Validation |
| HSET-013 | P0 | 파일 관리: 전체 / 선택 복사 · Import · 파일 생성 / 수정 / 삭제 · 경로 · 의존성 · 충돌 |
| HSET-014 | P1 | 스킨 연동: 기본 스킨 · 등록 / 선택 · 팔레트 / 병합 · 호환성 · 공통 Preview |
조회 8+8 StatProjection과 실제 writable 필드 구분(Virtue Chance 자동 승격 금지). 계산값/원본/저장/변경·0/미확인 분리. 지원되는 실제 원문·serializer만 편집, 임의 문법/기본값 금지. 전투 launch/target 원문 편집 유지, V3+ 전투 판정/실행 CS 전담. 공용 Effect/Buff는 지원 공통 편집기, V1 미지원 도감 설정으로 강제 이동 금지. 전용/공용 참조 및 이벤트/기제 분리. Localization key/occurrence/언어/출처, CDATA/순서·누락/타 언어/중복·비교/A4 roundtrip; UI 언어와 별개. 리소스/스킨은 동일 Workspace와 정확 ref 전달, 병합 중복 구현 금지.

## CORE 및 SET 추적
| CORE | 연결 |
| --- | --- |
| 001 | 기존 수정 Workspace |
| 002 | 신규 기본/참조/빈 템플릿 |
| 003 | 번역/리소스 |
| 004 | 전용 마을/특수 이벤트 |
| 005 | 파티 원본 규칙 |
| 006 | 충돌/의존성/해결 preview |
| 007 | 공통 Game UI Editor |
| 008 | 공통 Image Editor, Atlas 보호 |
| 009 | 명시 저장/검증/직접 Export 또는 모드 생성 경유 |
| SET | 연결 |
| SET-01 | 편집 책임 및 HSET 14개 |
| SET-02 | 8단계 마법사(방식→ID/정보→Workspace→데이터→리소스/언어→선택 콘텐츠→편집→검증) |
| SET-03 | 선택 콘텐츠, 미선택 빈 파일 생성 금지 |
| SET-04 | 단일/복수/조건부 복수/미확인 충돌, 출처/위치/영향/유지·교체·ID 변경·병합·제외 후 재검증 |
| SET-05 | RO 참조/복사/Import/외부 모드, 필요·존재·호환·권리, 누락/순환/경로 이탈 |
| SET-06 | 문맥 제작 가이드/체크리스트 |
| SET-07 | Rework/Rebalance/Localization/Skin Pack/Addon/Compatibility Patch/Integrated Mod/New Hero Mod 목적 분류 |
| SET-08 | 수정/신규→Workspace→편집→User Changes→저장→Validation→전달→별도 Export |
| SET-09 | 공통 UI/Image 편집 엔진 |
| SET-10 | P2 GIF 내부 재생·정지·선택/전체 PNG 추출·타이밍 |
SET02-01~10: 템플릿, 마법사, ID 검사, 검증 구조, 참조 항목 선택 복사/참조, ID 변경 소유/공용 구분(일괄 치환 금지), 리소스 등록, 언어 초기 구조, 중간 저장/재개, 필수 검증. NEW001~014: ID/폴더/기본/스탯/전투/야영/장비/Art/스킨/애니/Localization/메타/가이드/검증. 실제 필수/구조/기본값 미검증. Created/Editing/Incomplete/Invalid/Ready/Transferred 상태 후보. 샘플 8단계, ID 중복/빈 값, 선택 콘텐츠, 새 계획만; 템플릿/참조/선택 옵션 보존, 신규 원본 미확인 상태 분리 및 기존 영웅 기본값 자동 채움 금지; 실제 파일/템플릿 생성 없음.

## 저장 및 검증
원본·Save RO. A13 ChangePreview/ApprovalRef/ChangeSet, revision/index/generation/fingerprint 최신 확인, 승인 없는/stale/실패 차단, 이전 정상본 보호. SAVE_BLOCK 안전/원문 손실 불명; 안전한 미완성 명시 commit 허용(Ready 아님); EXPORT_BLOCK 필수 오류/미확인 전달 차단. 자동저장/recovery/스캔/실패/앱 등록 제외. 최초 명시 commit 성공 registry 동일 workspace_id 1건, 재저장/재시작 중복 금지. Undo/Redo 100그룹/32MiB 기존 한도, 원본 복원은 Workspace draft, 저장본 복원 새 revision의 실제 commit 별도. 저장 중 새 draft 보존, 실제 serializer/atomicity/복구 미검증. Import 기본 Skip/통지, overwrite 별도 승인, 필수 그룹 원자 처리. 오류 위치/Workspace 문맥 지원 route만. A17 최종 별도 승인, A16 추가 통합; 실제 게임 인식/적용 별도. 샘플 2 동일 ID 다른 출처, 읽기 전용→가상 Copy, 합성 class/default/HP/DMG/두 localization occurrence, 미저장 선택 보호, Undo/Redo/Reset, preview 지문/명시 commit/실패/stale/registry 모의, 안전 미완성/안전 불명 시나리오, recovery/저장본 복원, 정확 저장 Workspace 메모리 재개. 영속 저장/32MiB 검사/실제 저장 중 비동기·파일 안전·실제 전달 미구현. 실제 쓰기/Export 항상 차단.

## 앱 전용 및 공통 편집기
HERO-010 사용자 역할/태그 및 HD-U01/U02 A11/I11 독립. P02 독립 요청, A06/A08 원본 조회와 분리. 사용자 만화는 제작사 공식 배포 또는 해당 영웅 모드 파일 포함만, 별도 만화 모드/유저 창작/외부 경로 제외. 공식성·정확 매칭·내부 등록·형식/페이지/권리/한도·삭제/복구 검증 후 명시 등록/교체/순서/삭제, .cartoon 실제 형식 미확인. 샘플 정책 preview만, 실제 등록/이미지 없음. 등록 관계 양끝 exact ref/type/근거, 사용자 분류(공식 사실 검증 아님), CRUD/명시 앱 저장/revision, 원본 관계 자동 생성 금지. 샘플 관계 메모리 추가/근거 변경/삭제/저장만, 실제 persistence 없음. 앱 저장 registry/Workspace revision 불변.
D08-B: P02 공통 UI 조작 → A13 preview/승인/commit → I08 검증 serializer/이미지 변환/GIF PNG 추출; A14/D03 검증, I07 RO/P03 Spine. Game UI Editor Screen→Group→Element→Properties, Toolbar/Layer Tree/Canvas/Properties/Status. 상태창 이름/초상화/배경/기벽/질병/장신구/장비/스탯/저항/스킬/설명. 선택/Drag/Resize/좌표, Group/Ungroup/Collapse/Visibility/Lock/Isolation/검색/다중·Box 선택/Outline/Focus/Color Label/Align/Distribute/Grid/Snap/Guide/Pan/Zoom/Undo/Redo/복원. Edit 보조 표시, Preview 보조 제거/지원 변수·Hover/Click, 편집값 불변, 실제 Anchor/Layer/Tooltip/Interaction 검증 후 출력. 샘플 좌표·크기/Lock/Edit/Preview만 합성 표시, 나머지 계약만. Image Editor Import/Drop/Crop/Resize/Fit/Fill/Zoom/Rotate/Flip/Alpha/여백/위치/비율/비교/규격/파일명/경로. 원본 크기≠필수 규격, Atlas 보호. 샘플 프로파일/Fit/Fill/Rotate 입력만, 실제 변환 없음. GIF P2 자리표시, 실제 codec/추출/한도 미검증, 직접 게임 GIF/자동 Spine 제외. 자동 스킨/Spine/Sound 제작 제외.

## 서비스 및 인계
P02→A13/A07/A11/A09/A06/A12/A16/A17 기존 계약, A07→A13 edit, A06→A07 read only, A13→I08/A14/A04, A14→D03/I05/I08, A16→A13/A14/A08, A17→A14/I08/I09. A06→A13/A11, A13→A16/A01 및 A08→I11 금지. 신규 모듈/간선/route ID 없음. 실제 DTO/serializer/권리/기술 게이트 유지. AC-REM-GAP007/008/011/012/015 및 TEST-001 HSET/CORE/SET 시나리오 연결; 제품 AC/TV NOT_RUN.

## 검증
[HTML 미리보기](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a0d12837ae9aa3c41db27798268c9bf210614d6b/docs/uiux-lab/hero-settings.html) · 36/36 순수 모델 검사: original read-only; exact same ID different source; copy plan no registry; zero preserved; unknown unsupported field blocked; dirty selection protected; undo/redo group; preview before after; approval required; stale preview rejected; safe incomplete mock commit registers once; failed commit keeps old; unsafe save blocked; explicit saved value; repeat commit no duplicate; recovery not commit; restore saved value; export always gated; change invalidates validation; duplicate key occurrence distinct; wizard duplicate ID blocked; wizard no invented defaults/files; publisher verified hypothetical; separate comic mod and fan excluded; external/mismatch/unverified blocked; relation explicit no automatic edges; app save independent; app stale blocked; app delete isolated; app failure retains prior; reopen exact saved workspace and zero; reopen protects dirty; new plan retains template/options and separate purpose; new reset does not copy old hero defaults; unresolved relation target blocked; empty relation note rejected. JS 구문 검사 통과. 실제 DOM/브라우저/Notion embed/Qt/DPI/접근성/게임/파일/serializer/복구/권리/asset/영속성/UAT 미실행. 기능군/기존 ID 설계 매핑이지 제품 수락 완료 아님. 실제 레벨/데이터/필수 파일/편집 규격/앱 자산 저장 미검증. 미확정 배치/샘플 데이터/구체 입력 후보 사용자 검토 필요. 다음 UX-07-07 화면 간 연동 및 통합 검수. Draft PR #53, main 불변.

## 근거
- [영웅 설정 현행 SDD](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc)
- [REQ-HERO-SETTING-001 역사](https://app.notion.com/p/42ac68f5db4c8160b39eccb19556bc24)
- [PLAN-07](https://app.notion.com/p/42ec68f5db4c8182b30bc3cbf1b9e25d)
- [COMMON-HERO-001](https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79)
- [PLAN-04-07](https://app.notion.com/p/42cc68f5db4c816fa577fb4250f6af23)
- [TEST-001](https://app.notion.com/p/418c68f5db4c818c9ab2de5773027a13)
- [CR-V3-NAV-001](https://app.notion.com/p/42ec68f5db4c815ba4dbcaf59e2db9a7)
- [UX-07-02 v0.2](https://app.notion.com/p/42fc68f5db4c8173be05e7d2d313acec)
