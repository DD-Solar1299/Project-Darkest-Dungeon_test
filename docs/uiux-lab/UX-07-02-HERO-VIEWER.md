# UX-07-02 — 영웅 뷰어 V3+ 정보·시각화 화면 v0.2

2026-12-07 사용자 정정 반영. Draft / 사용자 시각 검토 대기. 현행 CR-V3-NAV-001 R001 C05/C06 및 NAV-MATRIX-001 NM-A06 R002 B(NM-009 승인)가 기존 PLAN-07-04의 V3 이후 배치보다 우선. V1/V2 동결 범위 및 기존 ID/AC/TV/P0~P2/제품 코드 불변. v0.1은 V1/V2 역사 및 검증 참조로 보존, V3+ 신규 UI로 재사용 금지. 기존 명칭 '기본·확장'은 현행 V3+ 설계 제목에서 제거.

## 현행 책임 분리

| 기능 | V3+ 담당 |
| --- | --- |
| 영웅/스킨 선택, 이미지/Spine/FX, Skill/Action/Animation, 시간 재생 및 표시, 설명, 관련 데이터/파일 | 영웅 뷰어 |
| 가상 구성 입력·능력치 계산, 원본 스킬 정보 | 영웅 구성 |
| 전투 사용/대상 위치 표시(정적 범위 UI 포함), 유효 대상 판정, 양 진영 1~4열, 파티 이름 매칭, 피해·회복/잔여 HP, 실행·임시 전투 상태/Reset | 분석 및 연구 > 전투 시뮬레이션 |
| 실제 파티 정의·스토리·관련 자료 조회 | 영웅 도감 |
| 실제 원본 변경 | 불가, Workspace만 별도 승인 |

C05: 독립 확장 화면 제거, HV-RANGE001~003 / HV-RESULT001~002 / HV-PARTY001 및 관련 기존 수락 조건 계승. 확장 UI 삭제는 V3+만; V1/V2 원문·계약·제품 동결. 기존 스킬 원본 정보 조회는 유지하되 별도 범위 시각화/전투 판정 UI 재신설 금지. CS-002/004/005/006/007/022 및 C06 참조. CS-017 단계별 지원 및 기술 게이트 유지. V3+ 메뉴는 승인 문서의 현재 명칭 '분석 및 연구'(10/55). 사용자 표현 '분석 및 통계'는 같은 이동 목적을 지칭하지만 정식 명칭 변경은 이번 범위 아님.

## HV-WF-R02 현재 화면
```text
[Hero 검색 / Roster Dropdown / Source / 이전·다음 / 목록]
[Skin Dropdown / default_skin_id / 정확 RecordRef]
┌─ 공통 Preview ───────────┬─ Skill / Action ───────────┐
│ 실제 Spine / 이미지 / FX │ 전투·야영 스킬 / 레벨     │
│ Play Pause Stop Reset    │ 실제 Action/Animation     │
│ Seek / Loop / Speed      │ 설명 / 조건 / 관련 정보   │
│ Pan Zoom Fit Flip Bone   │ 관련 작업 > 전투 시뮬레이션│
└──────────────────────────┴───────────────────────────┘
[Basic / Source / Raw / Localization / User Changes / Related / FileRef]
[Workspace Import preview / Status]
```
NM-009 V3+ 전투 관련 문맥에서만 조건부 직접 진입. 정확 RecordRef/Source/record 및 index revision, 지원 route와 권한/미저장 보호 확인. 전투 시뮬레이션에서 선택 영웅 불러오기, 자동 실행·저장·가상 상태 역전파 금지. 미지원/누락/stale 시 현재 화면 유지 및 사유. 바로가기 노출 최소화 R004: 관련 작업 문맥 내 링크 후보, 상시 확장 버튼 아님. 실제 Route ID/DTO/fixture·Back 이관 상세는 Plan/Verify. HTML은 support 시나리오에 따라 모의 intent만 출력, 실제 record revision 미검증 명시, 전환/실행 없음.

## 다른 화면 연동
- UX-07-03: V1/V2 Viewer 전달 역사 유지; V3+ 전투용 BuildSnapshot은 CS에서 가져오기(C06/NM-010). 영웅 구성의 기본/사용자/Save 및 검증 능력치 계산 유지. 직접 버튼 추가는 승인 안 됨.
- UX-07-04: V1/V2 Viewer 파티 매칭 역사 유지; V3+ 도감 파티 정의 조회 유지, 실제 배치·이름 매칭 CS 전담. 자동 전투 진입·버튼 추가 없음.
- UX-05 V1 AppShell 9/51 유지. V3+ 10/55 별도, 본 HTML은 간략 대분류 표시만.
- UX-07-05 스킨은 공통 Preview 재사용, 전투 시뮬레이션 기능 없음.

## 산출물 / 확인
[현행 V3+ HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8a45a07b0796752419d947c285189361e1cba683/docs/uiux-lab/hero-viewer.html) · 3 합성 영웅, 공통 Preview·Skill/Action·상세 정보·조건부 NM-009. 독립 상태 모델 15/15 및 JS 구문 검사 통과. 기존 확장/범위/배치/결과 UI 제거 확인. 실제 브라우저/Qt/Spine/파일/지원 route/record revision/UAT NOT_RUN. 기존 제품 코드/main/SDD/Plan/AC/TV 변경 없음.
[V1/V2 역사 v0.1 HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d9b265b79027cf31837080c7864338df3f050163/docs/uiux-lab/hero-viewer.html) · [v0.1 설계 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d9b265b79027cf31837080c7864338df3f050163/docs/uiux-lab/UX-07-02-HERO-VIEWER.md) (기존 39/39 합성 검사 기록 보존, V3+ 현행 아님).

## 근거
- [CR-V3-NAV-001 R001 C05/C06](https://app.notion.com/p/42ec68f5db4c815ba4dbcaf59e2db9a7)
- [SDD-V3-CS-001](https://app.notion.com/p/42ec68f5db4c819882f8fa338fd9202c)
- [SDD-V3-NAV-001](https://app.notion.com/p/42ec68f5db4c8129ae7bdd2addd4d5ce)
- [NAV-MATRIX-001 NM-009 / R004](https://app.notion.com/p/42ec68f5db4c815d99cdcc2f99529ccb)
- [PLAN-07-04 V1/V2 역사 기준](https://app.notion.com/p/42ec68f5db4c8182b30bc3cbf1b9e25d)
