# DP2-02 — 요구사항·AC·TV 정합화 검토 v0.1
2026-12-07 KST | REGISTER_SCOPED_REVIEW_COMPLETE / FULL_SCOPE_CANONICAL_TRACE_OPEN

## 완료 범위
MP09 G14/G15 등록 93개 전체를 현재 Notion 원문에서 정확 ID별 재조회. 표 행 89 + 불릿 4(EXP-CUR011~014). 고유93, 누락0. 기존 AC-G/COM-AC 18종 실제 원문과 TV-D/W 21종 선행 검증 원문 연결 확인. 93개 시험 설계 입력 존재(실제 실행0). AC/TV 참조 연결은 근거 있는 설계 제안이며 개별 AC/TV 동등성의 정식 승인 아님. TV-D09 NOT_RUN 기존 기록, TV-D 기타/TV-W 기존 상태를 제품 PASS로 승격하지 않음.
- CSET24/CV11: 원문 inline AC 유지(35). CV12~15 공통 조건 별도 계승. CSET012 R002/MEDIA M02/03 및 CV11 M01 그룹 보존.
- RPT25 그룹 + RPT17 무번호 개별: 26개 입력/기대/실패 조건 제안. RPT17 CL04의 2개 이상 Save와 비교 불가 조건; RPT19~26 조건부, 전체 기간/현재 준수 분리. 실제 DSON·챌린지·renderer는 DP2-08.
- EXP-CUR14 + CUR7/QUIRK6/MON5 = 32개: 기존 승인 출력/재사용 범위 및 MP09 초안 보존. 독립 AC 번호 신규 발급 없이 공유 AC와 도메인별 parameterized assertion을 제안; 공통 AC만으로 개별 결과를 모두 보장하지 않음. DP2-04/06/08에서 fixture, 정식 관계 결정.
- E04 54: R001 4 보존, 그룹32, MINT 제목11, DOC 문서7. 50개 leaf/정식 등가 미확인 유지. MINT 11 제목 재확인, DOC 7 원문 문서 조회 증거 별도. 4개 EXP-CUR011~014는 93에 포함, 총합산 금지. FAV004 번호 공백, BL-R04 PARTIAL, BL-R05 82/16, E03 91/45, IA15 유지.

## 전체 범위 추적 인계 (등록 93 외 그룹 포함, leaf 전수 보증 아님)
| 기존 그룹 | 담당 상세 Plan | 범위 |
|---|---|---|
| P-01~32/SRC-001~004 | DP2-03/09 | 공통 Source/탐색/읽기 |
| Q-01~52/CFG/FAV | DP2-03 | 검색/설정/즐겨찾기; FAV004 공백 |
| VIEW-COM/NAV/COM-X | DP2-03 | 기존 공유 계약 및 NAV19/ERR8 |
| HERO/HL/HC/HV/HB/HD/SM/HSET/HERO-VIS | DP2-03/09 | V1 6영웅 소분류 회귀 및 V2 승인 확장; ROSTER/EXP-HERO는 DP2-08 |
| MON-001~005 | DP2-04 | 등록 5개; 후보 MON006~020 미승격 |
| CUR-001~009/QUIRK-001~006 | DP2-04/06/08 | 등록13개, CUR008/009 그룹 보존 |
| DUN-001~004/INT-001~003 | DP2-05 | 기존 그룹 7개; 원문 개별 의미 미확인 |
| HAM-001~006/BUILD-001~003 | DP2-05 | 기존 그룹 9개; 원문 개별 의미 미확인 |
| CV-01~15/CSET-001~024 | DP2-06 | 35개 등록 + CV12~15 공통 원문 |
| MODMETA/MOD/ADV/MINT | DP2-07 | 기존 Mod Manager/연동 제목 및 공유 계약 |
| MB-01~20/CREATE-01~07 | DP2-07 | 기존 ModCreation/Workspace, CREATE 그룹 |
| LOC-001~027/CFG-03 L-01~27/LOCALIZE-01~07 | DP2-07 | 자원 관리자 번역 편입; LOC014 보류 |
| W-01~26/IMP-001~007 | DP2-07/09 | Workspace 공통 보호·이관 및 검증 |
| DOC-001~007/EXPORT-001/EXP-CUR/EXP-HERO/EXP-MON/EXP-DUN/HAM/CDX | DP2-08 | 문서 출력·전용 템플릿; DOC 문서 참조 |
| RPT-01~26 | DP2-08 | 등록26; 상세 조건 초안 |
| MCP-001~015/C01~12/T01~10 | DP2-09 | 기존 권한·연동 회귀; V1 불변 |

근거: [V2 TRACE](https://app.notion.com/p/42dc68f5db4c81878da5f44d7175ceff) 기존 그룹 역색인, [V2 baseline](https://app.notion.com/p/42dc68f5db4c81b7b706c6093105d2db), [DP2-02 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/390a46c153a23baa9e8be3453042ddc0fed48e93/docs/architecture/DP2-02-REQ-AC-TV-TRACE_v0.1.json). 실제 전체 분모/원문·개별 관계 확보 전 전수 추적 COMPLETE 금지. DP2-03은 별도 착수 가능하되 미해결 ID를 임의 확정하지 않고 도메인 상세 단계에서 추가 대조. V1 및 기존 ID/우선순위/권리/위험 불변. 신규 정식 REQ/AC/TV 0, 실제 제품 시험 0. 93의 등록 범위 검토 완료만 인정하고 DP2-02 전체는 PARTIAL / REVIEW.
