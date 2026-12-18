# SDD V5 Phase G — Integrated Audit v0.1 Review

Notion audit authority: https://app.notion.com/p/42ec68f5db4c8186b7dafbcc87946e3d

## Phase G — V5 통합 중복·누락·충돌·의존성 Audit (v0.1 Review)

2026-12-06 KST. 사용자 요청에 따라 현행 V5 35개 상세 REQ/35 AC/17 고유 TV/6 CL, 7 도메인, V1\~V4 현행 기준선 및 V4 두 R002를 대조했다. PHASE\_G\_DOCUMENT\_REVIEW\_COMPLETE / 최종 기준선 미승인. 35개 REQ별 책임·기존 범위·이슈 대응 확인. 16개 검토 이슈 중 13개 문서 보완, 3개 범위/기술/사용자 결정 대기(G11/G13/G14). 문서 보완은 본 중앙 Audit의 현행 후보 보완 계약을 의미하고 기존 도메인 원문/ID/우선순위는 보존한다. 신규 정식 또는 후보 REQ/AC/TV/CL ID 0, 삭제/병합 0. G01\~16은 감사 추적 번호이며 REQ ID 아님. 실제 기술·제품 PASS 아님.

## 기준 및 검토 범위

- <mention url="https://app.notion.com/p/42ec68f5db4c81418ccee7463a94d5ce">SDD-V5-SCOPE-001 — V5 게임·엔진 확장 범위 및 초기 요구사항 — v0.3</mention> 및 도메인 7개 상세 원문: <mention url="https://app.notion.com/p/42ec68f5db4c81bbaa7fc6d1236a740d">SDD-V5-COM-001 — 공통 보호 및 실행 승인 계약 — v0.1</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c818c83e6ef20a859470a">SDD-V5-ENG-001 — DLL·엔진 확장 — v0.1</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c8197a9f8e3b1e272cebd">SDD-V5-AI-001 — 실시간 AI 대화 및 상호작용 — v0.1</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c8117ba43d0ce55ea985f">SDD-V5-SYS-001 — 신규 게임 시스템 — v0.1</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c810ba733dc4d9322090f">SDD-V5-ECO-001 — 경제 시스템 확장 — v0.1</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c813fa946efb7c4dedca5">SDD-V5-DUN-001 — 던전·캠페인 및 신규 난이도 확장 — v0.1</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c81d5a32ee3ae599c10d6">SDD-V5-GFX-001 — Graphics & Runtime UI Expansion — v0.2</mention>. GFX의 과거 v0.1 TV 표는 이력으로 제외하고 v0.2 3개 TV만 집계. TV-10 공유는 고유 TV 1개.
- <mention url="https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68">SDD-BASELINE-001 — SDD v1 요구사항 기준선 및 개발 인계 — v1.0</mention>, <mention url="https://app.notion.com/p/42ac68f5db4c816b8767deef19534586">REQ-HERO-SKIN-001 — 영웅 스킨 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/42dc68f5db4c81b7b706c6093105d2db">SDD-V2-BASELINE-001 — V2 요구사항 통합 기준선 — v1.5</mention>, <mention url="https://app.notion.com/p/42dc68f5db4c81c18e6cd91993b40f3e">SDD-V2-MC-001 — 모드 생성 공통 요구사항 — v1.1</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c81608d32f62b200981b0">SDD-V3-BASELINE-001 — V3 요구사항 통합 기준선 — v1.0</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c8123b99fe5fd208c0fe8">SDD-V3-GSE-001 — V3 게임 시스템 탐색기 — v1.0</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c8173b0e0d7ee82fd5910">SDD-V3-BAA-001 — V3 일괄 조정 및 자동화 — v1.0</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c813a917dea035fba49a6">SDD-V3-MA-001 — V3 모드 분석기 — v1.0</mention>.
- <mention url="https://app.notion.com/p/42ec68f5db4c8130a0ead38b5901524c">SDD-V4-BASELINE-001 — V4 최종 요구사항 기준선 — v1.0</mention> 현행 R001 + THM R002 + CM R002 (8개 REQ/AC 개정, 96/96/40, 407 참조/277 역할 유지). 두 고정 Change Set 직접 재조회: [THM R002](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/5a0b2a7bd1738f742d06624e5b0e5aacbba83f0b/docs/architecture/INV-V4-CR-THM-001_R002_Change_Set.json), [CM R002](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f552be02ec220241600b85695e4d52f125885fd3/docs/architecture/INV-V4-CR-CM-001_R002_Change_Set.json). <mention url="https://app.notion.com/p/42ec68f5db4c819c86cdd03a9328f04c">CR-V4-THM-001 — 대형 오버홀·콘텐츠 확장 요구사항 변경 — v1.0</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c81519ebbd2093daad672">CR-V4-CM-001 — 시네마틱 및 선조의 회고록 제작 변경 — v1.0</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c815ca834ce513d4ee6cb">SDD-V4-STY-001 — 스토리 제작 — v1.0</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c81c88020c5b400a1276b">SDD-V5-R002-001 — V4 추가 요구사항 영향 및 V5 반영 — v0.1</mention>, <mention url="https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c">BM-V4-THM-001 — 오버홀 비교 표본 확보 및 분석 준비 — v0.1</mention>.
- <mention url="https://app.notion.com/p/42bc68f5db4c81fa949fc2e8a96e7897">SDD-ROADMAP — V1~V6 통합 로드맵 및 모딩 연구 — 초안</mention> 및 기존 V1\~V3 동결, V1 구현 우선. V4 추가 변경 최신 조회 시점 기준. 검토 범위는 35개 현행 V5 원문과 선행 기준선/직접 관련 원문 및 R002 대조이며, V1/V2 역사 원문 전수 복구/모든 과거 개별 ID 의미 동등성 재감사는 아님. BL-R04/05, 82/16 예외 보존.

## 35개 개별 검수표

아래 선행 계약은 출처/재사용/조건 참조이며 전부 필수 선행을 뜻하지 않는다. 각 V5 ID는 현행 AC 1개와 연결; 직접/조건/회귀 TV 정합화는 Phase H. 보완은 G01\~16 참조. 연구 기능은 엔진 필요성 검증 후 별도 구현 승인.

| V5 REQ | 선행 계약/범위 | 이슈 | 현행 책임 및 보완 방향 | 처분 |
| --- | --- | --- | --- | --- |
| V5-COM-001 | V3 GSE-014/015; V4 COM-008 | G01,G12,G13 | 5분류·기존 형식 우선, 미확인 연구 분리 | 재사용/범위 |
| V5-COM-002 | V1 공통/EDIT; V2 MC; RIGHTS | G03,G16 | 원본 4종/Save RO, 권리·승인 별개 | 보호 |
| V5-COM-003 | V1 공통 서비스; V2 MC; V3 MA/BAA; V4 COM | G01,G12,G16 | 기존 소유 서비스 및 A16→A13 재사용, 새 엔진 중복 금지 | 재사용 |
| V5-COM-004 | V3 BAA-025; V2 MC; V4 기준선 | G03,G05,G16 | A0\~A5와 런타임/전송/비용/배포 승인 독립 | 보호 |
| V5-COM-005 | V2 게이트; V3 GSE/AMM; V4 THM-011 R002 | G02,G04,G12 | 실패/복구 정책, 결과 증거 및 stale 판정 | 보호 |
| V5-ENG-001 | V3 GSE-014; 로드맵 V5 | G01,G14 | 빌드별 접근 증거, 권리·API/ABI 미확인 분리 | 엔진 연구 |
| V5-ENG-002 | V3 GSE-014; V4 COM-008 | G01,G13,G14 | 대안 및 엔진 필요성; 기존 기법 가능하면 환원 | 엔진 연구 |
| V5-ENG-003 | V3 GSE-015; V4 SYS-011/DUN-011 | G04,G05,G06,G13 | 읽기 관측 제공자, 실제 사건/추정/누락 구분 | 엔진 연구 |
| V5-ENG-004 | V3 BAA-025; V4 보호 계약 | G02,G03,G14 | 승인된 격리 실행·비활성화 실증; COM 정책 소비 | 엔진 연구 |
| V5-ENG-005 | V3 AMM; V4 THM-009 R002 | G02,G04,G12,G14 | 공통 환경 행렬·실제 로드, 도메인별 결과 소비 | 엔진 연구 |
| V5-AI-001 | V1 MCP; V4 AIC/CL-V4-02 | G05,G15 | 실제 게임 대화 표시; 사전 생성·실제 호출 구분 | 엔진 연구 |
| V5-AI-002 | V3 AL; V4 AIC/STY; V1 MCP | G05,G06 | 최소 문맥·Source·실제 개체 확인, 보호 토큰 | 엔진 연구 |
| V5-AI-003 | V1 MCP; V3 BAA-025; V4 AIC | G03,G05 | 대사만 허용, 게임 상태 및 명령 권한 없음 | 보호 |
| V5-AI-004 | V1 MCP 기본 OFF; V4 CL-V4-02; V6 경계 | G03,G05 | 전송/비용/연결 승인 별도, 제공자 미채택 | 보호 |
| V5-SYS-001 | V4 SYS-002/003/004/011; V3 GSE | G06,G07,G13 | 공통 상태 정의·인스턴스 및 수명주기 | 엔진 연구 |
| V5-SYS-002 | V4 SYS-003; CL-V4-03; Save RO | G06,G13,G14 | 상태 저장/복원 공통 계약; 새 저장 미승인 | 엔진 연구 |
| V5-SYS-003 | V4 SYS-005\~008; V4 STY | G06,G10 | 실제 관계·질병·변신·전투 효과, 표시만 GFX | 엔진 연구 |
| V5-SYS-004 | V4 STY-003\~010 + STY-002/005 CM R002 | G07,G13 | 사건 상태/분기/재발동 공통, 회고록 상태 연구 조건 | 엔진 연구 |
| V5-ECO-001 | V4 ECO-002/003/009\~011; CL-V4-04 | G08 | 통화/가격 산정 소유, 실제 차감은 ECO-003 | 엔진 연구 |
| V5-ECO-002 | V4 ECO-004/006/007; SYS 상태 | G08,G15 | 주기/중복 사건 처리, 거래 일관성 참조 | 엔진 연구 |
| V5-ECO-003 | V4 ECO-005/008; V2 보상 소유 | G08,G16 | 자원/시설 결과 일관성, 실제 원자성 미확인 | 엔진 연구 |
| V5-DUN-001 | V4 DUN-003/004/010/011 | G09 | 구조·경로·도달 가능성, 실행 시점 DUN-003 | 엔진 연구 |
| V5-DUN-002 | V4 DUN-002/005/006/007/009; STY CM R002 | G07,G13 | 캠페인 단계/해금·퀘스트 완료, TV-10 공유 | 엔진 연구 |
| V5-DUN-003 | V4 DUN-AC03/11; ENG 안전 | G09,G15 | 실제 생성 시점·부분 실패·복구, DUN-001 구조 소비 | 엔진 연구 |
| V5-DUN-004 | V4 DUN-008 R002 C06 | G09,G12,G14 | 난이도 등록 독립, 기존 형식 환원; UI는 GFX 조건 | 엔진 연구 |
| V5-GFX-001 | V1 HS-03/Viewer; V4 THM-008 | G10,G14 | 상태창 실제 렌더, 기존 미리보기 아님 | 엔진 연구 |
| V5-GFX-002 | V1 HS-03; V4 DUN/THM | G09,G10,G14 | 탐험 표시만, 구조/이동 판정 불변 | 엔진 연구 |
| V5-GFX-003 | V1 HS-03/12\~13; V4 SYS | G10,G12,G14 | 전투 표시·FX/클릭 정합, 논리 대형 불변 | 엔진 연구 |
| V5-GFX-004 | V1 HS 미리보기; V4 THM-008 | G10,G11 | 표시 좌표/피벗, 실제 위치·판정 불변 | 엔진 연구 |
| V5-GFX-005 | V1 Source/Hero; SYS-001 | G06,G11 | 클래스/개체 ID 및 적용값, 이름 기준 금지 | 엔진 연구 |
| V5-GFX-006 | V1 HS-01/06/12\~13; V4 THM-008 | G10,G11,G12 | 스킨 선택 계약 소비, 팔레트/병합 중복 금지 | 엔진 연구 |
| V5-GFX-007 | V4 THM-008; DUN 구조 | G10,G11 | 카메라와 로컬 스케일 구분, 시야·입력 | 엔진 연구 |
| V5-GFX-008 | V2 전문 UI/소유; V4 THM-008; DUN-004 | G10,G12,G13 | 시각 슬롯/논리 용량·난이도 등록 분리, CM UI 조건 | 엔진 연구 |
| V5-GFX-009 | ENG-003; SYS 상태; V4 THM-008 | G06,G11,G15 | 장면 선택 및 충돌 정책, 상태 생성 없음 | 엔진 연구 |
| V5-GFX-010 | V1 HS-19/Workspace; SYS-002 | G03,G11,G16 | 설정 프리셋과 게임 Save 구분, 저장 방식 미채택 | 엔진 연구 |

## 이슈 및 해결안 (현행 후보 보완 계약)

| Audit ID | 종류 | 대상 | 보완/해결 계약 | 처분 |
| --- | --- | --- | --- | --- |
| G01 | 중복/경계 | COM-001/003 ↔ ENG-001/002; V3 GSE/V4 COM | 분류와 기존 책임 재사용은 COM, 빌드별 접근 증거와 확장 대안은 ENG. 기존 형식/조합 검증/엔진 의존/외부 I/O/불명 5분류; 기존 형식 확인 시 기존 담당에 환원, 불명은 연구만. 새 분석/편집 엔진 금지. | 문서 보완 |
| G02 | 중복/책임 | COM-005 ↔ ENG-004/005 ↔ GFX TV-16 | COM 실패/복구 정책, ENG 격리·비활성화/환경 실증, 각 도메인 기능 검증. TV-03/06 공유, TV-16 GFX 특화 조건·회귀만. 결과/시험 정의 중복 생성 금지. | 문서 보완 |
| G03 | 충돌/권한 | COM-002/004, AI-003/004, GFX-010 및 모든 실행 | A0\~A5 및 연구/구현/실행/배포, 외부 전송/유료 호출 독립 승인. A3/A4/A5 또는 설정 저장이 런타임 실행권 아님. 실험 권리 확인·격리·복구 계획·대상/환경/revision 일치 필수. 미승인 실제 실행 금지. | 문서 보완 |
| G04 | 누락/증거 | COM-005/ENG-003/005, 모든 AC/TV | NOT\_RUN은 실행 상태, BLOCKED는 실행 불가 사유, UNKNOWN은 능력/근거, FAIL은 실제 실패, PASS는 시험 범위 충족. 문서/정적/가상/fixture/실게임 증거 구분. 미실증의 정확한 보고가 연구 계약의 문서 검토를 충족할 수 있으나 기능 지원·실게임 PASS는 아님. 환경/revision 변경 관련 증거 stale, N/A·제외·미확인 분모 별도. | 문서 보완 |
| G05 | 충돌/경계 | AI-001\~004 ↔ V1 MCP/V4 AIC/V6 | V1 외부 AI 주도 MCP와 V4 사전 생성은 재사용 후보, 게임 내 AI 호출 경로 미확인. AI-004 연결/전송/비용 승인→AI-002 최소 문맥→AI-003 응답 검증→AI-001 표시; AI-001 요청 사건은 입력일 뿐 필수 의존 역방향 아님. 기본 OFF·수동/기본 대사, 새 유료 호출 차단, 비밀 제거, 자체 Provider/범용 외부 I/O 미승인. | 문서 보완 |
| G06 | 중복/식별 | ENG-003/SYS-001/002/AI-002/GFX-005/006/009/ECO/DUN | Source/RecordRef 정의와 실행 중 실제 개체·캠페인·장면 ID 분리, ENG 관측과 SYS 상태 정의/수명주기 분리. 소비자가 자체 게임 상태/개체 ID를 창조하지 않음. 불명은 대상 범위 축소를 명시 승인하거나 차단; 이름/클래스로 개체 추정 금지. | 문서 보완 |
| G07 | 중복/의존 | SYS-001/002/004 ↔ DUN-002, TV-10 | SYS 공통 상태·지속성·이야기 사건 전이; DUN 캠페인 단계·Region/Quest/해금/진행 결과. DUN은 SYS 소비, SYS는 DUN 결과를 관측/참조만(역방향 필수 의존 아님). TV-10 canonical SYS; DUN-AC002 직접 공유, AC003/004 조건. 보상은 기존 소유/ECO 거래 조건. | 문서 보완 |
| G08 | 중복/의존 | ECO-001/002/003 ↔ SYS/DUN | 가격/통화 규칙 ECO-001, 주기/이벤트 중복 ECO-002, 차감/지급/시설 결과 ECO-003. 가격 산정이 거래 실행을 요구하지 않음; 주기 작업의 거래 적용만 조건. 결제 일관성·원자성/롤백·부족/부채 정책 미실증, 부분 성공 금지. 보상 소유 우회·외부 게임 거래 금지. | 문서 보완 |
| G09 | 중복/의존 | DUN-001/003/004 ↔ GFX-002/008 | 구조 의미/경로 DUN-001, 실제 생성/변경 시점 및 복구 DUN-003, 난이도 정의/등록 DUN-004. 기존 무작위 생성 및 단계 조정 V2\~V4, 신규 등록이 기존 형식 가능하면 환원. UI 표시·난이도 실제 등록 독립, GFX는 조건 참조로만 연결. | 문서 보완 |
| G10 | 중복/충돌 | GFX-001\~010 ↔ V1 HS/V4 THM/SYS/DUN | 기존 RuntimeAdapter/파일 편집은 기존 담당. GFX 실제 게임 표시 전용: 스케일/위치/카메라/UI 및 입력 정합, 논리 대형·스킬 범위·이동/출현·보급/인벤토리 용량·상태/난이도 등록 불변. 변신의 실제 상태 SYS, 표시만 GFX. GFX-003 몬스터 적용은 미확정. | 문서 보완 |
| G11 | 미결정/설정 | GFX-004\~010, CL-V5-03/06 | 전역/클래스/개체/스킨/장면·프리셋 규칙 간 우선순위와 합성/대체, 허용 범위, 피벗/좌표, 저장 위치·형식, 대상 유형, UI 진입점 미확정. 설정 충돌/불명은 검증된 기본값 또는 차단, 임의 승자/누적 금지. 기존 스킨 선택 우선순위 변경 금지. | Clarify 대기 |
| G12 | 누락/개정 추적 | THM R002 C01\~06/T01\~10; GFX TV-16; ENG-005 | 기존 V5-R002 반영 재사용. THM C01/02 기존 소유/MA 분류, C03/05 리소스·권리·두 로드 순서/환경, C04 증거 상태·분모, C06 DUN-004/TV-17 연구. 오디오 슬롯·독립 배포 미승인; 실제 필요성 전 새 ID 없음. | 문서 보완 |
| G13 | 신규 누락/범위 | CM R002 STY-002/005, CT01\~07; SYS/DUN/ENG/GFX | 기존 영상/회고록 구성은 V4. ENG-001/002 지원 분류, ENG-003 실제 발동/재생 관측, SYS-004/002·DUN-002 첫 재생/해금/재감상·재로드 연구 조건, GFX-008/TV-16 자막/폰트/UI·리소스 충돌 조건. 보스 처치≠퀘스트 완료, 강제 공개≠정상 해금. 신규 재생 규칙/등록 한계/코덱/슬롯 확장 독립 기능은 실제 엔진 의존 증거 및 CL-V5-04 범위 결정 전 별도 후보 보류. 35개 내 연구 분류만 보완, 구현 범위 자동 추가 금지. | 범위 결정 대기 |
| G14 | 기술 근거 부족 | ENG/GFX/DUN/CM 및 7 위험/RIGHTS | 사용자 보고 DLL 미확보, BM01\~11 대형 표본 및 BM12 Lore Video 원본 미확보/실게임 NOT\_RUN. BLOCKED\_INPUT 자료 상태와 TV NOT\_RUN 실행 상태 구분. A02\~A06 기존 작업 별도, 결과 자동 승계 금지. 새 API/ABI/저장/복구/성능·권리/호환성은 실증/승인 후 판단. | 기술 증거 대기 |
| G15 | 의존성/순환 | AI/SYS/ECO/DUN/GFX 및 TV 교차 연결 | 필수 논리 선행/조건부 선행/참고/회귀 구분. 소비·역참조·TV 공유를 필수 간선으로 승격하지 않음. 연구 자체는 실제 기술 지원 완료 전 가능; 실제 실행은 공통 승인/권리/환경/복구 및 필요한 실증을 선행. 아래 DAG 후보; H에서 개별 AC-TV 역할 확정. | 문서 보완 |
| G16 | 충돌/기존 보호 누락 | COM-002/003/004/005, ECO-003, GFX-010; V2/V3/V4 기준선 | 안전 초안/실제 적용/Export 구분; SAVE\_BLOCK과 EXPORT\_BLOCK 의미 유지, A16 검증→A13 커밋된 Registry 연결 유지, WorkspaceService 단일 변경, 명시 Export, 기존 소유/공용 Loot 보류, 원본 4종/실제 Save RO. 신규 런타임 패키지·저장·권한 ID·독립 배포·자동 적용 미승인. | 문서 보완 |

문서 보완 13개는 본 Audit를 통해 적용하는 후보 해석/검증 조건(기존 정의·AC를 삭제/대체하지 않는 추가 조건). G11은 설정 충돌의 안전 동작은 명확하나 정책 선택 미정. G13은 CM 누락을 연구/조건 참조로 보완했으나 독립 신규 엔진 기능 여부 미정. G14는 기술·권리 증거 부족으로 종료 처리 금지. Phase I 사용자 승인 및 기술 시험과 별개.

## 최신 R002 추가 대응 — CM (기존 THM 대응 유지)

기존 V5-R002-001은 작성 당시 THM 6개만 반영했다. 최신 V4 CM 2개 추가 개정으로 현행 총 8개. BM01\~11 대형 표본 + BM12 Lore Video 특수 표본(12개, 실파일 미확보); 11개 수치는 이전 이력. CM C01 STY-002는 기존 형식 장면 연계, C02 STY-005는 재생/회고록 상태 연구·지원 분류만. 아래는 기존 V5의 연구/조건 연결이지 신규 구현 범위 승인 아님.

| V4 CM 시나리오 | V5 연결 후보 | 조건/제한 |
| --- | --- | --- |
| CT01 정적 등록/형식/재생 | ENG-001/002, TV-04; GFX TV-16 조건 | 기존 등록/형식 우선, 실제 게임 재생과 도구 미리보기 독립. 신규 코덱/재생 엔진 미승인. |
| CT02 발동 계기/순서 | ENG-003, SYS-004, DUN-002; TV-05/10 조건 | 보스 처치와 퀘스트 완료 별도, 최초 재생과 해금 순서 미확정; 실패/철수/재도전 관측. |
| CT03 썸네일/자막/폰트/음원 | GFX-008, ENG-005, TV-14/16 조건 | 실제 UI/글리프/전역 폰트 및 재생·참조 회귀; 기존 Localization/리소스 소유 유지. 새 편집기 없음. |
| CT04 회고록 등록/해금/재감상 | ENG-001/002/003, SYS-004, DUN-002; TV-04/05/10 조건 | 기존 슬롯 교체 vs 신규 등록, 강제 공개 vs 정상 해금, 첫 재생/건너뛰기/재감상 독립. 신규 등록 엔진 필요성 미확인. |
| CT05 캠페인 지속 | SYS-002/004, DUN-002; TV-10 조건 | 신규/기존 격리 시험 Save, 정상 저장/재로드·복귀/실패; 도구 Save 쓰기 없음. |
| CT06 로드/전역 자원 | ENG-005, GFX TV-16; TV-06 조건 | 두 순서·실제 로드/정적 비교 및 기존 영상/회고록·폰트/UI 회귀. normal/lore/cheat 독립. 기존 MA/AMM 재사용. |
| CT07 권리/안전 출력 | COM-002/003/004/005; TV-02/03 조건 | 권리·등록/참조·승인·정상본 보호. 원본 fonts 교체 지침은 분석 근거만; 원본/Save 쓰기·새 패키지 승인 없음. |

기존 V4 THM T01\~10, CM CT01\~07, 9 THM E2E/6 CM E2E 유지, V5로 복제하거나 정식 신규 TV로 집계하지 않음. G13에 CM 엔진 차별 연구를 등록하고 실제 엔진 필요성 확인 후 CL-V5-04에서 독립 REQ/AC/TV 추가 여부 결정. 기존 35개 범위를 임의 확대하지 않는다. GFX 오디오/전역 슬롯 증설도 동일 보류 원칙.

## 논리 의존성 검수 (후보, 구현 순서 확정 아님)

방향: 선행 계약 → 소비 계약. 아래 37개는 명시적으로 선정한 최소 논리 선행 후보(실제 제품 구현 강제 선행 전체가 아님). 각 도메인 실제 게임 실행/변경은 COM-002/004/005와 ENG 접근·격리·환경/관측의 해당 조건을 먼저 충족해야 한다. 모든 연구 문서 작성을 실제 기술 PASS까지 기다리라는 의미는 아님. 교차 도메인 관측/참고/조건·회귀는 필수 간선으로 넣지 않는다.

| 선행 | 소비 |
| --- | --- |
| V5-COM-001 | V5-COM-003 |
| V5-COM-002 | V5-COM-004 |
| V5-COM-004 | V5-COM-005 |
| V5-COM-001 | V5-ENG-001 |
| V5-COM-003 | V5-ENG-002 |
| V5-ENG-001 | V5-ENG-002 |
| V5-COM-004 | V5-ENG-004 |
| V5-COM-005 | V5-ENG-004 |
| V5-ENG-001 | V5-ENG-003 |
| V5-ENG-002 | V5-ENG-004 |
| V5-ENG-004 | V5-ENG-005 |
| V5-ENG-003 | V5-SYS-001 |
| V5-SYS-001 | V5-SYS-002 |
| V5-SYS-001 | V5-SYS-003 |
| V5-SYS-001 | V5-SYS-004 |
| V5-COM-004 | V5-AI-004 |
| V5-AI-004 | V5-AI-002 |
| V5-AI-002 | V5-AI-003 |
| V5-AI-003 | V5-AI-001 |
| V5-ENG-003 | V5-AI-001 |
| V5-SYS-001 | V5-ECO-001 |
| V5-ECO-001 | V5-ECO-003 |
| V5-ECO-001 | V5-ECO-002 |
| V5-SYS-001 | V5-DUN-002 |
| V5-SYS-004 | V5-DUN-002 |
| V5-DUN-001 | V5-DUN-003 |
| V5-ENG-004 | V5-DUN-003 |
| V5-ENG-002 | V5-DUN-004 |
| V5-ENG-002 | V5-GFX-001 |
| V5-ENG-002 | V5-GFX-002 |
| V5-ENG-002 | V5-GFX-003 |
| V5-ENG-002 | V5-GFX-004 |
| V5-ENG-002 | V5-GFX-007 |
| V5-ENG-002 | V5-GFX-008 |
| V5-GFX-005 | V5-GFX-009 |
| V5-GFX-006 | V5-GFX-009 |
| V5-GFX-009 | V5-GFX-010 |

기계적 위상 검증: 35개 노드, 37개 고유 간선(끝점 모두 존재), 위상 정렬 35/35, 후보 필수 논리 간선 순환 0. 이는 이 제안 그래프만의 결과이며 실제 전체 시스템/런타임 동작의 순환 부재 증명 아님. 위상 예시: V5-COM-001 → V5-COM-002 → V5-DUN-001 → V5-GFX-005 → V5-GFX-006 → V5-COM-003 → V5-ENG-001 → V5-COM-004 → V5-GFX-009 → V5-ENG-002 → V5-ENG-003 → V5-COM-005 → V5-AI-004 → V5-GFX-010 → V5-DUN-004 → V5-GFX-001 → V5-GFX-002 → V5-GFX-003 → V5-GFX-004 → V5-GFX-007 → V5-GFX-008 → V5-SYS-001 → V5-ENG-004 → V5-AI-002 → V5-SYS-002 → V5-SYS-003 → V5-SYS-004 → V5-ECO-001 → V5-ENG-005 → V5-DUN-003 → V5-AI-003 → V5-DUN-002 → V5-ECO-003 → V5-ECO-002 → V5-AI-001.

조건부 교차 연결(필수 DAG와 분리): AI-002는 실제 개체/관계 사용 시 SYS-001; ECO-002는 실제 차감/지급 시 ECO-003 및 지속성 필요 시 SYS-002; ECO-003은 실제 상태/지속성 소비 시 SYS-001/002; DUN-002는 구조 변경 시 DUN-001/003, 난이도 사용 시 DUN-004, 지급 시 ECO-003; DUN-004는 지속성/표시 결합 시 SYS-002/GFX-008(역방향 필수 아님); GFX-005는 개체 식별 SYS-001 조건, GFX-009 실제 장면 관측 ENG-003 조건, GFX-010 실제 게임 상태 저장 필요 시 SYS-002 조건(도구 설정 저장과 분리). DUN-001은 DUN-003 결과의 관측 참조만; SYS-004는 DUN-002 결과의 관측 참조만. Phase H에서 정확한 AC-TV 역할 및 개별 근거 정합화.

## 검수 결과 및 인계

35/35 REQ·35/35 AC·17/17 고유 TV 상세 원문 존재, ID 중복 0(현행 섹션 기준), 16 이슈 추적, 13 문서 보완/3 미결정. P0 11/P1 24, CL 6 유지. 모든 실제 시험 NOT\_RUN; 7 위험 RISK-IDENTITY/LOC2/LOADORDER/RUNTIME/SAVE/WRITE/PACKAGE 및 RIGHTS OPEN. 기존 V1\~V4 기준선·Master Inventory·코드 불변. 이 Audit의 문서 보완은 V5 후보 계약이며 최종 기준선 또는 기술 지원 승인 아님. H: 35 AC 각각 직접 TV 및 조건/회귀 역할(ENG-004 TV-03, DUN-002 TV-10, GFX TV-16 공통 등), THM/CM 시나리오 참조 구분, 17 TV canonical, ID/참조/순환 재검사. I: 기존 CL-V5-01\~06에 G11/G13 및 보호 조건 명시; G14는 실제 기술 증거/Plan/Verify 이관, 사용자 승인으로 기술 PASS 처리 금지. J: 사용자 채택 후 최종 기준선/관리 동기화, 실제 Plan·구현·실행 별도.
