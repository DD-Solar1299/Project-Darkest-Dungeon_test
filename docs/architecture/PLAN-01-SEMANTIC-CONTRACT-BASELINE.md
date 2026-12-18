# PLAN-01 추적 단위 및 의미 관계 기준선

2026-12-04. 검사 분모를 다음 고정 집합으로 정의한다. 각 집합은 겹치는 관점이며 합산하지 않는다. 고유 기능 수라는 단일 숫자는 그룹·계약·소비 화면·역사 참조를 혼합하므로 사용하지 않는다. 각 출처 내 ID와 조항 종류를 식별키로 삼고 원문 조건 및 소비 화면을 보존한다.

| 검사 집합 | 고유 키 수 | 단위 |
|---|---|---|
| 통합 문자열 인덱스 | 1424 | 기존1392 및 실제 정의에서 회수한32. 문서/AC/검증/후보/이력 포함 |
| 기능·계약 후보 | 808 | 기존 후보 집합 동결. 하위 검토 유형은 아래 표 |
| 구 Viewer 정의 조항 | 33 | 원문 제목에 실제 정의된 개별 조항. 32개 문자열 추가, 020은 기존 |
| 역사 산문 조건 | 503 | 문구동일19 및 의미판정484. 비요구/이력 포함 |
| 미연결 계보 재검사 | 192 | 파생AC/문서/그룹/번호공백 포함. 모든 ID에 출처 계보·처분 존재 |

808의 유형은 leaf 후보743, 그룹/계약54, 역사 대응4, 공유 구현3, v1제외2, 책임검토1, 번호공백1이다. leaf라는 표기만으로 독립 기능 수를 승인하지 않는다. 고유 정책은 입력·대상·소비 화면·출력·실패 조건이 같을 때만 동일 계약으로 연결한다. 기존 승인 세부 조건을 삭제하는 ID 통합은 수행하지 않는다.

## 808개 계약 식별 및 관계

| 후보 ID | 계약/관계 단위 | 정규 책임 또는 연결 대상 | 보존 규칙 |
|---|---|---|---|
| ADV-001 | SHARED_IMPLEMENTATION | MOD/MB/HS reuse per responsibility matrix | 서비스 구현 공유, 각 소비 흐름의 수락 조건 유지 |
| ADV-002 | SHARED_IMPLEMENTATION | MOD/MB/HS reuse per responsibility matrix | 서비스 구현 공유, 각 소비 흐름의 수락 조건 유지 |
| ADV-003 | SHARED_IMPLEMENTATION | MOD/MB/HS reuse per responsibility matrix | 서비스 구현 공유, 각 소비 흐름의 수락 조건 유지 |
| ADV-004 | EXCLUDED_V1 | v2/제외 역사 | v1 실행 의무에서 제외, 승인 및 원문 이력 보존 |
| B-01 | LEAF_CANDIDATE | B-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| B-02 | LEAF_CANDIDATE | B-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| B-03 | LEAF_CANDIDATE | B-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| B-04 | LEAF_CANDIDATE | B-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| B-05 | LEAF_CANDIDATE | B-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| B-06 | LEAF_CANDIDATE | B-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| B-07 | LEAF_CANDIDATE | B-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| B-08 | LEAF_CANDIDATE | B-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| B-09 | LEAF_CANDIDATE | B-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| CFG-01 | GROUP_OR_CONTRACT | CFG-01 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| CFG-02 | GROUP_OR_CONTRACT | CFG-02 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| CFG-03 | GROUP_OR_CONTRACT | CFG-03 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| CFG-04 | GROUP_OR_CONTRACT | CFG-04 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| CFG-05 | GROUP_OR_CONTRACT | CFG-05 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| CFG-06 | GROUP_OR_CONTRACT | CFG-06 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| CFG-07 | GROUP_OR_CONTRACT | CFG-07 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| CFG-08 | GROUP_OR_CONTRACT | CFG-08 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| CFG-09 | GROUP_OR_CONTRACT | CFG-09 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| CG-R01 | LEAF_CANDIDATE | CG-R01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| CG-R02 | LEAF_CANDIDATE | CG-R02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| CG-R03 | LEAF_CANDIDATE | CG-R03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| CG-R04 | LEAF_CANDIDATE | CG-R04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| CG-R05 | LEAF_CANDIDATE | CG-R05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| CG-R06 | LEAF_CANDIDATE | CG-R06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| COM-X01 | GROUP_OR_CONTRACT | COM-X01 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X02 | GROUP_OR_CONTRACT | COM-X02 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X03 | GROUP_OR_CONTRACT | COM-X03 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X04 | GROUP_OR_CONTRACT | COM-X04 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X05 | GROUP_OR_CONTRACT | COM-X05 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X06 | GROUP_OR_CONTRACT | COM-X06 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X07 | GROUP_OR_CONTRACT | COM-X07 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X08 | GROUP_OR_CONTRACT | COM-X08 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X09 | GROUP_OR_CONTRACT | COM-X09 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X10 | GROUP_OR_CONTRACT | COM-X10 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X11 | GROUP_OR_CONTRACT | COM-X11 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| COM-X12 | GROUP_OR_CONTRACT | COM-X12 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| EL-01 | LEAF_CANDIDATE | EL-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-02 | LEAF_CANDIDATE | EL-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-03 | LEAF_CANDIDATE | EL-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-04 | LEAF_CANDIDATE | EL-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-05 | LEAF_CANDIDATE | EL-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-06 | LEAF_CANDIDATE | EL-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-07 | LEAF_CANDIDATE | EL-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-08 | LEAF_CANDIDATE | EL-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-09 | LEAF_CANDIDATE | EL-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-10 | LEAF_CANDIDATE | EL-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-11 | LEAF_CANDIDATE | EL-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-12 | LEAF_CANDIDATE | EL-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-13 | LEAF_CANDIDATE | EL-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-14 | LEAF_CANDIDATE | EL-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EL-15 | LEAF_CANDIDATE | EL-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| EXPORT-001 | LEAF_CANDIDATE | EXPORT-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| FAV-001 | LEAF_CANDIDATE | FAV-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| FAV-002 | LEAF_CANDIDATE | FAV-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| FAV-003 | LEAF_CANDIDATE | FAV-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| FAV-004 | NUMBER_GAP | 사용자 번호공백 처분 | 기능 또는 복원 의무 없음 |
| FAV-005 | LEAF_CANDIDATE | FAV-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-01 | LEAF_CANDIDATE | G-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-02 | LEAF_CANDIDATE | G-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-03 | LEAF_CANDIDATE | G-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-04 | LEAF_CANDIDATE | G-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-05 | LEAF_CANDIDATE | G-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-06 | LEAF_CANDIDATE | G-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-07 | LEAF_CANDIDATE | G-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-08 | LEAF_CANDIDATE | G-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-09 | LEAF_CANDIDATE | G-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-10 | LEAF_CANDIDATE | G-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-11 | LEAF_CANDIDATE | G-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-12 | LEAF_CANDIDATE | G-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-13 | LEAF_CANDIDATE | G-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| G-14 | LEAF_CANDIDATE | G-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| H-01 | LEAF_CANDIDATE | H-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| H-02 | LEAF_CANDIDATE | H-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| H-03 | LEAF_CANDIDATE | H-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| H-04 | LEAF_CANDIDATE | H-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| H-05 | LEAF_CANDIDATE | H-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| H-06 | LEAF_CANDIDATE | H-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| H-07 | LEAF_CANDIDATE | H-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| H-08 | LEAF_CANDIDATE | H-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| H-09 | LEAF_CANDIDATE | H-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-001 | LEAF_CANDIDATE | HB-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-002 | LEAF_CANDIDATE | HB-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-003 | LEAF_CANDIDATE | HB-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-004 | LEAF_CANDIDATE | HB-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-005 | LEAF_CANDIDATE | HB-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-006 | LEAF_CANDIDATE | HB-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-007 | LEAF_CANDIDATE | HB-007 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-008 | LEAF_CANDIDATE | HB-008 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-009 | LEAF_CANDIDATE | HB-009 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-010 | LEAF_CANDIDATE | HB-010 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-U01 | LEAF_CANDIDATE | HB-U01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-U02 | LEAF_CANDIDATE | HB-U02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-U03 | LEAF_CANDIDATE | HB-U03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-U04 | LEAF_CANDIDATE | HB-U04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HB-U05 | LEAF_CANDIDATE | HB-U05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HC-001 | LEAF_CANDIDATE | HC-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HC-002 | LEAF_CANDIDATE | HC-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HC-003 | LEAF_CANDIDATE | HC-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HC-004 | LEAF_CANDIDATE | HC-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HC-005 | LEAF_CANDIDATE | HC-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HC-006 | LEAF_CANDIDATE | HC-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HC-007 | LEAF_CANDIDATE | HC-007 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-001 | LEAF_CANDIDATE | HD-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-002 | LEAF_CANDIDATE | HD-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-003 | LEAF_CANDIDATE | HD-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-004 | LEAF_CANDIDATE | HD-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-005 | LEAF_CANDIDATE | HD-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-006 | LEAF_CANDIDATE | HD-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-007 | LEAF_CANDIDATE | HD-007 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-U01 | LEAF_CANDIDATE | HD-U01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-U02 | LEAF_CANDIDATE | HD-U02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-U03 | LEAF_CANDIDATE | HD-U03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HD-U04 | LEAF_CANDIDATE | HD-U04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HERO-001 | HISTORICAL_CROSSWALK | HB-001; preserve source conditions | 역사 ID를 canonical 기능의 대응 참조로 유지 |
| HERO-002 | HISTORICAL_CROSSWALK | HB-002; preserve source conditions | 역사 ID를 canonical 기능의 대응 참조로 유지 |
| HERO-003 | HISTORICAL_CROSSWALK | HB-003; preserve source conditions | 역사 ID를 canonical 기능의 대응 참조로 유지 |
| HERO-004 | HISTORICAL_CROSSWALK | HB-004; preserve source conditions | 역사 ID를 canonical 기능의 대응 참조로 유지 |
| HERO-005 | GROUP_OR_CONTRACT | HERO-005 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HERO-006 | GROUP_OR_CONTRACT | HERO-006 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HERO-007 | GROUP_OR_CONTRACT | HERO-007 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HERO-008 | GROUP_OR_CONTRACT | HERO-008 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HERO-009 | GROUP_OR_CONTRACT | HERO-009 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HERO-010 | OWNERSHIP_OPEN | HB-U01/U02 사용자 가상 분류; HSET-001 실제 모드 메타 | 프로그램 사용자 데이터와 게임 Workspace 정의의 쓰기 경계를 구분 |
| HL-001 | LEAF_CANDIDATE | HL-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HL-002 | LEAF_CANDIDATE | HL-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HL-003 | LEAF_CANDIDATE | HL-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HL-004 | LEAF_CANDIDATE | HL-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HL-005 | LEAF_CANDIDATE | HL-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HL-006 | LEAF_CANDIDATE | HL-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HL-007 | LEAF_CANDIDATE | HL-007 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HL-008 | LEAF_CANDIDATE | HL-008 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-01-01 | LEAF_CANDIDATE | HS-01-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-01-02 | LEAF_CANDIDATE | HS-01-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-01-03 | LEAF_CANDIDATE | HS-01-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-01-04 | LEAF_CANDIDATE | HS-01-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-01-05 | LEAF_CANDIDATE | HS-01-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-01-06 | LEAF_CANDIDATE | HS-01-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-01-07 | LEAF_CANDIDATE | HS-01-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-01-08 | LEAF_CANDIDATE | HS-01-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-01-09 | LEAF_CANDIDATE | HS-01-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-01-10 | LEAF_CANDIDATE | HS-01-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-01 | LEAF_CANDIDATE | HS-03-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-02 | LEAF_CANDIDATE | HS-03-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-03 | LEAF_CANDIDATE | HS-03-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-04 | LEAF_CANDIDATE | HS-03-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-05 | LEAF_CANDIDATE | HS-03-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-06 | LEAF_CANDIDATE | HS-03-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-07 | LEAF_CANDIDATE | HS-03-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-08 | LEAF_CANDIDATE | HS-03-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-09 | LEAF_CANDIDATE | HS-03-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-10 | LEAF_CANDIDATE | HS-03-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-11 | LEAF_CANDIDATE | HS-03-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-12 | LEAF_CANDIDATE | HS-03-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-13 | LEAF_CANDIDATE | HS-03-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-14 | LEAF_CANDIDATE | HS-03-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-15 | LEAF_CANDIDATE | HS-03-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-16 | LEAF_CANDIDATE | HS-03-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-17 | LEAF_CANDIDATE | HS-03-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-18 | LEAF_CANDIDATE | HS-03-18 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-19 | LEAF_CANDIDATE | HS-03-19 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-20 | LEAF_CANDIDATE | HS-03-20 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-21 | LEAF_CANDIDATE | HS-03-21 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-22 | LEAF_CANDIDATE | HS-03-22 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-23 | LEAF_CANDIDATE | HS-03-23 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-24 | LEAF_CANDIDATE | HS-03-24 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-25 | LEAF_CANDIDATE | HS-03-25 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-26 | LEAF_CANDIDATE | HS-03-26 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-27 | LEAF_CANDIDATE | HS-03-27 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-28 | LEAF_CANDIDATE | HS-03-28 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-29 | LEAF_CANDIDATE | HS-03-29 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-30 | LEAF_CANDIDATE | HS-03-30 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-31 | LEAF_CANDIDATE | HS-03-31 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-32 | LEAF_CANDIDATE | HS-03-32 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-33 | LEAF_CANDIDATE | HS-03-33 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-34 | LEAF_CANDIDATE | HS-03-34 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-35 | LEAF_CANDIDATE | HS-03-35 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-36 | LEAF_CANDIDATE | HS-03-36 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-37 | LEAF_CANDIDATE | HS-03-37 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-38 | LEAF_CANDIDATE | HS-03-38 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-39 | LEAF_CANDIDATE | HS-03-39 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-40 | LEAF_CANDIDATE | HS-03-40 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-41 | LEAF_CANDIDATE | HS-03-41 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-42 | LEAF_CANDIDATE | HS-03-42 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-43 | LEAF_CANDIDATE | HS-03-43 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-44 | LEAF_CANDIDATE | HS-03-44 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-45 | LEAF_CANDIDATE | HS-03-45 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-46 | LEAF_CANDIDATE | HS-03-46 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-47 | LEAF_CANDIDATE | HS-03-47 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-48 | LEAF_CANDIDATE | HS-03-48 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-03-49 | LEAF_CANDIDATE | HS-03-49 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-06-01 | LEAF_CANDIDATE | HS-06-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-06-02 | LEAF_CANDIDATE | HS-06-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-06-03 | LEAF_CANDIDATE | HS-06-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-06-04 | LEAF_CANDIDATE | HS-06-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-06-05 | LEAF_CANDIDATE | HS-06-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-06-06 | LEAF_CANDIDATE | HS-06-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-06-07 | LEAF_CANDIDATE | HS-06-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-06-08 | LEAF_CANDIDATE | HS-06-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-06-09 | LEAF_CANDIDATE | HS-06-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-06-10 | LEAF_CANDIDATE | HS-06-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-01 | LEAF_CANDIDATE | HS-07-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-02 | LEAF_CANDIDATE | HS-07-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-03 | LEAF_CANDIDATE | HS-07-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-04 | LEAF_CANDIDATE | HS-07-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-05 | LEAF_CANDIDATE | HS-07-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-06 | LEAF_CANDIDATE | HS-07-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-07 | LEAF_CANDIDATE | HS-07-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-08 | LEAF_CANDIDATE | HS-07-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-09 | LEAF_CANDIDATE | HS-07-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-10 | LEAF_CANDIDATE | HS-07-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-11 | LEAF_CANDIDATE | HS-07-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-07-12 | LEAF_CANDIDATE | HS-07-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-01 | LEAF_CANDIDATE | HS-08-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-02 | LEAF_CANDIDATE | HS-08-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-03 | LEAF_CANDIDATE | HS-08-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-04 | LEAF_CANDIDATE | HS-08-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-05 | LEAF_CANDIDATE | HS-08-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-06 | LEAF_CANDIDATE | HS-08-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-07 | LEAF_CANDIDATE | HS-08-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-08 | LEAF_CANDIDATE | HS-08-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-09 | LEAF_CANDIDATE | HS-08-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-10 | LEAF_CANDIDATE | HS-08-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-11 | LEAF_CANDIDATE | HS-08-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-08-12 | LEAF_CANDIDATE | HS-08-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-01 | LEAF_CANDIDATE | HS-09-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-02 | LEAF_CANDIDATE | HS-09-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-03 | LEAF_CANDIDATE | HS-09-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-04 | LEAF_CANDIDATE | HS-09-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-05 | LEAF_CANDIDATE | HS-09-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-06 | LEAF_CANDIDATE | HS-09-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-07 | LEAF_CANDIDATE | HS-09-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-08 | LEAF_CANDIDATE | HS-09-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-09 | LEAF_CANDIDATE | HS-09-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-10 | LEAF_CANDIDATE | HS-09-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-09-11 | LEAF_CANDIDATE | HS-09-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-01 | LEAF_CANDIDATE | HS-10-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-02 | LEAF_CANDIDATE | HS-10-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-03 | LEAF_CANDIDATE | HS-10-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-04 | LEAF_CANDIDATE | HS-10-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-05 | LEAF_CANDIDATE | HS-10-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-06 | LEAF_CANDIDATE | HS-10-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-07 | LEAF_CANDIDATE | HS-10-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-08 | LEAF_CANDIDATE | HS-10-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-09 | LEAF_CANDIDATE | HS-10-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-10 | LEAF_CANDIDATE | HS-10-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-11 | LEAF_CANDIDATE | HS-10-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-10-12 | LEAF_CANDIDATE | HS-10-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-01 | LEAF_CANDIDATE | HS-11-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-02 | LEAF_CANDIDATE | HS-11-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-03 | LEAF_CANDIDATE | HS-11-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-04 | LEAF_CANDIDATE | HS-11-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-05 | LEAF_CANDIDATE | HS-11-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-06 | LEAF_CANDIDATE | HS-11-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-07 | LEAF_CANDIDATE | HS-11-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-08 | LEAF_CANDIDATE | HS-11-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-09 | LEAF_CANDIDATE | HS-11-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-10 | LEAF_CANDIDATE | HS-11-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-11 | LEAF_CANDIDATE | HS-11-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-12 | LEAF_CANDIDATE | HS-11-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-13 | LEAF_CANDIDATE | HS-11-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-14 | LEAF_CANDIDATE | HS-11-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-15 | LEAF_CANDIDATE | HS-11-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-16 | LEAF_CANDIDATE | HS-11-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-11-17 | LEAF_CANDIDATE | HS-11-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-01 | LEAF_CANDIDATE | HS-12-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-02 | LEAF_CANDIDATE | HS-12-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-03 | LEAF_CANDIDATE | HS-12-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-04 | LEAF_CANDIDATE | HS-12-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-05 | LEAF_CANDIDATE | HS-12-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-06 | LEAF_CANDIDATE | HS-12-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-07 | LEAF_CANDIDATE | HS-12-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-08 | LEAF_CANDIDATE | HS-12-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-09 | LEAF_CANDIDATE | HS-12-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-10 | LEAF_CANDIDATE | HS-12-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-11 | LEAF_CANDIDATE | HS-12-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-12 | LEAF_CANDIDATE | HS-12-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-13 | LEAF_CANDIDATE | HS-12-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-14 | LEAF_CANDIDATE | HS-12-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-15 | LEAF_CANDIDATE | HS-12-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-16 | LEAF_CANDIDATE | HS-12-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-17 | LEAF_CANDIDATE | HS-12-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-18 | LEAF_CANDIDATE | HS-12-18 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-19 | LEAF_CANDIDATE | HS-12-19 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-20 | LEAF_CANDIDATE | HS-12-20 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-21 | LEAF_CANDIDATE | HS-12-21 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-22 | LEAF_CANDIDATE | HS-12-22 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-23 | LEAF_CANDIDATE | HS-12-23 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-24 | LEAF_CANDIDATE | HS-12-24 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-25 | LEAF_CANDIDATE | HS-12-25 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-26 | LEAF_CANDIDATE | HS-12-26 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-27 | LEAF_CANDIDATE | HS-12-27 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-28 | LEAF_CANDIDATE | HS-12-28 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-29 | LEAF_CANDIDATE | HS-12-29 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-30 | LEAF_CANDIDATE | HS-12-30 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-31 | LEAF_CANDIDATE | HS-12-31 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-32 | LEAF_CANDIDATE | HS-12-32 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-33 | LEAF_CANDIDATE | HS-12-33 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-34 | LEAF_CANDIDATE | HS-12-34 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-35 | LEAF_CANDIDATE | HS-12-35 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-12-36 | LEAF_CANDIDATE | HS-12-36 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-01 | LEAF_CANDIDATE | HS-13-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-02 | LEAF_CANDIDATE | HS-13-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-03 | LEAF_CANDIDATE | HS-13-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-04 | LEAF_CANDIDATE | HS-13-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-05 | LEAF_CANDIDATE | HS-13-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-06 | LEAF_CANDIDATE | HS-13-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-07 | LEAF_CANDIDATE | HS-13-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-08 | LEAF_CANDIDATE | HS-13-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-09 | LEAF_CANDIDATE | HS-13-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-10 | LEAF_CANDIDATE | HS-13-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-11 | LEAF_CANDIDATE | HS-13-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-12 | LEAF_CANDIDATE | HS-13-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-13 | LEAF_CANDIDATE | HS-13-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-14 | LEAF_CANDIDATE | HS-13-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-15 | LEAF_CANDIDATE | HS-13-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-16 | LEAF_CANDIDATE | HS-13-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-17 | LEAF_CANDIDATE | HS-13-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-18 | LEAF_CANDIDATE | HS-13-18 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-19 | LEAF_CANDIDATE | HS-13-19 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-20 | LEAF_CANDIDATE | HS-13-20 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-21 | LEAF_CANDIDATE | HS-13-21 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-22 | LEAF_CANDIDATE | HS-13-22 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-23 | LEAF_CANDIDATE | HS-13-23 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-24 | LEAF_CANDIDATE | HS-13-24 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-13-25 | LEAF_CANDIDATE | HS-13-25 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-14-01 | LEAF_CANDIDATE | HS-14-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-14-02 | LEAF_CANDIDATE | HS-14-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-14-03 | LEAF_CANDIDATE | HS-14-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-14-04 | LEAF_CANDIDATE | HS-14-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-14-05 | LEAF_CANDIDATE | HS-14-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-14-06 | LEAF_CANDIDATE | HS-14-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-14-07 | LEAF_CANDIDATE | HS-14-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-14-08 | LEAF_CANDIDATE | HS-14-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-14-09 | LEAF_CANDIDATE | HS-14-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-15-01 | LEAF_CANDIDATE | HS-15-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-15-02 | LEAF_CANDIDATE | HS-15-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-15-03 | LEAF_CANDIDATE | HS-15-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-15-04 | LEAF_CANDIDATE | HS-15-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-15-05 | LEAF_CANDIDATE | HS-15-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-15-06 | LEAF_CANDIDATE | HS-15-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-15-07 | LEAF_CANDIDATE | HS-15-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-15-08 | LEAF_CANDIDATE | HS-15-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-15-09 | LEAF_CANDIDATE | HS-15-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-15-10 | LEAF_CANDIDATE | HS-15-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-01 | LEAF_CANDIDATE | HS-16-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-02 | LEAF_CANDIDATE | HS-16-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-03 | LEAF_CANDIDATE | HS-16-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-04 | LEAF_CANDIDATE | HS-16-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-05 | LEAF_CANDIDATE | HS-16-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-06 | LEAF_CANDIDATE | HS-16-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-07 | LEAF_CANDIDATE | HS-16-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-08 | LEAF_CANDIDATE | HS-16-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-09 | LEAF_CANDIDATE | HS-16-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-10 | LEAF_CANDIDATE | HS-16-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-11 | LEAF_CANDIDATE | HS-16-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-12 | LEAF_CANDIDATE | HS-16-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-16-13 | LEAF_CANDIDATE | HS-16-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-17-01 | LEAF_CANDIDATE | HS-17-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-17-02 | LEAF_CANDIDATE | HS-17-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-17-03 | LEAF_CANDIDATE | HS-17-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-17-04 | LEAF_CANDIDATE | HS-17-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-17-05 | LEAF_CANDIDATE | HS-17-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-17-06 | LEAF_CANDIDATE | HS-17-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-17-07 | LEAF_CANDIDATE | HS-17-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-17-08 | LEAF_CANDIDATE | HS-17-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-17-09 | LEAF_CANDIDATE | HS-17-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-01 | LEAF_CANDIDATE | HS-18-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-02 | LEAF_CANDIDATE | HS-18-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-03 | LEAF_CANDIDATE | HS-18-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-04 | LEAF_CANDIDATE | HS-18-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-05 | LEAF_CANDIDATE | HS-18-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-06 | LEAF_CANDIDATE | HS-18-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-07 | LEAF_CANDIDATE | HS-18-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-08 | LEAF_CANDIDATE | HS-18-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-09 | LEAF_CANDIDATE | HS-18-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-10 | LEAF_CANDIDATE | HS-18-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-11 | LEAF_CANDIDATE | HS-18-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-18-12 | LEAF_CANDIDATE | HS-18-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-01 | LEAF_CANDIDATE | HS-19-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-02 | LEAF_CANDIDATE | HS-19-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-03 | LEAF_CANDIDATE | HS-19-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-04 | LEAF_CANDIDATE | HS-19-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-05 | LEAF_CANDIDATE | HS-19-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-06 | LEAF_CANDIDATE | HS-19-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-07 | LEAF_CANDIDATE | HS-19-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-08 | LEAF_CANDIDATE | HS-19-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-09 | LEAF_CANDIDATE | HS-19-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-10 | LEAF_CANDIDATE | HS-19-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-19-11 | LEAF_CANDIDATE | HS-19-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-01 | LEAF_CANDIDATE | HS-20-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-02 | LEAF_CANDIDATE | HS-20-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-03 | LEAF_CANDIDATE | HS-20-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-04 | LEAF_CANDIDATE | HS-20-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-05 | LEAF_CANDIDATE | HS-20-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-06 | LEAF_CANDIDATE | HS-20-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-07 | LEAF_CANDIDATE | HS-20-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-08 | LEAF_CANDIDATE | HS-20-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-09 | LEAF_CANDIDATE | HS-20-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-10 | LEAF_CANDIDATE | HS-20-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-11 | LEAF_CANDIDATE | HS-20-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HS-20-12 | LEAF_CANDIDATE | HS-20-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HSET-001 | GROUP_OR_CONTRACT | HSET-001 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-002 | GROUP_OR_CONTRACT | HSET-002 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-003 | GROUP_OR_CONTRACT | HSET-003 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-004 | GROUP_OR_CONTRACT | HSET-004 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-005 | GROUP_OR_CONTRACT | HSET-005 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-006 | GROUP_OR_CONTRACT | HSET-006 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-007 | GROUP_OR_CONTRACT | HSET-007 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-008 | GROUP_OR_CONTRACT | HSET-008 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-009 | GROUP_OR_CONTRACT | HSET-009 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-010 | GROUP_OR_CONTRACT | HSET-010 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-011 | GROUP_OR_CONTRACT | HSET-011 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-012 | GROUP_OR_CONTRACT | HSET-012 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-013 | GROUP_OR_CONTRACT | HSET-013 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-014 | GROUP_OR_CONTRACT | HSET-014 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-CORE-001 | GROUP_OR_CONTRACT | HSET-CORE-001 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-CORE-002 | GROUP_OR_CONTRACT | HSET-CORE-002 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-CORE-003 | GROUP_OR_CONTRACT | HSET-CORE-003 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-CORE-004 | GROUP_OR_CONTRACT | HSET-CORE-004 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-CORE-005 | GROUP_OR_CONTRACT | HSET-CORE-005 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-CORE-006 | GROUP_OR_CONTRACT | HSET-CORE-006 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-CORE-007 | GROUP_OR_CONTRACT | HSET-CORE-007 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-CORE-008 | GROUP_OR_CONTRACT | HSET-CORE-008 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HSET-CORE-009 | GROUP_OR_CONTRACT | HSET-CORE-009 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| HV-PARTY-001 | LEAF_CANDIDATE | HV-PARTY-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HV-RANGE-001 | LEAF_CANDIDATE | HV-RANGE-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HV-RANGE-002 | LEAF_CANDIDATE | HV-RANGE-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HV-RANGE-003 | LEAF_CANDIDATE | HV-RANGE-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HV-RESULT-001 | LEAF_CANDIDATE | HV-RESULT-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| HV-RESULT-002 | LEAF_CANDIDATE | HV-RESULT-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| IMP-001 | LEAF_CANDIDATE | IMP-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| IMP-002 | LEAF_CANDIDATE | IMP-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| IMP-003 | LEAF_CANDIDATE | IMP-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| IMP-004 | LEAF_CANDIDATE | IMP-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| IMP-005 | LEAF_CANDIDATE | IMP-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| IMP-006 | LEAF_CANDIDATE | IMP-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| IMP-007 | LEAF_CANDIDATE | IMP-007 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-01 | LEAF_CANDIDATE | K-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-02 | LEAF_CANDIDATE | K-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-03 | LEAF_CANDIDATE | K-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-04 | LEAF_CANDIDATE | K-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-05 | LEAF_CANDIDATE | K-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-06 | LEAF_CANDIDATE | K-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-07 | LEAF_CANDIDATE | K-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-08 | LEAF_CANDIDATE | K-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-09 | LEAF_CANDIDATE | K-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-10 | LEAF_CANDIDATE | K-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-11 | LEAF_CANDIDATE | K-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-12 | LEAF_CANDIDATE | K-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-13 | LEAF_CANDIDATE | K-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-14 | LEAF_CANDIDATE | K-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-15 | LEAF_CANDIDATE | K-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-16 | LEAF_CANDIDATE | K-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-17 | LEAF_CANDIDATE | K-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-18 | LEAF_CANDIDATE | K-18 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-19 | LEAF_CANDIDATE | K-19 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-20 | LEAF_CANDIDATE | K-20 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-21 | LEAF_CANDIDATE | K-21 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-22 | LEAF_CANDIDATE | K-22 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-23 | LEAF_CANDIDATE | K-23 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-24 | LEAF_CANDIDATE | K-24 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-25 | LEAF_CANDIDATE | K-25 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-26 | LEAF_CANDIDATE | K-26 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-27 | LEAF_CANDIDATE | K-27 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-28 | LEAF_CANDIDATE | K-28 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-29 | LEAF_CANDIDATE | K-29 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-30 | LEAF_CANDIDATE | K-30 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-31 | LEAF_CANDIDATE | K-31 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-32 | LEAF_CANDIDATE | K-32 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-33 | LEAF_CANDIDATE | K-33 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-34 | LEAF_CANDIDATE | K-34 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-35 | LEAF_CANDIDATE | K-35 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-36 | LEAF_CANDIDATE | K-36 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| K-37 | LEAF_CANDIDATE | K-37 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-01 | LEAF_CANDIDATE | L-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-02 | LEAF_CANDIDATE | L-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-03 | LEAF_CANDIDATE | L-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-04 | LEAF_CANDIDATE | L-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-05 | LEAF_CANDIDATE | L-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-06 | LEAF_CANDIDATE | L-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-07 | LEAF_CANDIDATE | L-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-08 | LEAF_CANDIDATE | L-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-09 | LEAF_CANDIDATE | L-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-10 | LEAF_CANDIDATE | L-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-11 | LEAF_CANDIDATE | L-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-12 | LEAF_CANDIDATE | L-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-13 | LEAF_CANDIDATE | L-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-14 | LEAF_CANDIDATE | L-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-15 | LEAF_CANDIDATE | L-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-16 | LEAF_CANDIDATE | L-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-17 | LEAF_CANDIDATE | L-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-18 | LEAF_CANDIDATE | L-18 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-19 | LEAF_CANDIDATE | L-19 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-20 | LEAF_CANDIDATE | L-20 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-21 | LEAF_CANDIDATE | L-21 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-22 | LEAF_CANDIDATE | L-22 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-23 | LEAF_CANDIDATE | L-23 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-24 | LEAF_CANDIDATE | L-24 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-25 | LEAF_CANDIDATE | L-25 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-26 | LEAF_CANDIDATE | L-26 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| L-27 | LEAF_CANDIDATE | L-27 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-01 | LEAF_CANDIDATE | LG-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-02 | LEAF_CANDIDATE | LG-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-03 | LEAF_CANDIDATE | LG-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-04 | LEAF_CANDIDATE | LG-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-05 | LEAF_CANDIDATE | LG-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-06 | LEAF_CANDIDATE | LG-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-07 | LEAF_CANDIDATE | LG-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-08 | LEAF_CANDIDATE | LG-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-09 | LEAF_CANDIDATE | LG-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-10 | LEAF_CANDIDATE | LG-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-11 | LEAF_CANDIDATE | LG-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-12 | LEAF_CANDIDATE | LG-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-13 | LEAF_CANDIDATE | LG-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-14 | LEAF_CANDIDATE | LG-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-15 | LEAF_CANDIDATE | LG-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-16 | LEAF_CANDIDATE | LG-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-17 | LEAF_CANDIDATE | LG-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-18 | LEAF_CANDIDATE | LG-18 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-19 | LEAF_CANDIDATE | LG-19 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-20 | LEAF_CANDIDATE | LG-20 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-21 | LEAF_CANDIDATE | LG-21 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LG-22 | LEAF_CANDIDATE | LG-22 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-001 | LEAF_CANDIDATE | LOC-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-002 | LEAF_CANDIDATE | LOC-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-003 | LEAF_CANDIDATE | LOC-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-004 | LEAF_CANDIDATE | LOC-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-005 | LEAF_CANDIDATE | LOC-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-006 | LEAF_CANDIDATE | LOC-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-007 | LEAF_CANDIDATE | LOC-007 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-008 | LEAF_CANDIDATE | LOC-008 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-009 | LEAF_CANDIDATE | LOC-009 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-010 | LEAF_CANDIDATE | LOC-010 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-011 | LEAF_CANDIDATE | LOC-011 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-012 | LEAF_CANDIDATE | LOC-012 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-013 | LEAF_CANDIDATE | LOC-013 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-014 | EXCLUDED_V1 | v2/제외 역사 | v1 실행 의무에서 제외, 승인 및 원문 이력 보존 |
| LOC-015 | LEAF_CANDIDATE | LOC-015 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-016 | LEAF_CANDIDATE | LOC-016 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-017 | LEAF_CANDIDATE | LOC-017 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-018 | LEAF_CANDIDATE | LOC-018 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-019 | LEAF_CANDIDATE | LOC-019 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-020 | LEAF_CANDIDATE | LOC-020 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-021 | LEAF_CANDIDATE | LOC-021 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-022 | LEAF_CANDIDATE | LOC-022 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-023 | LEAF_CANDIDATE | LOC-023 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-024 | LEAF_CANDIDATE | LOC-024 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-025 | LEAF_CANDIDATE | LOC-025 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-026 | LEAF_CANDIDATE | LOC-026 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| LOC-027 | LEAF_CANDIDATE | LOC-027 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-01 | LEAF_CANDIDATE | MB-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-02 | LEAF_CANDIDATE | MB-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-03 | LEAF_CANDIDATE | MB-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-04 | LEAF_CANDIDATE | MB-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-05 | LEAF_CANDIDATE | MB-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-06 | LEAF_CANDIDATE | MB-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-07 | LEAF_CANDIDATE | MB-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-08 | LEAF_CANDIDATE | MB-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-09 | LEAF_CANDIDATE | MB-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-10 | LEAF_CANDIDATE | MB-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-11 | LEAF_CANDIDATE | MB-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-12 | LEAF_CANDIDATE | MB-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-13 | LEAF_CANDIDATE | MB-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-14 | LEAF_CANDIDATE | MB-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-15 | LEAF_CANDIDATE | MB-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-16 | LEAF_CANDIDATE | MB-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-17 | LEAF_CANDIDATE | MB-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-18 | LEAF_CANDIDATE | MB-18 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-19 | LEAF_CANDIDATE | MB-19 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MB-20 | LEAF_CANDIDATE | MB-20 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-001 | LEAF_CANDIDATE | MCP-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-002 | LEAF_CANDIDATE | MCP-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-003 | LEAF_CANDIDATE | MCP-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-004 | LEAF_CANDIDATE | MCP-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-005 | LEAF_CANDIDATE | MCP-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-006 | LEAF_CANDIDATE | MCP-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-007 | LEAF_CANDIDATE | MCP-007 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-008 | LEAF_CANDIDATE | MCP-008 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-009 | LEAF_CANDIDATE | MCP-009 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-010 | LEAF_CANDIDATE | MCP-010 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-011 | LEAF_CANDIDATE | MCP-011 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-012 | LEAF_CANDIDATE | MCP-012 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-013 | LEAF_CANDIDATE | MCP-013 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-014 | LEAF_CANDIDATE | MCP-014 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MCP-015 | LEAF_CANDIDATE | MCP-015 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MOD-001 | LEAF_CANDIDATE | MOD-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MOD-002 | LEAF_CANDIDATE | MOD-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MOD-003 | LEAF_CANDIDATE | MOD-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MOD-004 | LEAF_CANDIDATE | MOD-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MOD-005 | LEAF_CANDIDATE | MOD-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MODMETA-001 | LEAF_CANDIDATE | MODMETA-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| MODMETA-002 | LEAF_CANDIDATE | MODMETA-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| NAV-001 | LEAF_CANDIDATE | NAV-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| NAV-002 | LEAF_CANDIDATE | NAV-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| NAV-003 | LEAF_CANDIDATE | NAV-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| NAV-004 | LEAF_CANDIDATE | NAV-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| NAV-005 | LEAF_CANDIDATE | NAV-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| NAV-006 | LEAF_CANDIDATE | NAV-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-01 | LEAF_CANDIDATE | P-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-02 | LEAF_CANDIDATE | P-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-03 | LEAF_CANDIDATE | P-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-04 | LEAF_CANDIDATE | P-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-05 | LEAF_CANDIDATE | P-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-06 | LEAF_CANDIDATE | P-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-07 | LEAF_CANDIDATE | P-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-08 | LEAF_CANDIDATE | P-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-09 | LEAF_CANDIDATE | P-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-10 | LEAF_CANDIDATE | P-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-11 | LEAF_CANDIDATE | P-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-12 | LEAF_CANDIDATE | P-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-13 | LEAF_CANDIDATE | P-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-14 | LEAF_CANDIDATE | P-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-15 | LEAF_CANDIDATE | P-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-16 | LEAF_CANDIDATE | P-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-17 | LEAF_CANDIDATE | P-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-18 | LEAF_CANDIDATE | P-18 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-19 | LEAF_CANDIDATE | P-19 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-20 | LEAF_CANDIDATE | P-20 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-21 | LEAF_CANDIDATE | P-21 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-22 | LEAF_CANDIDATE | P-22 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-23 | LEAF_CANDIDATE | P-23 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-24 | LEAF_CANDIDATE | P-24 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-25 | LEAF_CANDIDATE | P-25 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-26 | LEAF_CANDIDATE | P-26 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-27 | LEAF_CANDIDATE | P-27 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-28 | LEAF_CANDIDATE | P-28 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-29 | LEAF_CANDIDATE | P-29 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-30 | LEAF_CANDIDATE | P-30 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-31 | LEAF_CANDIDATE | P-31 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| P-32 | LEAF_CANDIDATE | P-32 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-01 | LEAF_CANDIDATE | Q-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-02 | LEAF_CANDIDATE | Q-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-03 | LEAF_CANDIDATE | Q-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-04 | LEAF_CANDIDATE | Q-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-05 | LEAF_CANDIDATE | Q-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-06 | LEAF_CANDIDATE | Q-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-07 | LEAF_CANDIDATE | Q-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-08 | LEAF_CANDIDATE | Q-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-09 | LEAF_CANDIDATE | Q-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-10 | LEAF_CANDIDATE | Q-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-11 | LEAF_CANDIDATE | Q-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-12 | LEAF_CANDIDATE | Q-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-13 | LEAF_CANDIDATE | Q-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-14 | LEAF_CANDIDATE | Q-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-15 | LEAF_CANDIDATE | Q-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-16 | LEAF_CANDIDATE | Q-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-17 | LEAF_CANDIDATE | Q-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-18 | LEAF_CANDIDATE | Q-18 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-19 | LEAF_CANDIDATE | Q-19 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-20 | LEAF_CANDIDATE | Q-20 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-21 | LEAF_CANDIDATE | Q-21 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-22 | LEAF_CANDIDATE | Q-22 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-23 | LEAF_CANDIDATE | Q-23 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-24 | LEAF_CANDIDATE | Q-24 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-25 | LEAF_CANDIDATE | Q-25 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-26 | LEAF_CANDIDATE | Q-26 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-27 | LEAF_CANDIDATE | Q-27 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-28 | LEAF_CANDIDATE | Q-28 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-29 | LEAF_CANDIDATE | Q-29 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-30 | LEAF_CANDIDATE | Q-30 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-31 | LEAF_CANDIDATE | Q-31 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-32 | LEAF_CANDIDATE | Q-32 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-33 | LEAF_CANDIDATE | Q-33 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-34 | LEAF_CANDIDATE | Q-34 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-35 | LEAF_CANDIDATE | Q-35 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-36 | LEAF_CANDIDATE | Q-36 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-37 | LEAF_CANDIDATE | Q-37 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-38 | LEAF_CANDIDATE | Q-38 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-39 | LEAF_CANDIDATE | Q-39 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-40 | LEAF_CANDIDATE | Q-40 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-41 | LEAF_CANDIDATE | Q-41 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-42 | LEAF_CANDIDATE | Q-42 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-43 | LEAF_CANDIDATE | Q-43 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-44 | LEAF_CANDIDATE | Q-44 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-45 | LEAF_CANDIDATE | Q-45 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-46 | LEAF_CANDIDATE | Q-46 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-47 | LEAF_CANDIDATE | Q-47 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-48 | LEAF_CANDIDATE | Q-48 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-49 | LEAF_CANDIDATE | Q-49 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-50 | LEAF_CANDIDATE | Q-50 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-51 | LEAF_CANDIDATE | Q-51 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| Q-52 | LEAF_CANDIDATE | Q-52 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| R-01 | LEAF_CANDIDATE | R-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| R-02 | LEAF_CANDIDATE | R-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| R-03 | LEAF_CANDIDATE | R-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| R-04 | LEAF_CANDIDATE | R-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| R-05 | LEAF_CANDIDATE | R-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| R-06 | LEAF_CANDIDATE | R-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| R-07 | LEAF_CANDIDATE | R-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| R-08 | LEAF_CANDIDATE | R-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| R-09 | LEAF_CANDIDATE | R-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| READ-001 | LEAF_CANDIDATE | READ-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-01 | LEAF_CANDIDATE | S-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-02 | LEAF_CANDIDATE | S-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-03 | LEAF_CANDIDATE | S-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-04 | LEAF_CANDIDATE | S-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-05 | LEAF_CANDIDATE | S-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-06 | LEAF_CANDIDATE | S-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-07 | LEAF_CANDIDATE | S-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-08 | LEAF_CANDIDATE | S-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-09 | LEAF_CANDIDATE | S-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-10 | LEAF_CANDIDATE | S-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-11 | LEAF_CANDIDATE | S-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| S-12 | LEAF_CANDIDATE | S-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-02-01 | LEAF_CANDIDATE | SET-02-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-02-02 | LEAF_CANDIDATE | SET-02-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-02-03 | LEAF_CANDIDATE | SET-02-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-02-04 | LEAF_CANDIDATE | SET-02-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-02-05 | LEAF_CANDIDATE | SET-02-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-02-06 | LEAF_CANDIDATE | SET-02-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-02-07 | LEAF_CANDIDATE | SET-02-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-02-08 | LEAF_CANDIDATE | SET-02-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-02-09 | LEAF_CANDIDATE | SET-02-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-02-10 | LEAF_CANDIDATE | SET-02-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-03 | LEAF_CANDIDATE | SET-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-04 | LEAF_CANDIDATE | SET-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-05 | LEAF_CANDIDATE | SET-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-06 | LEAF_CANDIDATE | SET-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-07 | LEAF_CANDIDATE | SET-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-08 | LEAF_CANDIDATE | SET-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-09 | LEAF_CANDIDATE | SET-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SET-10 | LEAF_CANDIDATE | SET-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-001 | LEAF_CANDIDATE | SM-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-002 | LEAF_CANDIDATE | SM-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-003 | LEAF_CANDIDATE | SM-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-004 | LEAF_CANDIDATE | SM-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-005 | LEAF_CANDIDATE | SM-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-006 | LEAF_CANDIDATE | SM-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-007 | LEAF_CANDIDATE | SM-007 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-008 | LEAF_CANDIDATE | SM-008 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-009 | LEAF_CANDIDATE | SM-009 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-010 | LEAF_CANDIDATE | SM-010 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-011 | LEAF_CANDIDATE | SM-011 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SM-012 | LEAF_CANDIDATE | SM-012 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SRC-001 | LEAF_CANDIDATE | SRC-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SRC-002 | LEAF_CANDIDATE | SRC-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SRC-003 | LEAF_CANDIDATE | SRC-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| SRC-004 | LEAF_CANDIDATE | SRC-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-01 | LEAF_CANDIDATE | T-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-02 | LEAF_CANDIDATE | T-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-03 | LEAF_CANDIDATE | T-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-04 | LEAF_CANDIDATE | T-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-05 | LEAF_CANDIDATE | T-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-06 | LEAF_CANDIDATE | T-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-07 | LEAF_CANDIDATE | T-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-08 | LEAF_CANDIDATE | T-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-09 | LEAF_CANDIDATE | T-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-10 | LEAF_CANDIDATE | T-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| T-11 | LEAF_CANDIDATE | T-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-001 | LEAF_CANDIDATE | UI-HOME-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-002 | LEAF_CANDIDATE | UI-HOME-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-003 | LEAF_CANDIDATE | UI-HOME-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-004 | LEAF_CANDIDATE | UI-HOME-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-005 | LEAF_CANDIDATE | UI-HOME-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-006 | LEAF_CANDIDATE | UI-HOME-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-007 | LEAF_CANDIDATE | UI-HOME-007 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-008 | LEAF_CANDIDATE | UI-HOME-008 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-009 | LEAF_CANDIDATE | UI-HOME-009 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-010 | LEAF_CANDIDATE | UI-HOME-010 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-HOME-011 | LEAF_CANDIDATE | UI-HOME-011 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-001 | LEAF_CANDIDATE | UI-SB-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-002 | LEAF_CANDIDATE | UI-SB-002 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-003 | LEAF_CANDIDATE | UI-SB-003 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-004 | LEAF_CANDIDATE | UI-SB-004 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-005 | LEAF_CANDIDATE | UI-SB-005 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-006 | LEAF_CANDIDATE | UI-SB-006 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-007 | LEAF_CANDIDATE | UI-SB-007 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-008 | LEAF_CANDIDATE | UI-SB-008 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-009 | LEAF_CANDIDATE | UI-SB-009 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-010 | LEAF_CANDIDATE | UI-SB-010 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-011 | LEAF_CANDIDATE | UI-SB-011 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| UI-SB-012 | LEAF_CANDIDATE | UI-SB-012 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| VIEW-COM-001 | GROUP_OR_CONTRACT | VIEW-COM-001 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| VIEW-COM-002 | GROUP_OR_CONTRACT | VIEW-COM-002 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| VIEW-COM-003 | GROUP_OR_CONTRACT | VIEW-COM-003 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| VIEW-COM-004 | GROUP_OR_CONTRACT | VIEW-COM-004 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| VIEW-COM-005 | GROUP_OR_CONTRACT | VIEW-COM-005 그룹/계약 | 하위 AC 합집합과 독립 공통 정책을 보존. leaf 수에 자동 가산하지 않음 |
| W-01 | LEAF_CANDIDATE | W-01 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-02 | LEAF_CANDIDATE | W-02 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-03 | LEAF_CANDIDATE | W-03 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-04 | LEAF_CANDIDATE | W-04 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-05 | LEAF_CANDIDATE | W-05 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-06 | LEAF_CANDIDATE | W-06 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-07 | LEAF_CANDIDATE | W-07 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-08 | LEAF_CANDIDATE | W-08 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-09 | LEAF_CANDIDATE | W-09 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-10 | LEAF_CANDIDATE | W-10 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-11 | LEAF_CANDIDATE | W-11 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-12 | LEAF_CANDIDATE | W-12 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-13 | LEAF_CANDIDATE | W-13 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-14 | LEAF_CANDIDATE | W-14 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-15 | LEAF_CANDIDATE | W-15 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-16 | LEAF_CANDIDATE | W-16 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-17 | LEAF_CANDIDATE | W-17 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-18 | LEAF_CANDIDATE | W-18 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-19 | LEAF_CANDIDATE | W-19 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-20 | LEAF_CANDIDATE | W-20 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-21 | LEAF_CANDIDATE | W-21 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-22 | LEAF_CANDIDATE | W-22 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-23 | LEAF_CANDIDATE | W-23 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-24 | LEAF_CANDIDATE | W-24 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-25 | LEAF_CANDIDATE | W-25 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| W-26 | LEAF_CANDIDATE | W-26 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |
| WRITE-001 | LEAF_CANDIDATE | WRITE-001 | 해당 ID의 원문 입력·출력·실패 조건 및 소비 화면을 보존 |

## 교차 조건의 최종 보존 원칙

1. 동일 이름·ID·파일명은 동일 레코드·기능·충돌의 증거가 아니다. Source/RecordRef와 실제 참조를 보존한다.
2. 공통 서비스와 화면별 조건은 공동 구현·독립 수락으로 연결한다. 카드/목록/Dropdown, Build/Viewer, 도감/설정, 게임 로드순서/FX 우선순위, Mod Export/문서 Export를 별도 계약 문맥으로 유지한다.
3. 현재 Viewer의 010~012 같은 범위 참조는 [구 Viewer 33개 정의](PLAN-01-LEGACY-VIEWER-33-CLAUSES.md)에 연결한다. 원문에 정의되지 않은 범위를 순번별 기능으로 추정하지 않는다.
4. 역사 보존의 유효 조건은 [503행](PLAN-01-HISTORICAL-503-EFFECTIVE-CONDITIONS.md), [26행 대체/제외](PLAN-01-SUPERSESSION-RECHECK.md), [GAP 보완 계약](PLAN-01-PRESERVATION-AC-AMENDMENT.md)으로 함께 읽는다.
5. HERO-VIS001~005는 사용자 결정에 따라 개별 요구사항이 없는 역사 참조로 처분한다. 확인된 Viewer 기능의 원문·AC를 유지한다.

## 검토의 한계

이 기준선은 source-qualified 계약 집합과 관계/보존 규칙을 고정한다. 808 또는743을 의미상 고유 기능 수로 표시하는 판정은 지원하지 않는다. 전체 원문 행간 의미 비교의 완결성은 별도 최종 검토 대상이며 새로운 숫자나 자동 문자열 중복 검사로 대신하지 않는다.
