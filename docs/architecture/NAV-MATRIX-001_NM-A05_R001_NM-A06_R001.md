# NAV-MATRIX-001 — NM-A05 R001 / NM-A06 R001

Notion: https://app.notion.com/p/42ec68f5db4c815d99cdcc2f99529ccb

## NM-A05 R001 / NM-A06 R001 — 변경 후보 A\~D 승인 검토안 (2026-12-07 KST)

상태: NM-A05 REVIEW\_PACKAGE\_READY / NM-A06 AWAITING\_USER\_DECISION. 사용자의 다음 작업 진행 지시는 검토 착수이며 A\~D 개별 변경 승인으로 간주하지 않는다. R002 권장안 A/B/C/D를 아래와 같이 승인 범위와 반영 경로로 분리한다. 기존 109 관리 ID/130 세부 관계/6 alias 유지, 신규 정식 CR/REQ/AC/TV 0. 기존 SDD/PLAN/코드 불변. 사용자 편의성과 바로가기 노출 최소화 원칙은 기존 승인 유지.

| 결정 후보 | 적용 버전 | 권장 승인 범위 | 반영 경로 | 상태 |
| --- | --- | --- | --- | --- |
| NAV-CAND-A | V2\~V6 | 몬스터 목록 5, 골동품 목록 4, 던전 목록 5, 마을 모습 선택 시설 5, 총 19개 방향 확장. 영웅 카드 기존 5개 유지. | 기존 공통 NAV/Viewer 상세화 가능 범위 확인, 개별 필수 연결/새 카드 계약 추가는 CR. V1 변경 없음. | PENDING |
| NAV-CAND-B | V3\~V6 | 영웅 뷰어→전투 시뮬레이션 조건부 직접 진입(NM-009), 선택 영웅 RecordRef/Source/revision 유지. 기존 C06 구성 데이터 가져오기 유지. | C05/NAV-008/009 상세화; 직접 진입 필수 계약 또는 신규 payload/출발지 범위는 CR 검토. | PENDING |
| NAV-CAND-C | 지원 버전별 | 확인된 참조 인라인, 담당 편집/오류 조건부, 연관 작업 메뉴, 기존 sidebar/Back 재사용. | 기존 NAV/CL-02-03/Diagnostics 범위 Plan 우선, 신규 capability/기능 필요 시 별도 CR. V1 미지원 금지. | PENDING |
| NAV-CAND-D | V3\~V6 | V2 도감 9개 통합 메뉴 계승을 현행 V3 10/55 기록과 대조, 역사 표기/저장 참조 호환 검수. | 문서 정합화 및 Plan; 실제 기준선 메뉴 변경이면 별도 CR. 원본 역사 보존, 자동 이관 금지. | PENDING |

### 승인 후 검토할 수락 시나리오 후보 (정식 AC/TV 신설 아님)

| 후보 | 정상 흐름 | 실패·예외·회귀 |
| --- | --- | --- |
| A | 목록 검색/선택 → 카드·선택 패널 → 지원 목적지 정확 객체 및 출처 유지 → 복귀 검색/필터/정렬/보기/스크롤/선택 복원 | 미구현 목적지 안내, 동일 ID 타 출처 이동 금지, 삭제/stale 안전 복귀. 목록 전체 반복 버튼 금지, 마을은 시설/전체 영역 지원 분리, 몬스터 카드 상세화 별도. |
| B | 영웅 뷰어 선택 → 전투 문맥에서 조건부 진입 → CS에서 동일 영웅 참조 선택/불러오기. 영웅·몬스터 구성 데이터는 C06 기존 흐름. | 실제 실행/저장 자동 발생 금지, 가상 상태 역전파 금지, 미지원/출처/revision 오류 안내. V1/V2 전투 기능 보존, V3 독립 전투 UI 중복 금지. |
| C | 관련 데이터 이름/오류 행/담당 편집 액션 → 등록된 지원 목적지. 연관 작업 메뉴는 실제 관련 작업이 있을 때만. | 관계 미확인/소유권 불명/미지원 이동 제한, dirty 보호, 원본/Save RO, 정확 Back, 기존 Sidebar 선택 보존이 확인된 경우에만 추가 고정 버튼 억제. |
| D | 메뉴 10/55 기록과 V2 9개 도감 그룹, V3 CR overlay 대조. 과거 bookmark/Favorite/Pin/route 대응 후보 보존. | 실제 저장 ID 미확인 시 임의 변환 금지, 사용자 확인/백업/검증 및 실패 복구. 메뉴 수를 맞추기 위한 기능 삭제/병합 금지. |

근거: <mention url="https://app.notion.com/p/42ec68f5db4c815d99cdcc2f99529ccb">NAV-MATRIX-001 — 소분류 간 연결 관계 매트릭스 — v0.1</mention> · [고정 R002](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/47afebef27a8969ce846170e72573e980c9ae157/docs/architecture/NAV-MATRIX-001_NM-A04_R002.md). 공통 계약 PLAN-04-06 NAV01\~06/COM-AC04, HC-006/D-11, CL-02-03, CR-V3-NAV C05/C06, V3 NAV-008/009, V2 MENU R003/R005, 기존 V4\~V6 진입점 재사용. V1 우선, 원본/Save 읽기 전용, Workspace만 변경, 명시 Export. 기존 8개 근거 보류 행/동적 목적지/실제 route/AC·TV 전수 감사 잔여 및 제품 검증 미실행 상태 보존.

사용자 결정 입력: A/B/C/D 각각 승인·수정·보류 가능, 또는 A\~D 일괄 승인. 승인 후에도 실제 UI 배치/구현/제품 시험은 별도 Plan/Verify. 승인 범위 밖 변경 및 V1 변경 금지. NM-A06 실제 승인 기록은 사용자 명시 결정 후 작성하며 NM-A07 정식 반영/동기화 범위도 해당 결정에 한정한다.
