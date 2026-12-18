# MP-CR-02 — 변경 요구사항 AC/TV 상세 영향 검토 v0.1
2026-12-07 KST | SCOPED_V3_AC_TV_LOGICAL_REVIEW_COMPLETE / CROSS_VERSION_DETAIL_AND_VERIFY_OPEN

## 권위 및 범위
[MP-CR-01](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0588f0b1907fb425be1d55680d43bb367c9e02a5/docs/architecture/MP-CR-01-INTEGRATED-CHANGE-REVIEW_v0.1.md) 이후, 기존 승인된 CR-V2-RES R002~005 및 CR-V3-NAV R001의 적용 조건을 검토. V1/V2 동결 원문, V3 FIX30 원문/정식 ID/우선순위/기존 역할 관계 유지. 실제 구현 변경이나 새 요구사항 승인 아님.
- [V3 상세 AC/TV 맵](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/becf7822ff4b21fea6bd1272b528967d5f60cb7f/docs/architecture/MP-CR-02-V3-AC-TV-IMPACT-MAP_v0.1.json) — blob 91d068dce48dc91148890bb4187dcb95d863083b. 기존 채택된 8개 원문 snapshot의 exact blob/JSON pointer 대조.
- [V1/V2 계승 조건 검토](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a4bdc1779e0e6f21329225f98768c4e24de33fd3/docs/architecture/MP-CR-02-INHERITED-AC-REVIEW_v0.1.json) — blob 5ab93d7c74b9eacc16f642ada2a5eb56c3393dcc. 현재 Notion 원문 발췌와 12개 교차 버전 후보 연결. 전체 동결 원문 복구/감사 아님.

## V3 영향 범위
| 도메인 | REQ | AC | 소유 TV |
| --- | ---: | ---: | ---: |
| MA | 13 | 13 | 0 |
| MTL | 16 | 28 | 10 |
| CS | 22 | 28 | 14 |
| AMM | 24 | 34 | 16 |
| AL | 26 | 42 | 18 |
| PH | 26 | 38 | 18 |
| PERF | 24 | 36 | 18 |
| NAV | 16 | 26 | 10 |
| 합계 | 167 | 245 | 104 |

516개 source pointer 확인; REQ↔AC 참조 미해결 0, AC↔TV 역할 비대칭 0. 기존 역할 발생 수 active330/conditional51/context20/deferred2, parent gate reference499(15종). MA 소유 TV 없음; 기존 상위 게이트 참조를 독립 신규 TV 또는 PASS로 처리 금지. 정확한 167개 범위에 한정.

| AC 처분 | 수 |
| --- | ---: |
| 기존 조건 유지·회귀 | 118 |
| 기존 조건의 적용/진입점 보완 | 125 |
| 오래된 메뉴 수치 적용 조건 대체 | 2 |
| 합계 | 245 |

V3-NAV-AC03 현행 10/55(이전 10/57은 이력), V3-NAV-AC04 연구 6개 승인 순서(이전 7개 이력), AC05 도구 5개 및 CR 최신 배치 보완. 기존 AC ID/원문을 유지하며 현행 overlay 조건만 적용. V1 9/51·V2 9/49. V4~6 정확 메뉴 수 미확정. 신규 정식 AC/TV/REQ ID 0. 보완 125개는 새 정식 AC 125개가 아니다.

| TV 처분 | 수 |
| --- | ---: |
| 기존 fixture 범위의 변경 적용 검토 | 72 |
| 기존 시험 범위·회귀 유지 | 31 |
| 보류 유지(PH-TV15) | 1 |
| 합계 | 104 |

72개는 연결된 AC의 보완 범위를 검토할 대상, 실제 fixture 설계·실행 완료 아님. 직접/조건부/참고/보류 역할 승격 없음. 각 시험의 독립 조건 검증 유지. 실제 제품 시험 0, NOT_RUN.

## 계승 조건 및 코드
V1/V2 10개 Notion 원문 그룹, AC-MB 20행·AC-G15행·RPT 26개 고유 ID 및 기존 수락 조건 발췌, 12개 교차 버전 연결 후보. RPT-17의 요구사항 행과 개별 수락 조건 행을 모두 보존(27행 발생/26 고유 ID). 전체 LOC-001~027 원문 전수 확보/개별 AC 동등성 주장 금지. HV 범위·피해·잔여HP·링크·파티 이름, HB 가상 구성, MON 출현/점유, LOC 원문/승인 번역, MEDIA/CSET-012 R002, MB 통합 검증/출력, RPT/PH, Workspace 보호 계승. V3 CS 전투 전담 및 PROT0 synthetic 기본 대상, 기타 속성 미확정. V1/V2 현행 기능은 그대로 유지.
TASKS-001 당시 main e5a81332e9b399b0b129c93c5d10db7edbebbf02, PR42 Windows CI #54 279 pass 및 draft PR43 기록은 Notion 보고 인용(이번 독립 CI/코드 diff 검증 없음). V2/V3 향후 구현은 소유권/호환/회귀 검토 필요, V1 코드 소급 변경 요청/필요 근거 없음. 이번 작업은 설계 브랜치만 기록, main/제품 코드/Figma/LICENSE/동결 원문 수정 없음. 다른 세션의 코드 진행과 구분.

## 잔여 및 인계
MP07 Workspace/Scene/자원/모드 생성 통합 및 안전한 commit·recovery·최종 검증, MP08 route/사용자 자료 이관, MP09 실제 fixture/AC/TV/권리·PoC. V3 나머지92개 REQ 및 V1/V2 전체 개별 AC/TV 의미 감사, V4~6 상속, G13~15/BL-R04·05/IA-15/PH-TV15/G14/D06/D18 및 P04-I02~08/7 위험·RIGHTS OPEN. Master Plan 6/12 유지. 변경 영향 맵 범위 내 논리 검토 완료, 전 프로젝트 전수 검증 완료 아님. 정식 기준선 259/359/136 불변.
