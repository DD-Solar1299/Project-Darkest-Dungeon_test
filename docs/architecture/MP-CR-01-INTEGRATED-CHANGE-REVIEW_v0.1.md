# MP-CR-01 — 현행 변경분 통합 Master Plan 보완 설계 v0.1
2026-12-07 KST | SCOPED_LOGICAL_CHANGE_REVIEW_COMPLETE / DETAIL_TRACE_AND_VERIFY_OPEN.
기존 MP01~06 작성 완료 상태 유지, 아래 승인된 변경분에 한하여 현행 설계 해석 우선. 원문/기존 고정 산출물 및 요구사항 ID 보존. 신규 정식 요구사항·물리 서비스·호출·실제 제품 승인 아님.

## 1. 근거 및 우선순위
[Master Plan](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709), [자원 변경](https://app.notion.com/p/42ec68f5db4c81fd8f4ad90fe4165673), [V3 NAV 변경](https://app.notion.com/p/42ec68f5db4c815ba4dbcaf59e2db9a7), [배포 결정](https://app.notion.com/p/42ec68f5db4c81e5be4dfdae46b8289f), [고정 통합 매핑 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/5cc1f4ab30862957136b149156d32ce6f38fca2a/docs/architecture/MP-CR-01-INTEGRATED-CHANGE-OVERLAY_v0.1.json) — blob 53f509df2b44c591e96d5baa6755e79cc75eaa4a.
| 고정 입력 | commit | blob |
| --- | --- | --- |
| oldUI | [219366f3](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/219366f354bfa6d20c5d85db70c099f13b30a1cb/docs/architecture/MP-06-UI-CONTRACT-MAP_v0.1.json) | 7d720eb75ad7b2a45903fd4a915f6648ad01e18d |
| oldSvc | [eb78b92d](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eb78b92d491a95f6dfc147995c6a4b8412172e2c/docs/architecture/MP-05-SERVICE-CONTRACT-MAP_v0.1.json) | daad63c3a2dc3d2ee9df60e2911cd2ed49d3c915 |
| oldAudit | [e71adee8](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e71adee8b129cda915f9f83db652f01e46c7bf5b/docs/architecture/MP-01-V2-TRACE-AUDIT_2026-12-06.json) | 407e649a8e3a11fe9078ad5ec5f68eb39b2d3eb6 |
| r2 | [12d3df93](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/12d3df93512b6fe160d5ae82ba517cd3bb72aa56/docs/architecture/INV-V2-CR-RES-001_R002_Change_Set.json) | 0e827c26264dbf145713d69adf0ef18ecb089024 |
| r3 | [f9c6e08a](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f9c6e08a1dda78ba3da486b8f72fa2cf5c629bc1/docs/architecture/INV-V2-CR-RES-001_R003_Change_Set.json) | c0730d3b7fdbf30542a4838de2c9497eb21e49d1 |
| r4 | [583110d1](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/583110d195a8d7392ac39fac1fe0cd6093a13b7c/docs/architecture/INV-V2-CR-RES-001_R004_Change_Set.json) | f5e7fb07b1a35089644570be642d340fa43058cf |
| r5 | [898059f0](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/898059f0e1c1796b676f249f4db68ff648b39e23/docs/architecture/INV-V2-CR-RES-001_R005_Change_Set.json) | b91033d9dfcde024bc7250826ab5e12c85112b74 |
| nav | [f3d3b142](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f3d3b1420f40ac32bf49cecd9c3b41463d41b173/docs/architecture/INV-V3-CR-NAV-001_R001_Change_Set.json) | 003ba7ecac108e87bebb8f8ced6839ade87d9358 |
| v3 | [878498e6](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/878498e61c8598ddeaf5533e02a68b434d3272f9/docs/architecture/INV-FIX-30_V3_Final_Requirements_Baseline_v1.0.json) | 535fcba5b3465257e40e6d1f83ebd8531e075d26 |
| ma | [1f0268e4](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_MA_DRE_Review_Revision.json) | e6a00a6ceaa8c6e880fc4406b8e261cc09ac305f |
| dist | [241223c9](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/241223c9593b8a94b6a3382ab3960b783d3db88e/docs/architecture/DEC-DIST-001_Distribution_Licensing_Policy.md) | 8c578f319dadc6d3e931e908b7776048f67cd904 |
| plan | [cee946d1](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/cee946d16e56e29dff9a75a4eaa6000bde602dc7/docs/architecture/PLAN-RES-001_Reuse_Complexity_and_Requirements_Handoff.md) | b7deb1c1877effb40f651ced348fcca2c6cc3604 |
R002 S01~06 모드 적용 우선, R003 N01~04가 번역 독립 메뉴/Scene/통합 편집 소유권의 상충 문구 대체, R004 보조 편집 및 전문 제작 경계, R005 G01~04 가이드 확정. V3 NAV R001 C01~06은 V3 이후만 R005 MTL 위치와 메뉴 수를 변경. PLAN-RES 난이도 최신 값은 계획 입력, 기능 추가 아님. DEC-DIST-001 독립 배포 정책. 기존 MP05의 R001 resource overlay와 MP06 9/50,10/58 및 800 셀은 이력. 기존 V2 93 등록+그룹, V3 259/359/136, V4~6 등록 및 승인 ID/우선순위 불변. V1 9/51 및 구현 순서 불변. 최신 Master Inventory readback blob 16d848967d5212de8454ec72e7f6cd4ceac77bf4의 마지막 CR와 Notion 현행 일치 확인; 기존 인벤토리 원문에 재기록할 필요 없음.

## 2. 현행 메뉴 및 책임
### V1 — 9/51
| 대분류 | 소분류 순서 |
| --- | --- |
| 데이터 파일 | 기본 게임 · 로컬 모드 · Steam Workshop Mods · 사용자 커스텀 모드 · Workspace Copy · 모드 내보내기 |
| 즐겨찾기 | 독립 화면 |
| 영웅 | 영웅 목록 · 영웅 뷰어 · 영웅 구성 · 영웅 도감 · 영웅 스킨 · 영웅 설정 |
| 몬스터 | 몬스터 목록 · 몬스터 뷰어 · 몬스터 구성 · 몬스터 도감 · 몬스터 스킨 · 몬스터 설정 |
| 골동품 | 골동품 목록 · 골동품 뷰어 · 골동품 도감 · 골동품 스킨 · 골동품 설정 |
| 던전 | 던전 목록 · 던전 뷰어 · 던전 구성 · 던전 도감 · 던전 스킨 · 던전 설정 |
| 마을 | 마을 모습 · 마을 뷰어 · 마을 구성 · 마을 도감 · 마을 스킨 · 마을 설정 |
| 도감 | 기벽 · 질병 · 장신구 · 스킬 · 버프 / 디버프 · 효과 · 영웅의 기상 / 절망 · 아이템 · 나레이션 · 일지 · 사운드 / 영상 · 설정 |
| 도구 | 번역 도구 · 모드 관리 · 모드 생성 · 내보내기 |

### V2 — 9/49
| 대분류 | 소분류 순서 |
| --- | --- |
| 데이터 파일 | 기본 게임 · 로컬 모드 · Steam Workshop Mods · 사용자 커스텀 모드 · Workspace Copy · 모드 내보내기 |
| 즐겨찾기 | 독립 화면 |
| 영웅 | 영웅 목록 · 영웅 뷰어 · 영웅 구성 · 영웅 도감 · 영웅 스킨 · 영웅 설정 |
| 몬스터 | 몬스터 목록 · 몬스터 뷰어 · 몬스터 구성 · 몬스터 도감 · 몬스터 스킨 · 몬스터 설정 |
| 골동품 | 골동품 목록 · 골동품 뷰어 · 골동품 도감 · 골동품 스킨 · 골동품 설정 |
| 던전 | 던전 목록 · 던전 뷰어 · 던전 구성 · 던전 도감 · 던전 스킨 · 던전 설정 |
| 마을 | 마을 모습 · 마을 뷰어 · 마을 구성 · 마을 도감 · 마을 스킨 · 마을 설정 |
| 도감 | 기벽 / 질병 · 버프 / 디버프 · 장신구 · 아이템 / 자원 · 효과 / 효과검색기 · 영웅의 기상 / 절망 · 일지 · 원본 데이터 조회 · 설정 |
| 도구 | 모드 관리 · 모드 생성 · 내보내기 · 리포트 · 자원 관리자 |

### V3 — 10/55
| 대분류 | 소분류 순서 |
| --- | --- |
| 데이터 파일 | 기본 게임 · 로컬 모드 · Steam Workshop Mods · 사용자 커스텀 모드 · Workspace Copy · 모드 내보내기 |
| 즐겨찾기 | 독립 화면 |
| 영웅 | 영웅 목록 · 영웅 뷰어 · 영웅 구성 · 영웅 도감 · 영웅 스킨 · 영웅 설정 |
| 몬스터 | 몬스터 목록 · 몬스터 뷰어 · 몬스터 구성 · 몬스터 도감 · 몬스터 스킨 · 몬스터 설정 |
| 골동품 | 골동품 목록 · 골동품 뷰어 · 골동품 도감 · 골동품 스킨 · 골동품 설정 |
| 던전 | 던전 목록 · 던전 뷰어 · 던전 구성 · 던전 도감 · 던전 스킨 · 던전 설정 |
| 마을 | 마을 모습 · 마을 뷰어 · 마을 구성 · 마을 도감 · 마을 스킨 · 마을 설정 |
| 도감 | 기벽 / 질병 · 버프 / 디버프 · 장신구 · 아이템 / 자원 · 효과 / 효과검색기 · 영웅의 기상 / 절망 · 일지 · 원본 데이터 조회 · 설정 |
| 분석 및 연구 | 데이터 관계 탐색기 · 게임 시스템 탐색기 · 전투 시뮬레이션 · 밸런스 분석 · 성능 분석 및 최적화 · 리포트 |
| 도구 | 모드 관리 · 모드 생성 · 일괄 조정 및 자동화 · 내보내기 · 자원 관리자 |
V1~V3 menu occurrences 155, 고유 화면 수 아님. V4~6는 V3 현행 구조의 계승 방향만 정합화, 구체 총수·Route·신규 배치는 미승인.
### 자원 관리자 / 모드 생성 / 출력
- V2 이후 자원 관리자(Resource Manager) 내부 6개 그룹 방향: 자원 탐색 및 관리 / 이미지 및 스킨 / 애니메이션 및 시각 효과 / 미디어 (Audio & Video) / 번역 및 폰트 (Localization & Font) / 게임 UI 구성 (UI Composer). 정확 탭/필드/조작은 Plan. 기존 번역 전체 기능·자료·보호 토큰·ID/Hash·승인 번역 유지, V3 AL 포함. 전문 편집·공용 정의·보상 예외 기존 소유권 유지. 공통 탐색/Import/참조/미리보기/비교/보조 편집 재사용. MEDIA R002 제외 유지(실제 waveform 편집/믹싱/인코딩/영상 제작/Bank 빌드/폰트 제작 금지 범위). 지원 게임 설정 조정과 파일 전문 제작 분리.
- 모드 생성: 같은 WorkspaceRef 및 committed revision 기준 종합 구성·편집 진입·검증, Scene Composer(V2 정적 및 검증된 기존 조합, V4 창작 확장, V5 엔진 연구), 제작자 가이드 대표 진입점. V3 MTL 내부 대표 진입점; 기법 ID/근거/연구·검증/권리·이력은 Guide와 독립. Guide는 V2부터 단독 사용 가능, MTL을 V2 선행조건으로 만들지 않음. Guide 문맥 링크 자원 관리자/모드 내보내기, 동일 원문·복귀 context.
- 데이터 파일 > 모드 내보내기 A17 명시 패키징 및 A14 최종 필수 검사/승인, 기존 직접 Export 유지. 도구 > 내보내기 A18 문서 출력 불변. 실제 설치/활성/게임 인식 독립.
### V3 분석 / 전투
- MA 13개 기능 보존: 구성/변경/의존/충돌/호환/순서는 모드 관리, 구현 방식/특수 기능/기법/미인식/유사·자동 탐색/연구는 모드 생성. MA-003 GSE 연결 및 MA-011 요약 양측/Report 공유의 구체 배치는 설계 후보. MA-002 분류/근거, MA-012 기존 단계별 우선순위 유지.
- MTL16개 모드 생성 내부, Report 및 PH26개 분석 및 연구로 이동, V2 Report 위치 유지. PERF24개 중 015~018 모드 관련 진입 모드 관리, 프로그램 측정 분석 및 연구, 제안/벤치마크/이력/Report 공유. PERF-018 P2/기술·권한 보존. AMM load order와 실제 official manager 확인 분리.
- CS22개 V3 전투 전담: 사용·대상 범위/유효 판정/피해·회복/잔여 HP/배치 및 이름/가상 실행. V1/V2 Hero Viewer 기존 범위 보존, V3 독립 전투 확장 화면 이동. Hero Viewer 정보·애니메이션/관련 데이터, Hero Build 가상 설정/능력치 계산, Monster Composition 출현 및 던전 편집 책임 유지.
- 입력 계약 후보: exact selected hero/monster config ref, source/record/instance/revision, immutable stats/skills/state/occupancy, snapshot and rules. 양측 1~4열 및 점유 검사, 같은 클래스와 실제 개체 식별 구분. 기본 synthetic dummy PROT 0%만 승인, HP/저항/DODGE/행동/점유/초기화 및 스켈레톤 프리셋 미확정. 가상 상태는 독립, 입력/Save/원본/Workspace 자동 역전파 금지. 피해/회복 독립 검증, CS-017 단계 지원 유지. 기존 BuildSnapshot handoff와 actual runtime/CS input DTO 동일하다고 단정하지 않음.

## 3. MP01~12 영향
| 단계 | 현행 반영/후속 |
| --- | --- |
| MP-01 | CR-local S/N/G/C conditions and release policy tracked without formal IDs; G13/14/15 and full trace remain open |
| MP-02 | no new authority/engine/DB/service, reassign logical entry point not physical ownership; release dependency rights gate |
| MP-03 | Resource/LOC same identity+revision, Scene/Guide/MTL references distinct; CS virtual input and instance data separate; PROT 0 synthetic only |
| MP-04 | MA/DRE/MTL/GSE/Report shared evidence and relationships; guide link distinct from evidence authority; CS ranges not execution proof |
| MP-05 | six binding groups checked against P02 allowlist; Report/Save/CS/MTL/MA physical contracts open |
| MP-06 | current menu trees, semantic migration, G13 replacement row, Guide/MTL/Scene internal entry; component/route final open |
| MP-07 | same workspace expected revision, draft excluded, A16→A13 committed registry, preview/validation/explicit A17; CS input immutable |
| MP-08 | route/favorite/pin and stored localization migration backup/validate; V4~V6 inheritance, no exact future counts |
| MP-09 | CR-local test scenarios + existing AC/TV, technical/rights PoCs and release tests |
| MP-10 | V1 first; PLAN-RES latest relative complexity and code reuse gates; no effort estimate |
| MP-11 | licensed adapters and shared components, no new unsupported editor; release dependency policy |
| MP-12 | SBOM/notices/corresponding source/free-paid separation; full trace and technical gates retained |
기존 MP01~06 보완 논리 계약, MP07~12 후속 필수 입력. MP07 이후 작업을 이번에 완료 처리하지 않음. 40모듈/97간선/20서비스 그대로, 22 데이터계열/10 그래프 분류 유지, 새 DB/엔진/서버/SDK/실제 실행 없음.

## 4. 서비스·DTO 및 UI
| 논리 진입 | caller | 기존 서비스 참조 후보 | 경계 |
| --- | --- | --- | --- |
| RESOURCE_LOCALIZATION | P02 | A06, A07, A08, A09, A11, A12, A13, A14, A17, P03 | V2+ six internal areas; all LOC including advanced AL retained; independent A11 and A07; P03 playback; no new service |
| MOD_CREATION_SCENE_GUIDE_MTL | P02 | A06, A07, A08, A09, A12, A13, A14, A16, A17, P03 | same committed Workspace, Scene Composer and Guide; MTL V3+, distinct research authority; physical research service open |
| MOD_MANAGER_ANALYSIS | P02 | A06, A08, A09, A11, A12, A15, A18 | MA/AMM/PERF entry; trusted non-A06 report projection open; no A15→A16 |
| ANALYSIS_REPORT_COMBAT | P02 | A05, A06, A08, A09, A11, A12, A18, P03 | V3 CS owns combat, virtual selected BuildSnapshot and Monster input; Report/Save/analysis physical placement open; no write |
| MOD_EXPORT_GUIDE | P02 | A09, A13, A14, A17 | validation and explicit export; contextual guide, no install |
| DOCUMENT_EXPORT | P02 | A06, A09, A18 | unchanged output responsibility; report trust contract open |
6개 후보 그룹의 P02 기존 허용표 membership 검사, actual DI/dispatch/AST 및 물리 책임 승인 아님. A07/A11 독립 호출, A16→A13 committed registry, A17→A14/I08/I09, A18→A06/I10 유지. A15/A16 상호 직접 호출 및 새로운 hidden dependency 금지, shared analysis/MTL/CS/Report/Save 물리 배치 및 trusted non-A06 projection unresolved. Scene/Guide/MTL 및 자원 관리자는 기존 UI/데이터 계약을 소비, 별도 권위 DB/서비스 승인 아님.
| 버전 | 이전 의미 경로 | 새 의미 경로 후보 |
| --- | --- | --- |
| V2+ | 도구 > 번역 도구 | 도구 > 자원 관리자 > 번역 및 폰트 |
| V2+ | 리소스 관리자 | 자원 관리자 |
| V3+ | 분석 및 연구 > 모드 분석기 | 모드 관리 or 모드 생성; use exact historical intent, unresolved prompt if ambiguous |
| V3+ | 분석 및 연구 > 모딩 기법 도감 | 도구 > 모드 생성 > 모딩 기법 도감 |
| V3+ | 도구 > 리포트 | 분석 및 연구 > 리포트 |
| V3+ | 영웅 뷰어 > 전투 확장 | 분석 및 연구 > 전투 시뮬레이션; retain input context |
| V3+ | 성능 분석 및 최적화 / mod metrics | 모드 관리; program metrics stay analysis |
실제 저장 RouteID 미조회. legacy favorite/pin/history/context, localization 자료/승인·Workspace draft 보존, CL06 backup→copy→validate→activate; 다의적 MA 이전은 의도 확인, 임의 대상 치환 금지. 기존 60 컴포넌트 후보 및 19 UI family 보존, 확장/신규 컴포넌트의 실제 설계 후속. 현재 G13 49×16=784 후보 셀, 기존 translation row를 자원 관리자 행으로 대체하되 이전 row 내부 상속 근거로 보존. 원본 49×16 이력과 MP06 50×16 이력 유지. 필수/선택/NA 판정 미승인, G13 OPEN.

## 5. 추적 및 검증 인계
8개 영향 도메인 167개 정확 등록 ID/AC·TV 원래 참조/원문 포인터 연결: MA13, MTL16, PERF24, CS22, AMM24, AL26, PH26, NAV16. 이는 진입점/책임 후보 crosswalk이고 모든 개별 의미·필드/AC/TV 실행 관계 감사 아님. R002 S01~06/R003 N01~04/R005 G01~04/NAV C01~06 등 CR 내부 조건을 새 정식 ID로 등록하지 않음.
검증 인계 후보:
- 기존 번역 전 기능 및 고급 AL 접근성/ID/자료·문맥 보존, 기존 route migration, 메뉴 수/지원 표시.
- 동일 Workspace revision, Scene/자원/모드 생성 변화 stale/revalidation, draft 미등록, 지원되지 않는 전문 편집 및 권리 제한, 안내/복귀. 실제 안전 쓰기 및 게임 패키지 시험 별도.
- MA13/MTL16/PERF24/PH26/CS22 기능 유실 및 중복 구현 금지, MA·MTL 이전/리포트/전투 context·권한·검증 상태 보존.
- CS 구성 input identity, occupancy, PROT0 synthetic fixture, 피해/회복 독립/지원·stale/역전파 금지. 실제 계산 공식·엔진 지원 별도 시험.
- MP09 NAV/CS 기존 AC/TV 및 HV-RANGE/RESULT/PARTY, G13~15 개별 매핑, guide coverage/권리·PoC. V4~6 상속 감사, PH-TV15, V5 G14/V6 D06/D18 및 BL-R04/05, IA-15 유지.

## 6. 개발 및 배포 정책
PLAN-RES 최신 상대 난이도(5단계): 탐색2, 이미지2, 스킨3, 애니메이션FX4, 일반 미디어2(게임/Bank3~4), 전체 번역4, 폰트2(게임3~4), UI3, Scene 정적3(Spine4 조건), 공통 편집3, Guide UI2(작성3·검증4). 실제 공수/일정·라이브러리 선정 아님. 기존 구현 기반 조사 기록 재사용, 이번에 main 코드/CI 재실행 안 함. DDTools/SkinPacker 참고만 직접 복사 금지, DD1 Mod Manager EXE 미분석. 공개 소스·공통 컴포넌트 및 권리·호환성 확인 우선. 기존 MEDIA/Spine/FMOD 독자 권리 및 legacy 호환 gates.
DEC-DIST-001 모든 기능/소스 무료 공개, 필수 대응 소스/빌드·설치 자료·고지 무료, 독립 교육/개발 ZIP 유료 및 자발적 외부 후원. 모드 판매·수수료·소유권 주장·추적·DRM·프로그램 내 결제/계정 서버 제외. MIT/BSD/Apache/MPL/LGPL/GPL/AGPL 정확 버전/결합/전이 의존성·의무 검토 후 후보, 최종 프로젝트 라이선스 미정. MP12 출시 전 SBOM, 고지, 대응 소스·빌드 검증, 무료/유료 자료 분리, 무단 게임/타 모드/개인정보/비밀 배제, Red Hook 권리 확인. 실제 LICENSE/저장소 공개/판매/코드 변경 없음.

## 7. 판정
메뉴 9/51·9/49·10/55 재계산, 155 occurrences, G13 784 후보, 167 고유 영향 ID 참조, 6개 후보 binding 그룹 미등록0, 신규 정식 REQ/AC/TV 및 승인 직접 간선 0. 요구사항 변경의 논리 통합 보완 완료; 상세 추적/Route/DTO/서비스 배치/지원표/권리/실제 제품 검증 OPEN. 기존 Master Plan 6/12 논리 작업 상태 유지. 다음 MP07 Workspace 통합 설계에 현행 변경분 우선 적용. 7 기술 위험/RIGHTS OPEN, 제품 NOT_RUN; 기존 V1 진행 기록은 별개, 제품 코드와 main 불변.
