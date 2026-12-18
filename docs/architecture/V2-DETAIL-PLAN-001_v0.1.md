# V2-DETAIL-PLAN-001 — V2 상세 설계 작업 계획 v0.1
2026-12-07 KST | STARTED / INPUT_STRUCTURE_CHECKED / CANONICAL_DETAIL_OPEN

## Scope
사용자 상세 PLAN 2 착수 지시에 따라 Master MP12 후속 V2 Complete Modding Toolkit 상세 설계로 해석. 기존 PLAN-02는 종료 상태 유지. V1 동결 및 독립 구현 계속. SDD-V2-BASELINE-001 v1.5 + 승인 MEDIA R002, RES R003~005, NAV A/C, ERR R001을 현행 입력으로 사용. 9/49 (즐겨찾기 독립 화면은 소분류 0, 도구 최종 5: 자원 관리자/모드 관리/모드 생성/내보내기/리포트). 제작자 가이드 모드 생성 내부, 번역 자원 관리자 편입. 이전 9/50 및 독립 번역 메뉴는 역사.

## DP2-01 — 입력 구조 확인
고정 GitHub 원본 4개를 직접 읽어 구조 재계산: 49 고유 화면 × 16 = 784 (M397/O342/N17/E28/U0), 93 고유 등록, NAV19 고유, ERR8 고유, E04 54 처분. CSET24 inline/RPT25 그룹/1 무번호/14 출력 정책 초안/18 재사용 초안/11 CV 기존 inline. 상세 32 신규 조건 초안은 공식 번호 아님. 93은 전체 V2 요구사항 수 아님. 50 E04 비개별/불충분, FAV004 번호 공백, BL-R04 PARTIAL/BL-R05 82/16, E03 91/45, IA15 유지. 원문 전체의 의미/실제 지원 대조는 DP2-02~09에서 수행. 원본 pin 및 행별 입력은 동반 JSON 참조.

## 작업 순서
| 작업 묶음 | 내용 | 입력 | 종료 기준 | 상태 |
|---|---|---|---|---|
| DP2-01 | 입력·기준선 및 인계 등록 | MP12, V2 v1.5 + 승인 CR, MP09 | 고정 원본 4개 및 범위·검증 상태 재계산; 93/784/19/8/54 구조 대조 | STRUCTURE_CHECKED |
| DP2-02 | 정식 요구사항·AC·TV 추적 | G14/G15, H02~06 | 93 등록과 실제 전체 범위 구분, 32 조건 처분, CV11/CSET24/RPT25, E04/FAV004/BL-R04/05/IA15 | READY |
| DP2-03 | 공통 화면·이동·오류·호환 | G13, NAV/ERR, MP08, H15~16 | 49 화면 물리 계약·16 공통 기능, Route/Back/dirty/stale, Home/상태바, 사용자 데이터 이관·복구 | WAITING |
| DP2-04 | 몬스터·골동품 | 승인 MON/CUR 문서 | 목록/뷰어/도감/스킨/설정 및 몬스터 구성; 관계·편집 경계·데이터·AC/TV | WAITING |
| DP2-05 | 던전·마을 | 승인 DUN/HAM 문서 | 목록 또는 모습/뷰어/구성/도감/스킨/설정; Scene/Encounter/시설 관계·검증 | WAITING |
| DP2-06 | 도감·전문/공용 편집 | CDX/CSET, CL02/03, MEDIA R002 | 19 기능/9 메뉴, 소유 정의와 참조 분리, CSET012 R002 및 수동 Batch | WAITING |
| DP2-07 | 자원 관리자·모드 관리/생성 | RES R003~005, MM/MC/LOC, H12/14/17 | 번역 전체 편입, Scene Composer/가이드, 지원 형식, Workspace 단일 쓰기·검증 | WAITING |
| DP2-08 | Report·문서 출력·Save 조회 | RPT/EXP, CL04, H17/H30 | RPT25 상세, 기존 템플릿, PPTX/XLSX/DOCX/TXT; Save RO·복수 비교·챌린지 조건 | WAITING |
| DP2-09 | 통합 서비스·기술 검증 계약 | MP07~11, 40/97, H08/H14/기술 위험 | 실제 DTO·권한·파일 지원·호환·회귀/fixture; 기존 위험 및 권리 미해소 차단 | WAITING |
| DP2-10 | 최종 검수·Tasks 인계 | DP2-01~09 | 정식 추적/승인·잔여 게이트/책임, V1 선행 능력 및 구현 진입 별도 승인 | WAITING |

## 설계 절차 및 종료 조건
각 영역별 원문 ID+Revision+출처 → 기능 경계 → 화면/컴포넌트/Route → 입력/처리/출력 DTO 및 서비스 → 정상/오류/취소/stale/미지원 상태 → 기존 AC/TV 재사용 또는 근거 있는 변경안 → fixture/검증 책임 → 사용자 검토. M은 지원 범위 내 필수, O는 개별 노출 선택, N은 직접 책임 아님, E는 조건부 전달. 화면 적용만으로 실제 지원 또는 새로운 컨트롤 의무를 선언하지 않는다. NAV19는 공통 AC+방향 파라미터 우선 검토, ERR8은 공유 Home 통합 계약+유형 fixture 우선 검토. 32 조건의 개별 정식 ID는 원문/중복 검토 후 필요할 때만 승인. RPT25 그룹 검증 상세화. V1 사용자 데이터/즐겨찾기/Pin/Route의 미해결 참조 보존, 복사 변환·검증·활성화 및 이전 정상본 유지.

## 보호와 게이트
원본 4종 및 Save RO; A13 단일 Workspace 변경, A14 검증, A17 별도 명시 Export, A18 문서 출력, A19/I12 진단. 권리 확인 전 외부 코드/자원 재사용 승인 금지. A01 DEFERRED, A02~06 별도 기술 검증, IDENTITY/WRITE/RUNTIME/SAVE/LOC2/LOADORDER/PACKAGE 및 RIGHTS OPEN. 실제 제품 테스트 이번 0, V1 Tasks/코드/main/Figma/LICENSE 변경 없음. DP2는 계획 관리 묶음(정식 Tasks/REQ/AC/TV 아님). DP2-01 구조 확인 완료 범위만 인정, DP2-02 정식 추적 다음. 상세 PLAN 종료 후 Tasks/Implement/Verify/UAT/Release 별도 승인.

## Sources
- [Master Plan](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709)
- [V2 Baseline](https://app.notion.com/p/42dc68f5db4c81b7b706c6093105d2db)
- [V2 Menu](https://app.notion.com/p/42dc68f5db4c81ffad86d1ac9de85584)
- [V2 Trace](https://app.notion.com/p/42dc68f5db4c81878da5f44d7175ceff)
- [MP-12-OPEN-ITEM-OWNER-AND-HANDOFF-REGISTER_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f4d73b89601a5a60b4ed8a5b576c9f3cb665131/docs/architecture/MP-12-OPEN-ITEM-OWNER-AND-HANDOFF-REGISTER_v0.1.json)
- [MP-09-G13-SCREEN-APPLICABILITY-APPROVED_v0.3.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/604eb8808d76e4a5e6876a490daf22fe5099696b/docs/architecture/MP-09-G13-SCREEN-APPLICABILITY-APPROVED_v0.3.json)
- [MP-09-G14-G15-V2-REGISTER-AC-REVIEW_v0.2.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e83317235f9668f338932a859880c0242e056f1d/docs/architecture/MP-09-G14-G15-V2-REGISTER-AC-REVIEW_v0.2.json)
- [MP-09-V2-NAV-ERR-AC-REUSE-REVIEW_v0.2.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e2c0f656be0bb4cc07db3c927bdb022ce4526c6d/docs/architecture/MP-09-V2-NAV-ERR-AC-REUSE-REVIEW_v0.2.json)
