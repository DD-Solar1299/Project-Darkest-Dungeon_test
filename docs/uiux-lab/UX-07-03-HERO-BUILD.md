# UX-07-03 — 영웅 구성 Hero Build v0.1

## UX-07-07 통합 검수 후 적용 주의 (2026-12-07)

본 개별 HTML은 독립 합성 화면의 역사 자료이며 실제 제품 화면 연동이 아님. V1/V2 Viewer 전달·파티 매칭 표현은 기존 역사 계약 참조용. V3+에서는 CS가 구성 데이터를 가져오며(NM-010), 카드 이외 동일 목적 버튼 반복 금지(R004), 일반 route 이동의 미저장 draft 폐기 금지(PLAN-05-04). 작업 교체/종료의 저장·폐기·취소는 별도. 현행 통합 선택/복귀/상태 계약은 [UX-07-07](https://app.notion.com/p/42fc68f5db4c81b68dc4d95b423d0c7d) 및 [GitHub 통합 검수](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/acd48b2a7ef4cb8452cff517f45fa3a3cb2192b3/docs/uiux-lab/UX-07-07-HERO-INTEGRATION.md) 우선.

## 2026-12-07 — V3+ 책임 정정 (CR-V3-NAV-001 C05/C06, NM-009)

V1/V2 기존 계약 및 이력 유지. V3+에서는 영웅 뷰어 독립 전투 확장 화면 폐지. 전투 위치/사용·대상 범위 UI, 유효 대상 판정, 파티 배치/이름 매칭, 피해·회복·잔여 HP 및 실행은 분석 및 연구 > 전투 시뮬레이션 전담. 영웅 구성의 가상 입력·능력치 계산·원본 스킬 정보와 도감의 파티 정의 조회는 유지. CS가 영웅/몬스터 구성 데이터 및 정확 참조/revision을 가져오며 가상 전투 상태를 역전파하지 않음. 기존 Viewer 전달/파티 매칭은 V1/V2 범위의 역사 참조. V3+ 별도 직접 버튼 신규 승인 아님. [현행 UX-07-02](https://app.notion.com/p/42fc68f5db4c8173be05e7d2d313acec) · [CR C05/C06](https://app.notion.com/p/42ec68f5db4c815ba4dbcaf59e2db9a7).

2026-12-07 · Draft / 사용자 시각 검토 대기. SDD-HERO-BUILD-001, REQ-HERO-BUILD-001, COMMON-HERO-001, PLAN-07-05, PLAN-04-07, TEST-001 기준. HB-C04/05/07, HC-C03, HERO-010, HB-U03 DEC-01~03 및 기존 요구사항 27개·우선순위 유지. UX-04 정확 토큰, UX-05 간략 AppShell, UX-06 CS/CB/CD/CN/CU, UX-07-02 BuildSnapshot/Viewer 경계 재사용. Figma 보류, SDD V1~V3 동결, 제품 소스/AC/TV/40모듈·97간선/게이트 변경 없음.

## HB-WF-01 전체 배치
```text
[Hero Selector (Roster / 이름 / Source)] [RecordRef]
[기본 데이터 | 사용자 구성 | 게임 Save] [Viewer 전달]
┌─ 능력치/저항력 ──────────────┬─ 가상 구성 ──────────────────┐
│ 영웅 Lv / 무기 / 방어구      │ 전투 스킬 + 레벨 / 범위       │
│ 정상 계산 | 직접 입력       │ 야영 스킬 / 별도 조건         │
│ 항목 | 기본 | 계산 | 직접    │ 장신구 / 전용 / 세트          │
│ 8 능력치 + 8 저항력         │ 기벽 / 질병 / 적용 효과       │
│ 관련 건물 / 설명 / CD       │ 부여 가능 효과 / 특수 기제    │
└──────────────────────────────┴──────────────────────────────┘
[사용자 구성 선택 / 명시 저장 / 다른 이름 / 복제 / 삭제]
[비교] [공유 Import preview] [공유 Export preview]
[원본 태그 / 초기 추천 및 분석 / 사용자 역할군·해시태그]
```
CS exact RecordRef 및 Source 유지, 동일 ID 다른 출처 자동 병합 금지. 전체 목록 중복 금지. 3모드 내부 Segmented Control, 새 sidebar 없음. 기본/Save는 읽기 전용, 사용자 구성의 가상 draft만 변경. 기본→새 사용자 구성, Save→명시 가상 복사. 시각 후보: 1920/1280/800 프레임, UX-05 240/56 sidebar·48/32 bar, 좌우 1.15:1, gap12, 좁은 폭 단일열. 실제 화면/DPI/배율/키보드/장문 검증 필요.

## HB-WF-02 기존 요구사항 매핑
| ID | 우선순위 | 화면/동작 |
| --- | --- | --- |
| HB-001 | P0 | 레벨·무기·방어구 독립, 8 기본 스탯(Max HP, DMG 범위, Protection, DODGE, SPD, ACC, CRIT, Virtue Chance) 및 8 저항(Stun, Debuff, Move, Blight, Disease, Bleed, Deathblow, Trap) |
| HB-002 | P0 | 전투/야영 구분, 실제 스킬·레벨/아군 1~4열·대상 진영·단일/다중/자신/무작위·조건, 야영 별도 비용/조건 |
| HB-003 | P0 | 일반·전용 장신구 가상 장착·해제, 정확 ref 및 조건/효과/링크 |
| HB-004 | P0 | 세트 충족/불충족/미확인, 실제 효과/근거 |
| HB-005 | P0 | 기벽·질병·효과 가상 적용/해제, 현재 적용 중과 부여 가능 효과 분리; 기절/출혈/중독/표식/이동 |
| HB-006 | P0 | 검증된 최종값/기본값·근거, immutable BuildSnapshot과 스킬 범위/대상 유형 Viewer 전달 |
| HB-007 | P1 | 장비/스킬 강화·치료·스트레스 해소의 실제 건물/비용/회복량/조건/제한/링크 |
| HB-008 | P1 | 전역 기본 + 화면 override 우선, Hover/Click/Pin/ESC 및 OFF 클릭, 실제 존재 필드만 |
| HB-009 | P0 | 기본/사용자/Save 내부 모드, 슬롯→클래스→고유 캐릭터 |
| HB-010 | P1 | Save 추출 가능한 이름/ID/레벨/XP/현재 HP/Stress/장비/스킬/장신구/기벽/질병/효과/스킨/특수 상태, 저장값/계산 구분, 가상 복사 |
| HB-U01 | P1 | 역할군 5종 복수, 주력/보조/추천열, 사용자 초기 추천 17명 원문 보존, 공식/분석/사용자 분리, 하단 해시태그 |
| HB-U02 | P1 | 원본/분석/사용자 태그 분리, 사용자 CRUD·명시 저장 A11/I11 |
| HB-U03 | P1 | 복수 독립 앱 구성 CRUD, .ddbuild.json preview·명시 저장/공유, 부분 저장과 오류 분리 |
| HB-U04 | P1 | 동일 정확 영웅 기본↔사용자/사용자↔사용자 비교 및 변경/단위/근거/미확인 |
| HB-U05 | P1 | 정상 계산/직접 변경 모드, override 초기화/정상 복귀, 원본·실제 모드 불변 |

정상 계산은 A06/D03 검증 결과만; 실제 0, null/미확인, 오류, 미지원 분리. 직접값은 별도 표시, 계산/저장값에 합성하지 않음. 샘플은 17 scalar 필드(DMG min/max 한 항목)로 표시, 실제 범위·단위·계산/적용 순서 미확정. 기본 레벨/장비/스킬 선택은 가상 draft, 실제 가격/성장 및 적용 공식 생성 금지. 레벨 1~6/강화 0~4/스킬 1~5는 합성 선택 후보만, 실제 레코드별 지원 목록으로 대체. 원문 관측 노상강도 무기 코드0 금화750, divine_grace lv0 4 5, block_guard는 입력 증거만. 효과 중첩/상호배제·건물·세트 조건 미검증. 샘플 스킬 범위는 고정 합성 표현이며 실제 레벨/스킬별 규칙 미연동.

## HB-WF-03 Save 및 모드 전환
Save 별도 Data Sources 아님. 슬롯→클래스 exact ref→고유 캐릭터 ID, 상위 변경 시 하위 초기화, 출처 불명 임의 연결 금지. 파싱 실패≠정상 빈, 현재 HP≠Max HP, 실제 0 유지. 저장값과 계산값 구분. 가상 복사 시 확인된 입력만, 원본 Save 수정 금지. 샘플 두 슬롯/동일 클래스 두 캐릭터/출처 불명/실패; 실제 DSON/Save 필드 미연동. 가상 복사는 합성 레벨만 전달하고 장비·스킬 등 미확인 입력은 PARTIAL로 보존(빈 배열은 미확인 표시 동반, 미보유 단정 금지). Viewer의 Save 직접 전달은 읽기 전용 모의 snapshot으로 분리, 원본/가상 draft 변경 없이 정확 캐릭터와 저장값을 전달하되 실행 차단. 실제 불변 Save 참조/검증 필요. 미저장 이탈/다른 구성 로드 전 폐기 또는 취소, 명시 저장 후 이동. 기본/Save 모드 전환 시 새 가상 draft 초기화 후보. 앱 상태 복원/정확 이탈 계약 제품 검증 필요.

## HB-WF-04 사용자 구성 / 공유 / 비교
DEC-01 P02→A11→I11 앱 전용 구성 저장·공유, P02→A06 별도 조회/가상 계산/비교/참조 해석. A06→A11 금지. DEC-02 UTF-8 단일 .ddbuild.json. DEC-03 구조 유효 미해결 참조 부분 저장 허용, 영향 기능 차단; 형식/안전/버전 위반 거부. 저장명+독립 ID/revision, 명시 저장/다른 이름/복제/삭제 확인, expected revision 충돌 기존 정상본 유지. Export preview는 사용자 선택 목적지, 제외 정보, 충돌/승인 지문 검증 후 별도 명시 쓰기, A1 안전 실증. 실제 원본/Save/Workspace/registry/Custom Mod/문서 Export와 분리, MCP/온라인 서버 제외. 로컬 ID를 portable ref 권위로 사용 금지, 계정·캐릭터 개인정보/원본 이미지·절대경로·실행 코드/계산값 기본 제외.
샘플은 메모리 CRUD, 세션 재진입, 복제/충돌 순수 모델, 합성 Import 정상/PARTIAL/오류, 후보 JSON preview(실제 schema/portable ref·파일 쓰기 검증 아님). 미해결 공유 출력은 보존 계약 미검증으로 샘플에서 제한(부분 저장 승인 유지). 실제 파일 가져오기/내보내기 및 영속성 없음. 비교는 exact hero, 가상 장비·스킬·장신구·기벽·질병·효과·특수 상태와 각 필드, 검증된 비교/직접값 차이 구분. 미확인 차이는 미확인. 기본값은 별도 참조이며 샘플은 계산값 비교를 미검증으로 유지.

## HB-WF-05 특수 메커니즘
| ID | UI 계약 |
| --- | --- |
| SM-001 | 실제 근거/관련 ref 탐색 |
| SM-002 | 확인 존재만 기제 패널, 미존재 숨김, 탐색 실패 안내 |
| SM-003 | 복수 독립 기제 |
| SM-004 | 형태·태세·자원·단계·현재 상태 |
| SM-005 | 실제 발동 조건·제한 |
| SM-006 | 지원 상태만 가상 변경 |
| SM-007 | 검증된 최종 스탯 연동 |
| SM-008 | 검증된 사용 가능 스킬 연동 |
| SM-009 | 상태·근거 immutable snapshot 전달 |
| SM-010 | 동일 ref 도감 배경/스토리/전용 콘텐츠 연결 |
| SM-011 | Base/Mod 동일 근거 기준 |
| SM-012 | 탐색 불가/지원 불가/미확인 별도, 임의 계산 금지 |

전부 P2. 샘플 존재/미존재/탐색 미확인, 두 합성 기제(상태 입력과 지원 불가), 도감 링크 intent. 실제 특수 상태·효과·계산 미연동. 메커니즘 게임 동작은 Build, 배경은 Codex. 일반 효과/특수 이벤트와 분리. 사용자 역할군/태그는 별도 앱 메타데이터, 원본/분석/사용자 구분 및 정확 ref, 사용자 태그 추가/수정/삭제 예시; 샘플 즉시 메모리 반영, 제품 명시 저장 유지.

## HB-WF-06 Viewer 및 상태 계약
BuildSnapshot immutable ref/build revision/input record,index revision/generation, 최종 스탯·직접값·효과·스킬 범위/대상 유형·특수 상태·evidence/verification. 변경 시 stale 및 재검증, 기존 전투 임시 상태 자동 역저장 금지. 부분 구성과 미검증 규칙은 영향 실행 차단. 샘플 snapshot은 UNVERIFIED 입력 전달 의도, 실제 Viewer 전환/계산 없음. P02 A06/A09/A11 독립 호출, 기존 A06→A04/A08/A07(read)/A12/D03 등 허용 간선 유지. 실제 Workspace 편집 A13, Custom Mod A17, 문서 A18 별개. 공통 설명/Raw/Localization/Source/User Changes/Related 및 RO 데이터 표시. 실제 화면 로딩/부분/오류/빈/stale 계약은 UX-06/PLAN-05-09; 샘플 일부 상태만 시연.

## 산출물 및 검증
- [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/be357ac667c5e86105557b769d5ac95ab3ef02c9/docs/uiux-lab/hero-build.html) · 합성 영웅 3종/Save 4캐릭터, 두 패널, 3모드, 정상/직접, 가상 구성, 메모리 저장·비교·공유 preview, 역할/태그·특수 상태·Viewer intent.
- 순수 상태 모델 46/46 통과: base default and 8 stats (DMG range) plus 8 resistances; same ID distinct sources; base read-only; independent levels; virtual trinket; virtual remove; active effects independent of skill selections; unverified final not inferred; direct zero distinct from unknown; invalid numeric blocked; normal mode excludes override; reset override; explicit save revision1; saved copy immutable; revision conflict preserves saved; revision advances; duplicate independent ID; duplicate edits isolated; delete only selected app record; load exact build; compare same exact hero; different source compare blocked; direct delta labeled by both kinds; unknown not zero delta; slot change clears children; same class distinct character IDs; save stored HP zero; save read-only; copy separates stored HP; unresolved save not copied; partial preserves unresolved; partial explicit save; invalid import preserves previous; share omits local ref and save identity; snapshot unverified execution blocked; snapshot current accepted; stale snapshot rejected; mechanism discovery states; metadata separated from draft; override hover off; click works off; pin leave remains; escape unpins; Save copy retains unknown equipment and skills; Save Viewer snapshot keeps RO mode and stored zero; Save snapshot stale after selection. JS 구문 통과. 실제 브라우저/Notion embed/Qt/DPI/접근성/영속성/파일 안전성/Save/게임 공식/서비스/UAT NOT_RUN. 제품 AC/TV 및 SAVE01~09 상태 변경 없음.
- P0 7개 / P1 8개 / P2 12개(27개 기존 요구사항 매핑). 사용자 시각 승인 대기. 상세 배치·레벨 후보·직접값 입력·초기 모드 전환/미해결 공유 preview 제한은 초안. 정확 공유 schema/엔진/버전·공식/게이트 미확정. 다음 UX-07-04 영웅 도감. Draft PR #53 유지, 제품 main 불변.

## 근거
- [SDD-HERO-BUILD-001](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c)
- [REQ-HERO-BUILD-001](https://app.notion.com/p/42ac68f5db4c81d2a202d4406c6829a9)
- [COMMON-HERO-001](https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79)
- [PLAN-07](https://app.notion.com/p/42ec68f5db4c8182b30bc3cbf1b9e25d)
- [PLAN-04-07](https://app.notion.com/p/42cc68f5db4c816fa577fb4250f6af23)
- [TEST-001](https://app.notion.com/p/418c68f5db4c818c9ab2de5773027a13)
- [UX-06](https://app.notion.com/p/42fc68f5db4c81518b66c9e019e8b1a7)
- [UX-07-02](https://app.notion.com/p/42fc68f5db4c8173be05e7d2d313acec)
