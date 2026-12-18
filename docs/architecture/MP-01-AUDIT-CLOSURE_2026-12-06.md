# MP-01 — V2 추적성 및 V1~V6 통합 Audit 종료 검토 기록
2026-12-06 KST | SCOPED_AUDIT_COMPLETE_OPEN_ITEMS_TRANSFERRED / FULL_SEMANTIC_AUDIT_NOT_COMPLETE | 기존 기준선 승인 및 기술 검증 상태 불변. 본 기록은 상위 Audit의 구조 검사와 예외 처분 종료이며 전체 개별 의미/구현 완료 선언이 아니다.

## 1. 불변 증거
- [V2 개별 추적성 및 49×16 적용 후보표](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e71adee8b129cda915f9f83db652f01e46c7bf5b/docs/architecture/MP-01-V2-TRACE-AUDIT_2026-12-06.json) — blob 407e649a8e3a11fe9078ad5ec5f68eb39b2d3eb6.
- [교차 구조 검사 원본](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/596bdc2c51ae23d6dd9caec01f4277eb3c6469aa/docs/architecture/MP-01-CROSS-VERSION-AUDIT_2026-12-06.json) — blob b202db05b20bbdcf89773d93e714c74b72ed4b8f. 아래 정정이 formal_current 필드 및 V3 집계 해석에 우선. 원본 증거는 덮어쓰지 않음.
- Master Inventory blob 2b0ea991fae5dc50f83b2c9fe27216d3e383c417; FIX-15 legacy pin blob 717d7a42436f2c1538f9a72a86dadb0a41f54efe; RC2 AC-TV blob a86f40666f08d60f691fd712f56e9b6c8424cb15; FIX-30 blob 535fcba5b3465257e40e6d1f83ebd8531e075d26.
- Notion [V2 TRACE](https://app.notion.com/p/42dc68f5db4c81878da5f44d7175ceff), [V2 AUDIT](https://app.notion.com/p/42dc68f5db4c816b8a82c07d85326685), [RESP](https://app.notion.com/p/42dc68f5db4c8128af90d744cd2f5d91), [MENU](https://app.notion.com/p/42dc68f5db4c81ffad86d1ac9de85584), [MASTER PLAN](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709).

## 2. V2 우선 검토
| Gate | 수행 및 발견 | 종료/후속 |
| --- | --- | --- |
| G13 | 9/49 승인 메뉴 원문 파싱; 49개 화면 × 16 공통 기능 = 784 검토 셀. 적용 후보 329, 조건부 후보 174, REVIEW 273, 기존 보호/책임 분리 8. 즐겨찾기 독립 화면 및 Raw 내부 11개 영역은 메뉴 분모 제외. | 후보 적용표 작성 완료; 화면별 필수/선택/해당없음 및 실제 기능 승인 V2 Detail Plan. G13 최종 OPEN. |
| G14 | 93/93 정식 등록 ID에 원문 또는 기존 재사용 행 연결. CSET24/RPT26/EXP-CUR14/CUR7/QUIRK6/MON5/CV11. 54 E04 처분 및 문서 템플릿5, CL14 그룹 추적 보존. | 등록 행 추적 완료; CV-11 개별 원문 미확보, 50 비개별 E04, 91/45 참조, 전체 V2 범위(93보다 큼) 의미 전수 미완료. BL-R04 PARTIAL. |
| G15 | CSET 24 원문 inline Given/When/Then; RPT 25 그룹 AC + RPT17 개별 무번호 AC; EXP-CUR14 정책행, CUR/QUIRK/MON/CV29 재사용행. 43 정책/재사용 항목 별도 개별 AC 근거 미확정. 공통 AC 검토 후보 별도. | 개별 증거 유형/미확정 목록화 완료; 그룹 AC의 세부 시험·정식 AC/TV 매핑 및 신규 후보군 확정 V2 Detail Plan. 기존 ID 무변경. |

공통 적용 후보는 화면별 확정 요건이 아니다. COM-AC01~12/AC-G01~15/MB 기존 계약을 우선 재사용하되 후보는 직접 검증 계약으로 승격 금지. V2-AC-C01~12, 도메인 MM/MC/LC/RP AC 후보는 정식 ID로 간주하지 않음. V2 R002 CSET-012 한 건(P1), CV-11 R001 그룹 재사용 유지. 14개 Clarify 정책 및 5개 템플릿 문서 기존 승인 보존. 전수 Notion 하위 문서/링크·개별 의미 감사 미완료. V2 Plan 실제 착수/제품 구현 승인 아님.

## 3. 교차 구조 검증 및 집계 정정
- V1 현행 등록 724, V2 93, 후속 4, 역사 33 = 854. 최초 교차 JSON의 V1=757은 역사33을 섞은 숫자, 1,985는 후속4 누락 및 역사 포함한 혼합 분모. 올바른 현행 등록 V1/V2 817 및 V3~V6 REQ/AC/TV 1,135를 단순 문자 ID 집합 검사할 때 1952; 후속 및 역사 포함 전체 검사 1989, 중복 0. 이는 기능 수/요구사항 완료율이 아님.
- V3 REQ↔AC 462/462, V4 96/96, V5 REQ↔AC 35/35 원문 내 단일 연결, V6 24/24. V3~V6 AC↔TV 양방향 역할 세트 차이 0: V3 508, V4 277, V5 115, V6 133. V6 조건 문구 포함 양방향/canonical edge 일치.
- V3 기존 RC2 539 = 영역 TV 고유 AC-TV 쌍 448 + 상위 gate 참조 91. FIX-30 영역 역할 부여 508 = active422/conditional60/context24/deferred2; 같은 쌍의 복수 역할을 제거하면 448. RC2 영역 쌍 대 FIX-30 영역 쌍 차이 0, RC2 외부 상위 gate 미등록 0. 따라서 539와 508은 다른 분모이며 기존 기준선 값 변경 없음. PH-TV15 보류 유지.
- V3 433, V4 407, V6 123 기존 참조 발생 건: literal 대상 미등록 0. 현재/역사/후속/기타 literal 구분: {"v3":{"current_id":385,"historical_id":0,"followup_id":0,"other_literal":48,"unregistered_literal":0},"v4":{"current_id":364,"historical_id":0,"followup_id":0,"other_literal":43,"unregistered_literal":0},"v6":{"current_id":123,"historical_id":0,"followup_id":0,"other_literal":0,"unregistered_literal":0}}. ID 존재는 의미 동일/필수 선행 증거가 아님.
- 순환 검증 범위: V1 PLAN-02-04 허용표 40노드/97간선; V5 선정 논리 후보 35/37; V6 24/28; 세 그래프 모두 위상 정렬 전 노드 방문·미등록 끝점 0. 실제 코드 import/전역 hard-dependency 그래프 전체 검증 아님.
- V4 THM6 + CM2 개정 대상 REQ/AC 8개 중복/미등록 0. V2 CSET-012 R002만. V3~V6 전 제품 계약 NOT_RUN.

## 4. 남은 사항의 명시적 담당 및 재개 조건
| ID | 담당/단계 | 재개·완료 조건 |
| --- | --- | --- |
| G13~15 | V2 Detail Plan | 화면별 필수/선택/NA 및 현행 V2 전체 세부 원문·AC/TV 직접 매핑, 누락 시 CR/승인. V2 실제 Plan 승인 후. |
| BL-R04 | V1/V2 해당 기능 Plan/Tasks | 이미 승인된 공통 계약/개별 원문만 사용; 현재 기능 구현 영향 발생 시 개별 근거 검증. |
| BL-R05 | 역사 증거 예외 | 82 미확인/16 부족 원문; 새 증거 또는 사용자 지시 있을 때만 재개. |
| IA-15 | MP-02~05 및 버전별 Detail Plan | 물리 호출/데이터 관계/실제 필수 의존성 확정 시 그래프 분리 및 순환 검증; 전체 의미 동일성 주장 금지. |
| G14(V5)/D06,D18(V6)/PH-TV15 | 각 버전 Plan/Verify | 연구/보류·권리·기술 게이트 유지, 실제 지원 승인 전 활성화 금지. |
| 7 위험/RIGHTS | A02~A06 및 기능별 Verify | 실제 Windows/DD1 증거 및 권리 확인; 제품 AC/TV NOT_RUN 유지. |

## 5. 판정
MP-01의 이번 상위 감사 수행 및 발견 항목 분류·인계는 종료. G13~15 최종 상세 확정 및 전수 의미/원문 검증까지 COMPLETE로 표시하지 않음. Master Plan 전체 Review 유지, 다음 작업 MP-02 전체 아키텍처 및 MP-03~05 공통 설계 검토. 기존 V1 10/10 조건부 Plan과 Tasks 진행 유지. 기존 기준선/ID/우선순위/권한/관계/실제 제품 코드/main 변경 없음. 신규 관리 산출물은 감사 증거만이며 단일 Master Inventory 대체 아님.
