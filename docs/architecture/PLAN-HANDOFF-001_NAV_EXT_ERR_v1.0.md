# PLAN-HANDOFF-001 — 바로가기·확장·오류 관리 통합 인계 — v1.0

Notion: https://app.notion.com/p/42fc68f5db4c812b92e8fad04db876ad

## 1. 목적 및 현재 상태

2026-12-07 KST. PLAN-HANDOFF-001은 바로가기(NAV), 확장 관리(EXT), 오류 관리(ERR) 3개 사용자 승인 범위의 통합 입력 문서다. 새 요구사항을 발명하거나 기존 승인 계약을 재승인하지 않는다. 상태: READY\_FOR\_PLAN\_WITH\_OPEN\_TRACE\_VERIFY. 기존 V1 구현 범위 및 Plan/Tasks 동결, V2\~V6 미착수 승인 변경 직접 반영, 버전별 상세 Plan/Tasks/Implement/Verify 순차. 제품 시험 NOT\_RUN(이번 정합화). 7 기술 위험/RIGHTS 및 기존 보류 게이트 유지. GitHub는 docs/plan-01-traceability만.

## 2. 권위 및 기준선 정합화

| 영역 | 현행 승인 원문 | 상태 및 처리 |
| --- | --- | --- |
| NAV | <mention url="https://app.notion.com/p/42ec68f5db4c815d99cdcc2f99529ccb">NAV-MATRIX-001 — 소분류 간 연결 관계 매트릭스 — v0.1</mention> / [NAV](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7636e6f17b83a75ea671eaf2348e8ab83b08eb45/docs/architecture/NAV-MATRIX-001_NM-A06_R002_NM-A07_R001.json) / [NAVSYNC](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/9ca7b1d309e7df96d160dfd4be9454448585f475/docs/architecture/NAV-MATRIX-001_NM-A07_R002_Sync_Check.json) | A\~D 4/4 승인, 기존 Notion 16/16 동기화 확인 기록, 109 관리 ID/130 세부 방향/6 alias, 19+1 직접 이동 승인. 8개 보류 및 실제 route OPEN |
| EXT | <mention url="https://app.notion.com/p/42ec68f5db4c8129ae7bdd2addd4d5ce">SDD-V3-NAV-001 — V3 메뉴 및 기능 연계 — v1.0</mention> / [EXT1](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f502e3b25c960d902c02cdee087d5754f22b7a03/docs/architecture/INV-V3-CR-EXT-001_R001_Change_Set.md)  • [EXT](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/aa47646840a7a76cf5aca6cbe1a9c87bbec1339b/docs/architecture/INV-V3-CR-EXT-001_R002_Formal_Baseline_Delta.json) | R001 사용자 계약, R002 정식 6 REQ/6 AC/5 TV, 이전 259/359/136 역사 |
| ERR | <mention url="https://app.notion.com/p/42ec68f5db4c810191e2e6e29434aa86">CR-V2-ERR-001 — 버전별 통합 오류 관리 확장 — v1.0</mention> / [ERR](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/80cc6282d2f513a2fa0e8e2db226565bd4ce0509/docs/architecture/CR-V2-ERR-001_R001_Change_Set.md) | 기능 범위 확정, V2/3/4 현행 정의 보완. 개별 추적/시험 상세 잔여, 신규 공식 ID 없음 |

기존 Master Inventory에는 NAV 승인 반영과 EXT R002가 있으나 ERR 개별 통합 항목이 없었음. 본 인계로 누락된 ERR 계약과 추적 참조를 추가한다. 이전 V3 논리 Plan 및 오류 확장 문구의 259/359/136은 당시 수량; 최신 FIX-30 + EXT R002 + 승인 overlay = 265/365/141(활성 140/보류 1), NAV 22/32/15, P0 121/P1 135/P2 9. 이번 NAV/ERR은 기존 ID 보완으로 수량 변화 0. V1 9/51, V2 9/49, V3 10/55(도감 9, 원본 조회 11 내부, 연구 6, 도구 5), V4\~6 새 메뉴 수 미확정. V4 96/96/40, V5 35/35/17, V6 24/24/14 유지. MP-06 원래 159 menu occurrences는 역사; 현행 155=51+49+55. 실제 Route와 컴포넌트 수는 별도 검토.

## 3. 버전별 승인 계약

| 버전 | NAV | EXT | ERR |
| --- | --- | --- | --- |
| V1 | HC-006/D-11 5개 및 기존 공통 이동 | EL-01\~15 / CG-R01/02 기존 유지; 신규 EXT 소급 금지 | LG-01\~22 기존 검출/기록/미해결/이동 유지; V2 Home 확장 소급 금지 |
| V2 | A: 몬스터5/골동품4/던전5/마을5, C 문맥 이동 | 기존 모드 생성 제작자 가이드 및 자원 관리자/모드 내보내기 문맥 링크(R005) | Home 유형별 미해결 집계/목록/관련 화면 이동/자동 갱신/상태바·로그 동기 |
| V3 | B: 영웅 뷰어→CS 조건부; C/D 및 A 계승 | 설정 내부 4종 관리, 외부 링크 ON, 외부/내부 애드온·사용자 등록 가이드 각각 OFF, 유효+활성 Home | 충돌/누락 의존성·참조/로드 순서 분석·해결 추천·선택/일괄 재검사·전후 비교·승인 기반 수정 |
| V4 | 기존 전문 편집/창작 연결 계승 | 기존 확장 관리 지원 범위 계승; 별도 새 기능 없음 | AI 생성 데이터 유효성·충돌·해결 추천·생성/수정 결과 검증, 기존 Home 연결 |
| V5/V6 | 지원 범위 계승, 기존 연구/도구/설정 우선 | 기존 관리 재사용, 실제 엔진/외부 I/O 승인과 별도 | 신규 기능 오류 통합 원칙만, 세부 범위는 보류 |

## 4. 통합 정합화 — 책임 및 충돌 방지

| 항목 | 확정 계약 조합 | Plan 인계 및 범위 제한 |
| --- | --- | --- |
| 내부 바로가기 vs 외부 링크/실행 | NAV exact RecordRef·capability; EL HTTP/HTTPS 및 사용자 명시 클릭; 외부 애드온 유효 경로+명시 실행 | 내부 route resolver와 외부 실행/브라우저 intent를 분리. 외부 실행은 내부 Back 이력으로 간주하지 않음(설계 제안). 신규 호출 간선 승인 아님. |
| 선택적 확장 노출 vs 오류 노출 | EXT 유효+활성일 때 Home 표시, 숨김 공간 미점유; ERR 미해결 상태는 로그 레벨/삭제와 별도 | 사용자 숨김/비활성으로 기존 오류가 자동 해결되지 않도록 설계. 비활성·미등록 자체를 오류로 단정 금지; 확장 실패의 오류 분류·집계 적합성 Plan 결정. |
| Home/상태바/로그 중복 | LG-10\~12/22, COM-V2-19, NM-109 | 같은 오류 상태/식별 기준 소비, 별도 오류 저장소 금지. 기존 Home 모드 완료 집계와 오류 집계 의미 분리. Warning은 Error 수에서 분리. |
| 오류 상세 이동 vs 임의 대상 선택 | NAV C, NM-028/109, LG-09, CL-02-03 | 관련 화면/파일/RecordRef의 존재·지원 확인, 없으면 사유 안내. 정확 오류 행/대상 유지, V1 범위는 기존만. Home 오류와 Export 오류는 출발지 구분. |
| 해결 추천 vs 실제 변경 | ERR V3 AMM/BAA, V4 AIC; NAV 이동 권한 없음 | 분석/제안/미리보기/승인/Workspace 쓰기/재검사 분리. AI 추천만으로 해결 처리 금지, 로그 삭제도 해결 아님, 검증 통과와 실제 게임 인식 구분. |
| 내부 애드온 vs 공통 서비스 보호 | EXT AC30/TV13, 원본4종/Save RO, WorkspaceService 단일 쓰기 | 호환성/권한 불명 차단, 내부 API/격리/패키지/권리 구체화 별도. 애드온 등록 자체가 원본 쓰기·자동 실행·권한 상승 승인 아님. |
| 사용자 가이드 vs 기본 도움말/제작자 가이드 | EXT AC31/TV15, CG-R01/02, V2 RES R005 | 선택 사용자 등록 가이드만 기본 OFF. 기존 도움말 및 제작자 가이드/MTL 유지. 외부 링크는 HTTP/HTTPS, 로컬 문서는 가이드 종류에서 별도 검증. |
| 작업 상태 및 실패 | Result OK/PARTIAL/ERROR/CANCELLED; LG 오류 상태 및 Task 상태 분리 | 취소/미지원/빈 결과를 일괄 오류 처리하지 않음. 이미 commit 결과를 취소/복구 성공으로 표시 금지. 오류 원인 해소 검증 후 해결. |
| 메뉴/버전 호환 | NAV D + EXT AC28/31 TV15 | V3 10/55, 확장 관리는 설정 내부 및 조건부 Home, ERR Home은 새 대분류 아님. 저장 route/Favorite/Pin은 실제 ID 확인·백업·승인·복구; 임의 변환 금지. |

위의 조합은 승인된 요구사항의 책임 경계를 정리한 것. 구체 API, 권한 모델, UI 노출 위치, 오류 ID/중복키·상태 전이·재검사 fixture는 Plan 산출물 후보이며 정식 신규 계약 또는 구현 완료 아님.

## 5. EXT 정식 추적 — 기존 6 REQ/6 AC/5 TV 재사용

| REQ | 정식 정의 | AC | 정식 수락 조건 | TV |
| --- | --- | --- | --- | --- |
| V3-NAV-017 | 설정 내부에서 외부 링크·외부 애드온·내부 애드온·사용자 가이드 관리 | V3-NAV-AC27 | 등록/수정/삭제/분류/정렬/개별 표시 및 활성화 저장 | V3-NAV-TV11, V3-NAV-TV14 |
| V3-NAV-018 | 외부 링크 기본 ON, 나머지 세 종류 각각 기본 OFF | V3-NAV-AC28 | 초기 상태 확인; 유효 등록 및 활성화 모두 충족 시 선택 섹션 표시; 숨김 시 공간 미점유 | V3-NAV-TV11, V3-NAV-TV15 |
| V3-NAV-019 | 외부 애드온은 별도 실행 도구 등록 | V3-NAV-AC29 | 유효 경로 및 사용자 명시 실행; 실패 안내; 자동 실행 없음 | V3-NAV-TV12 |
| V3-NAV-020 | 내부 애드온은 프로그램 확장 모듈 등록 | V3-NAV-AC30 | 호환성/권한 확인 실패 시 실행 차단; 원본 직접 변경 금지 | V3-NAV-TV13 |
| V3-NAV-021 | 사용자 가이드는 웹/로컬 문서 등록 및 조회 | V3-NAV-AC31 | 유효한 대상만 표시; 기존 기본 도움말/제작자 가이드 영향 없음 | V3-NAV-TV11, V3-NAV-TV15 |
| V3-NAV-022 | 비활성화 시 데이터 유지 | V3-NAV-AC32 | 재활성화 및 재시작 후 등록값/순서/숨김 복원 | V3-NAV-TV14 |

EL-01\~15 및 CG-R01/02 유지. EL 기본 URL 미등록이면 숨김, 사용자 숨김 우선, 언어 변경에도 설정 보존, HTTP/HTTPS, 브라우저 실패 안내/복사, 자동 접속 없음. 신규 EXT는 V3 이후 적용. R001 E/T는 정식 R002와 중복 발급하지 않는다.

## 6. ERR 개별 추적 보강 — 기존 공식 ID 참조

V1 LG-01\~22 및 UI-MASTER-001, PLAN-02-06 ERR-AC01\~08, COM-AC 기존 조건 유지; V2 COM-V2-19는 임시 그룹 번호(신규 공식 ID 아님). V2 Home 오류 확장 조건: 동일 미해결 원인·대상 1건, 발생/해결 자동 동기, 로그 삭제로 해결 금지, 상세 이동, 경고 분리 및 원본 불변. V2 개별 REQ/AC/TV 전수 의미 대조는 OPEN.

아래 V3 16개/V4 3개는 현행 승인 도메인 문서가 직접 열거한 기존 REQ이며 정식 baseline의 AC 및 영역 TV 관계를 재조회했다. 표의 직접/활성 및 조건부 관계는 기존 범위에 한정. 오류 확장 조건을 독립 검증할 시나리오 및 fixture, 각 AC의 완전한 의미 매핑은 Plan/Verify; 이 표 자체가 신규 정식 AC/TV 또는 역할 간선은 아니다.

| V3 REQ | 기존 AC | 활성 영역 TV | 조건부 영역 TV | 오류 연계 범위(그룹) |
| --- | --- | --- | --- | --- |
| V3-AMM-003 | V3-AMM-AC03, V3-AMM-AC26 | V3-AMM-TV03, V3-AMM-TV09 | — | 원인/분석·해결 후보·재검사 그룹 |
| V3-AMM-004 | V3-AMM-AC04, V3-AMM-AC27 | V3-AMM-TV04, V3-AMM-TV05, V3-AMM-TV06, V3-AMM-TV07 | — | 원인/분석·해결 후보·재검사 그룹 |
| V3-AMM-007 | V3-AMM-AC07, V3-AMM-AC28 | V3-AMM-TV08, V3-AMM-TV09 | — | 원인/분석·해결 후보·재검사 그룹 |
| V3-AMM-008 | V3-AMM-AC08, V3-AMM-AC26 | V3-AMM-TV03, V3-AMM-TV08, V3-AMM-TV09 | V3-AMM-TV08 | 원인/분석·해결 후보·재검사 그룹 |
| V3-AMM-011 | V3-AMM-AC11, V3-AMM-AC29 | V3-AMM-TV10, V3-AMM-TV16 | V3-AMM-TV10 | 원인/분석·해결 후보·재검사 그룹 |
| V3-AMM-021 | V3-AMM-AC21 | V3-AMM-TV03, V3-AMM-TV07 | — | 원인/분석·해결 후보·재검사 그룹 |
| V3-AMM-022 | V3-AMM-AC22, V3-AMM-AC33 | V3-AMM-TV15 | — | 원인/분석·해결 후보·재검사 그룹 |
| V3-AMM-024 | V3-AMM-AC24, V3-AMM-AC34 | V3-AMM-TV15, V3-AMM-TV16 | V3-AMM-TV16 | 원인/분석·해결 후보·재검사 그룹 |
| V3-BAA-001 | V3-BAA-AC01, V3-BAA-AC27 | V3-BAA-TV01 | — | 선택·일괄 후보/미리보기·검증·승인·복구 그룹 |
| V3-BAA-002 | V3-BAA-AC02, V3-BAA-AC27 | V3-BAA-TV01 | — | 선택·일괄 후보/미리보기·검증·승인·복구 그룹 |
| V3-BAA-013 | V3-BAA-AC13, V3-BAA-AC33 | V3-BAA-TV11, V3-BAA-TV13 | — | 선택·일괄 후보/미리보기·검증·승인·복구 그룹 |
| V3-BAA-018 | V3-BAA-AC18, V3-BAA-AC33, V3-BAA-AC36 | V3-BAA-TV13, V3-BAA-TV11 | — | 선택·일괄 후보/미리보기·검증·승인·복구 그룹 |
| V3-BAA-019 | V3-BAA-AC19, V3-BAA-AC36 | V3-BAA-TV07, V3-BAA-TV13 | — | 선택·일괄 후보/미리보기·검증·승인·복구 그룹 |
| V3-BAA-020 | V3-BAA-AC20, V3-BAA-AC37 | V3-BAA-TV14, V3-BAA-TV18 | V3-BAA-TV18 | 선택·일괄 후보/미리보기·검증·승인·복구 그룹 |
| V3-BAA-022 | V3-BAA-AC22, V3-BAA-AC38 | V3-BAA-TV16, V3-BAA-TV15 | V3-BAA-TV15 | 선택·일괄 후보/미리보기·검증·승인·복구 그룹 |
| V3-BAA-023 | V3-BAA-AC23, V3-BAA-AC39 | V3-BAA-TV17 | — | 선택·일괄 후보/미리보기·검증·승인·복구 그룹 |
| V4 REQ | 기존 AC | 직접 TV | 조건부 TV | 원래 기능 |
| --- | --- | --- | --- | --- |
| V4-AIC-007 | V4-AIC-AC07 | V4-AIC-TV02 | — | 생성 결과 매핑 및 형식 검토 |
| V4-AIC-009 | V4-AIC-AC09 | V4-AIC-TV03 | V4-AIC-TV05 | 게임 데이터 및 밸런스 검증 연계 |
| V4-AIC-012 | V4-AIC-AC12 | V4-AIC-TV02, V4-AIC-TV04 | — | 대량 생성 작업 및 실패 처리 |

근거: [V3](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/878498e61c8598ddeaf5533e02a68b434d3272f9/docs/architecture/INV-FIX-30_V3_Final_Requirements_Baseline_v1.0.json) · [V4](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e30d3aa3274569713a2521044056cb7f5d86404f/docs/architecture/INV-V4-FINAL_Requirements_Baseline_v1.0.json) · <mention url="https://app.notion.com/p/42ec68f5db4c81c0b68ffb20c80eee5e">SDD-V3-AMM-001 — V3 고급 모드 관리 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8173b0e0d7ee82fd5910">SDD-V3-BAA-001 — V3 일괄 조정 및 자동화 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c81429272ecd4e453775d">SDD-V4-AIC-001 — AI 콘텐츠 사전 생성 — v1.0</mention>. V5/V6 세부 오류 기능 추가 없음.

## 7. Plan 작업 패키지 — 기존 MP 단계에 전달

| Plan 영역 | 담당 설계 산출물 | 완료 확인 기준 |
| --- | --- | --- |
| MP-CR-01/02 증분 또는 MP-CR-03 입력 | 3개 승인 원문 및 현행 overlay/REQ-AC-TV 추적 통합. V3 265/365/141 및 NAV 22/32/15, ERR 19개 기존 참조, NAV A/B 조건 반영 | 원문·이력·ID/우선순위/역할 관계 유지, V2 정확 매핑 미해결 명시. 기존 다른 변경 작업의 종료 상태를 덮어쓰지 않음. |
| MP-05 서비스·DTO | A09 RouteResolution/NavigationContext, A19/I12 오류·진단, A11/I11 설정 snapshot, UI 공개 계약, 외부 실행/내부 addon 경계. 기존 서비스/호출 허용표 대조 | 새 서비스/간선 자동 승인 금지. P01→A01/A19와 P02 공개 계약 소비, P02→A01/A19 직접 호출 금지 유지; A09 DB 호출 없음. 실제 API/DI·오류 분류·권한/격리 설계. |
| MP-06 UI/UX | 목록 카드 19개 방향+영웅5 기존, CS 진입, 인라인/연관 작업, Home 오류/확장 섹션, Settings 4종, 기존 상태바·로그 및 메뉴 10/55 | 반복 버튼 억제, 선택 상태/복귀/미지원 안내, 확장 숨김 공간 미점유, 오류 동일 수량. Figma/Qt 물리 배치·접근성은 Plan 검증. |
| MP-07 Workspace/Validation | 소유권·dirty 보호, 후보/미리보기/명시 승인/적용/재검사, 원본 및 Save 불변, 애드온 권한 차단 | 필수 저장/Export 게이트, WorkspaceService 단일 변경, 실패/부분/복구 분리, 입력 가상 상태 역전파 금지. |
| MP-08 호환·이관 | 구 메뉴/Route/Favorite/Pin, 설정 사용자 숨김/정렬/활성화, 로그/미해결 상태 보존 | 실제 이전 ID 및 schema 확인, 사용자 확인/백업/검증/복구, V1 소급 변경 금지, 자동 이관 금지. |
| MP-09 검증 | NAV01\~06, HC-006/D-11 V09, EXT TV11\~15, LG/ERR/COM/AMM/BAA/AIC 기존 AC/TV 및 아래 교차 시나리오 | 정상/미지원/stale/실패/권한/재시작/회귀 fixture, 실제 클릭 비용과 상태 일치 확인. 실행 전 PASS 금지. |
| MP-10\~12 통합 종료 | 위 산출물/미해결 게이트 및 버전별 Plan/Tasks 전달 | 기존 Master 진행률 임의 상승 금지, V1 개발 지속, 후속 버전 기능 선구현 금지. |

참고: PLAN-04-06 Navigation, PLAN-02-06 오류 처리, PLAN-05-05 Home, PLAN-05-08 Settings 및 MP-06 이전 설계는 V1 및 역사 설계로 보존하고 후속 버전 인계에서 사용. 기존 물리 허용표·서비스 모듈 수를 이번 문서로 변경하지 않는다.

## 8. 교차 수락 시나리오 후보 (관리키; 정식 AC/TV 아님)

| 시나리오 | 사용자 흐름 | 검증 목표 |
| --- | --- | --- |
| X01 V2 | Home 오류 행→정확 담당 Viewer/설정→복귀 | 동일 Source/RecordRef, 검색/선택/스크롤, 미지원 안내, 같은 오류 상태/집계 |
| X02 V2 | 오류 원인 재검사 성공/실패, 로그 삭제, Warning 발생 | 해결은 원인 해소 확인만; 로그 삭제로 상태 변화 없음, 경고 분리, Home/상태바 일치 |
| X03 V2+ | 선택 객체 카드→지원 소분류→Back | 19개 방향(해당 시), 영웅 기존 5 회귀, 동일 객체/출처/dirty 보호, 반복 버튼 노출 최소화 |
| X04 V3 | 영웅 뷰어→CS→복귀 | 선택 영웅 참조 유지, C06 구성 가져오기 분리, 가상 실행 자동화/역전파 금지 |
| X05 V3 | 확장 설정 OFF/ON, 유효·빈·무효 등록, 재시작 | 기본값, 개별 숨김, 공간 미점유, 등록값 복원, 기존 링크/도움말/제작자 가이드 유지 |
| X06 V3 | 외부 애드온 유효/무효 경로 및 실행 실패 | 명시 실행만, 실패 안내; 오류 분류/집계는 계약 확인 후 결정; 다른 작업 지속 |
| X07 V3 | 내부 애드온 호환성·권한 실패 | 실행 차단, 원본/Save 불변, 미검증과 실행 성공 구분 |
| X08 V3 | Home 오류→AMM 분석→BAA 미리보기/승인/검증→재검사 | 충돌/누락/로드 순서 근거, 수정 전후 비교, Workspace만 적용, 실패 복구 및 같은 오류 상태 갱신 |
| X09 V4 | AI 후보 생성→형식/참조/충돌 검증→해결 추천→사용자 검수 | 추천≠검증≠해결, 필수 게이트 우회 금지, 실제 성공/부분 실패/미검증 분리 |
| X10 V3+ | 기존 메뉴/저장 참조/확장 설정 호환 | 10/55 회귀, 저장 참조 미확인 시 자동 변환 금지, 기본 가이드/링크 보존 |

## 9. 잔여 및 종료 조건

현재: 세 요구사항 승인 완료, 통합 문서 및 추적 인계 준비 완료 범위. ERR 기존 V3/V4 참조 19개 재조회(새 ID 0); V2 정식 개별 의미 대응과 NAV 8개 보류·동적 목적지, 실제 route/호환 ID, 내부 애드온 API/패키지/격리/권리, 오류 세부 lifecycle/집계 구현 및 V5\~6 오류 세부 범위 OPEN. 기존 V1/V2 역사/개별 AC·TV 전수 감사 및 7 기술 위험/RIGHTS/G13\~15/PH-TV15/G14/D06/D18/P04-I02\~08 유지. 본 인계가 전체 Plan/제품 검증 종료를 뜻하지 않는다. 기존 실제 구현 진행과 독립.

## 10. 참조 문서

<mention url="https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709">MASTER-PLAN-001 — V1~V6 통합 Audit 및 Master Plan — v0.1</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c815f98c8d7e0d23a7691">SDD-V3-PLAN-001 — V1~V3 기준선 동결 및 V3 논리 PLAN — v0.1</mention> · <mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> · <mention url="https://app.notion.com/p/42cc68f5db4c8135a13bdb214eefc8a8">PLAN-04-06 — Navigation v1.0</mention> · <mention url="https://app.notion.com/p/42cc68f5db4c818cb5b9d8f476fc5a58">PLAN-02-06 — 오류 처리 설계 v0.1</mention> · <mention url="https://app.notion.com/p/42dc68f5db4c81be8f3df625dd5a16ed">PLAN-05-05 — Home v0.1</mention> · <mention url="https://app.notion.com/p/42dc68f5db4c81fcb477fa95c7da9738">PLAN-05-08 — Settings v0.1</mention> · [MP6](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/219366f354bfa6d20c5d85db70c099f13b30a1cb/docs/architecture/MP-06-UI-CONTRACT-MAP_v0.1.json).
