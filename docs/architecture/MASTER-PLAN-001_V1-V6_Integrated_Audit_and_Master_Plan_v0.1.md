# MASTER-PLAN-001 — V1~V6 통합 Audit 및 Master Plan v0.1
2026-12-06 KST | REVIEW | 상위 논리 설계/감사 1차 완료, 전수 의미 감사·상세 설계·제품 검증 별도. 사용자 요청: V1~V6 통합 Audit → Master Plan 수립. 신규 문서 ID 및 작업 번호는 관리용 제안, REQ/AC/TV 발급 아님.

## 1. 권위 및 감사 증거
Notion 승인 원문 + 불변 Change Set/Revision 우선. 단일 Master Inventory 유지, 새 인벤토리 금지. 최신 branch docs/plan-01-traceability Master Inventory 읽기 확인 blob 2b0ea991fae5dc50f83b2c9fe27216d3e383c417. main에는 해당 문서 없음; 설계 브랜치에서 작업. 기존 동결 및 코드/main/우선순위 변경 없음.
| Version | 기준선 | 현행 계약 | Plan/실행 |
| --- | --- | --- | --- |
| V1 | [Notion](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68) | v1.0 + FIX-15/29; 724 등록 | PLAN01~10 조건부 승인; Tasks 진행 |
| V2 | [Notion](https://app.notion.com/p/42dc68f5db4c81b7b706c6093105d2db) | v1.5 + FIX-15/29 + MEDIA R002(CSET-012); 93 등록 | Specify 12/12, Clarify 14/14; 상세 Plan 별도 |
| V3 | [Notion](https://app.notion.com/p/42ec68f5db4c81608d32f62b200981b0) | 259 REQ/359 AC/136 TV, PH-TV15 보류 | PRE_PLAN_COMPLETE; 논리 PLAN Review |
| V4 | [Notion](https://app.notion.com/p/42ec68f5db4c8130a0ead38b5901524c) | 96/96/40, THM 6 + CM 2 R002 | PRE_PLAN_COMPLETE, 상세 Plan 별도 |
| V5 | [Notion](https://app.notion.com/p/42ec68f5db4c810987cee2117dcdb27b) | 35/35/17, 연구·보호 계약 | G14 OPEN, 실제 Plan/지원 별도 |
| V6 | [Notion](https://app.notion.com/p/42ec68f5db4c818f8b91c0aefd37b154) | 24/24/14, 연구·보호 계약 | D06/D18 OPEN, 실제 Plan/지원 별도 |

GitHub 불변 입력 (commit / blob):
- FIX-29: f2a0655aef9449d60541ac93c49898c1c3745bf7 / V1/V2 854 등록(724+93+4 후속+33 역사); duplicate_formal_ids=0 기록. E04 54 중 비개별/근거 부족 50, E05 템플릿 5. 808/146 적용 분류 및 805 연결은 별개 분모.
- FIX-30: 878498e61c8598ddeaf5533e02a68b434d3272f9 / 535fcba5b3465257e40e6d1f83ebd8531e075d26.
- V4 FINAL: e30d3aa3274569713a2521044056cb7f5d86404f / d17c0ff665539015ca71050b4f289cb85ea30928.
- V5 FINAL: a7f92fff58cab4aa1d06dd2661123f4dc49c6f9b / 4c33de77077ecb8383b3c7e21cbdc984ba0fcdf4.
- V6 FINAL: 8c9d96841c8d473ee3717d68a3e1c4d885fa2571 / aee5b0a567be5eb572e466c08b346c5be5eb656f.
- V2 MEDIA R002: de779878dedd3bc019d12a3db78829d468c4dafd / 4eaeb08d737be12ca779765d423f08ab82042616; 최신 동기화 66461b2a17bc03606667086718d60031561a0a82.
- V4 THM R002: 5a0b2a7bd1738f742d06624e5b0e5aacbba83f0b / ddefe8413a51c04d23fe8a7409605408eb9c1641.
- V4 CM R002: f552be02ec220241600b85695e4d52f125885fd3 / 168f3882989b6d4d3e7158d3e8245e15457f3794.
- [V1 PLAN-001](https://app.notion.com/p/42bc68f5db4c812490dfef16ad798921), [TASKS-001](https://app.notion.com/p/42ec68f5db4c81b39cffe0071550cd8b), [V3 논리 PLAN](https://app.notion.com/p/42ec68f5db4c815f98c8d7e0d23a7691), [V2 AUDIT](https://app.notion.com/p/42dc68f5db4c816b8a82c07d85326685), [ROADMAP](https://app.notion.com/p/42bc68f5db4c81fa949fc2e8a96e7897).

실제 재계산: V3~V6 고정 JSON의 REQ 414, AC 514, TV 207 = 총 1,135 ID, 각 유형/버전 및 전체 문자 ID 중복 0, 누락된 ID 필드 0, V3/V4 REQ→AC 미등록 참조 0, V6 133 edge의 REQ/AC/TV 끝점 미등록 0, REQ 실행 상태 전부 NOT_RUN. R002 파일 직접 파싱, V2 개정 1, V4 개정 6+2, 신규 정식 ID 0(개정 수량/기존 검사 기록). 모든 관계의 의미/양방향 또는 V1/V2 전수 원문을 이번에 재검증한 것은 아님. V3 462/433/539, V4 407 참고/277 역할, V5 115 역할/37 논리 후보, V6 133 역할/28 논리 후보는 승인 계약의 수량이며 전역 hard dependency graph가 아님.

## 2. 통합 Audit — 영역별 처분
| 관리번호 | 충돌/누락/의존성 | 처분 및 게이트 |
| --- | --- | --- |
| IA-01 | V1/V2 불완전 원문/개별 매핑: BL-R04 PARTIAL, BL-R05 역사 82/16, E04 50/54 | 동등성/ID 병합 금지; 새 근거 또는 요청 때만 역사 재조사. 현행 원문 V2 G13~15 전수 추적은 후속. |
| IA-02 | V2 Media R002 / V4 THM·CM R002 및 V5 시네마틱 | CSET-012 R002 공용 리소스; CV-11 그룹만, V4 기존 형식 완성 영상/내장 오디오·회고록 등록; V5 엔진/슬롯 확장은 연구. MT-A~E/THM T01~10/CM CT01~07은 조건부 후보, 신규 TV 아님. 영상 편집·인코딩·별도 오디오 동기화·은행/폰트 제작 제외. |
| IA-03 | Source 탐색 순서와 실제 load order, 다중 출처 동일 ID | Source/RecordRef/revision, provider/effective view 분리. 실제 우선순위 추측 금지; A05 및 RISK-IDENTITY/LOADORDER. |
| IA-04 | 조회/편집/분석/제작 책임 중복 | 공용 정의 도감 설정(V2), 소유 정의/참조 전문 설정, 공용 Loot 전용 편집기 보류. V3 MA/DRE/GSE/MTL 조회·가상 분석, V4 창작 기획→기존 Workspace; 별도 write engine 금지. |
| IA-05 | 저장/Export/Apply/문서 출력 혼동 | WorkspaceService 단일 변경, A16→A13 committed registry 계약, SAVE_BLOCK/EXPORT_BLOCK 분리. Report 분석, DocumentExportService 문서 출력, Custom Mod Export 별도. 승인·복구·권리 체크. |
| IA-06 | V2 수동 Batch vs V3 자동화 vs V4 사용자 도구 | 기존 승인된 단일 편집 계약 재사용, 분석/가상 실행→명시 승인→변경. V3 A0~A5 독립 권한; 예약/상주/무인 변경 및 임의 스크립트/Plugin SDK 미승인. |
| IA-07 | Localization 기본/고급/AI | V1/V2 보호 토큰·fallback 및 승인 번역, V3 AL 후보/문맥/검수, V4 사전 생성 외부 MCP만, V5 실시간 대사 연구. MCP OFF, 명시 전송·비용·실행 승인 분리, 미승인 후보 적용 금지. |
| IA-08 | Spine/그래픽/게임 엔진 | V1 Preview는 Runtime Adapter, Bone 표시와 time playback; V5 GFX는 게임 런타임 연구 별도. 기존 Vector 표현/후속 승인 원문 대조 없이 추가 금지. A02/A03, visual_correctness UNVERIFIED. |
| IA-09 | Save Report/플레이 분석/지속 상태/외부 연동 | V2 보유 Save 수동 비교, V3 PH 수동 분석, V5 별도 지속성 연구, V6 Bridge 격리 연구. 실제 Save RO, 자동 수집/새 필드/실시간 감시 임의 도입 금지. A06, PH-TV15, G14, D06/D18 OPEN. |
| IA-10 | V4 시스템/경제/스토리·던전 vs V5 엔진 vs V6 외부 I/O | 기존 포맷/기법 검증→V4; 엔진 의존 확인 후 V5 후보; 범용 게임 간/방송/기기 I/O는 V6. 불명=연구, 실패만으로 엔진 필요 단정 금지. |
| IA-11 | UI 메뉴 및 데이터 계승 | V1 9/51, V2 9/49, V3 10/57 유지. V4 A안 모드 생성 내부 우선; 실제 메뉴/Route 및 V5/V6 UI 별도. Source/RecordRef/Route 보존, 미해결 참조 남김, 확인 후 백업/복사본 변환/검증/활성화, 실패 이전 정상본. |
| IA-12 | 기술·권리·시험 상태 혼동 | 기능별 게이트만 적용; V1 PLAN/TASKS 전체 차단 아님. A02~A06 일부 기술 증거와 제품 AC/TV 구분. 실제 제품 검증 NOT_RUN. RIGHTS 및 7 위험 OPEN. |
| IA-13 | 기존 모드와 원본 차이 기능 | V3 MA 모드 구성·차이·충돌 후보 존재; 신규 요구 자동 생성 금지. 파일/레코드/속성별 범위 확인은 V3 Detail Plan. |
| IA-14 | 문서 상태와 실제 구현 상태 | TASKS-001 최신 조회 T04 IN_PROGRESS, PR25 병합/CI 262 passed 기록, PR26 draft/CI 진행 기록(실시간 CI 재조회 아님). V1 재시작 금지, 실제 PR 검토·승인 기존 흐름. |
| IA-15 | 전수 교차 관계/호환성 | V3~V6 ID 구조 검사 PASS, V1/V2 전체 원문/AC 및 관계 의미, 전역 순환·직접/조건부/참고 구분 전수 검증 미완료. 단계별 Plan/별도 감사에서 검증; 결과 없으면 PASS 금지. |

## 3. Master Plan — MP-01~12 (상위 계획, 신규 제품 기능 승인 아님)
| MP | 영역 | 공통 설계 및 산출물 | 완료 조건 |
| --- | --- | --- | --- |
| 01 | 통합 요구사항 Audit | 위 처분 + 기존 기준선/CR 포인터/정확 ID·개정 등록; 단일 Inventory | 구조검사 기록 및 잔여 이슈 소유/처분; 원문 미확보 표시 |
| 02 | 전체 아키텍처 | 기존 V1 40 모듈/97 직접 간선 보존; UI→Service→domain/index→adapter; V2~6 확장 경계 | 후속 기능이 V1 실행 필수 의존성이 되지 않음; 신규 물리 모듈 승인 별도 |
| 03 | 데이터 | Source/RecordRef/revision/raw/normalized/evidence, snapshot·유효 데이터 구분; index/cache 재생성 | 동일 ID 복수 출처 및 미지원 필드 보존; DB/DTO 상세는 버전 Plan |
| 04 | 관계 | Direct ID/file evidence, 역참조, 영향/조건/참고 구분; 불명은 미해결 | 관계 provenance, 필수 의존성 검증, cycle 검사; 그룹 참조 승격 금지 |
| 05 | 서비스 | 기존 Source/Scanner/Parser/Index/Search/Viewer/Localization/Relation/Navigation/Resource/Workspace/Validation/Export 재사용. 분석·창작·연동은 논리 소비자/격리 경계 | 단일 쓰기, read-only query, 승인·오류·revision 공통 계약; API 시그니처 별도 |
| 06 | UI/UX | AppShell/Sidebar/상태·공통 컴포넌트·메뉴·Route 재사용; domain detail / analysis / creation 분리 | 기존 메뉴·Figma 상태 보존, 미지원 안내, 상세 UI 및 실 렌더 검증 별도 |
| 07 | Workspace | 복사→초안→검증→승인→commit→명시 Export; failure recovery, 별도 DocumentExport | 원본 불변; SAVE_BLOCK/EXPORT_BLOCK; 실패 롤백 및 출력 격리 실증 |
| 08 | 호환성 | 사용자 데이터 계승, version/revision migration, read-only old export, 권한 초기값 OFF | 백업, 변환본 검증, 실패 복구 및 미해결 참조 보존 테스트 |
| 09 | 기술 검증 | A01 deferred; A02 Qt/WebEngine, A03 Spine, A04 LOC2, A05 load order/package, A06 Save/DSON; 위험/권리 매트릭스 | 각 기능 실증·지원 분류 후에만 기능별 활성화/출력, NOT_RUN과 CI 구분 |
| 10 | 개발 로드맵 | V1 Tasks→Implement→Verify; V2 상세 Plan→Tasks→Implement→Verify; V3→V4 순차; V5/V6 연구 게이트 | 단계별 승인 및 선행 능력 확보, 실패 범위만 보류 |
| 11 | 확장성 | 기존 형식/조합/엔진/외부 I/O/불명 분리; 확장 Adapter 인터페이스 후보만 검토 | 미래 기능 선구현/미승인 외부 쓰기·런타임·SDK 금지 |
| 12 | 통합 검수 | REQ→AC→TV 역할+Plan/Task/코드/테스트 증거, 이전 버전 회귀 | ID/Revision/근거/검증 결과 추적; 범위 및 정책 변경은 CR 승인 |

## 4. 버전별 진입 및 완료
V1: 기존 승인 PLAN-001/TASKS-001 계속. 최신 기록 T04 Workspace(실제 PR/CI 재조회 후 기존 정책대로). V1 구현/검수 기준 40/97, 805/69 유지; 7 위험과 권리 기능별로 차단. V2: V1 실제 계약/회귀·마이그레이션 검토→V2 전수 ID/AC 및 G13~15 매핑→도감/전문 Viewer·기존 형식 편집·Report/문서 출력·Media R002 상세 설계→기능별 검증. V3: 기존 논리 13영역 및 754 포인터 유지, V2 의존 계약 검토→COM/NAV→MA/DRE/GSE/MTL→CS/BA 및 PH/PERF→AMM/BAA/AL→NAV 회귀; PH-TV15 유지. V4: V3 근거 및 V2 제작 계약→THM/CM R002 및 창작 계획/스토리/시스템·경제·던전/사용자 도구; 실제 엔진 의존이면 V5 연구로 분리. V5: G14 및 실제 엔진/권리 근거→격리 실험→지원 분류→별도 승인된 기능만 계획/실행. V6: D06/D18, V5 관련 실증→Bridge 관측/격리/이벤트 처리→개별 게임/방송/기기 연동 검토; 연결·전송·비용·실행·기기 출력·보존·배포 별도 승인. V5/V6는 요구사항 승인만으로 구현 일정 보장하지 않음.

## 5. 상태 및 다음 작업
REVIEW_READY_WITH_OPEN_GATES (1차 상위 Audit 및 논리 Master Plan 작성). IA/MP 번호는 문서 내 관리 번호. 사용자 승인 전 상위 정책 변경 없음. 7 위험: IDENTITY/LOC2/LOADORDER/RUNTIME/SAVE/WRITE/PACKAGE, RIGHTS OPEN. V1/V2 전수 원문 및 semantic crosswalk, 직접/조건부/참고 의존성 전수 확인, 실제 Windows/DD1 제품 시험, 물리 설계, 최신 CI 검증 미완료. 먼저 MP-01 잔여 중 현행 V2 G13~15 및 전역 관계 유형 검토, 역사 82/16 임의 재조사 금지. MP-02~12 상위 계약 Review 및 승인 후 버전별 상세 Plan에 반영; V1 진행 자체를 멈추지 않음. 기존 기준선·ID·우선순위·AC/TV·코드/main 변경 없음.
