# V5 G14 — Engine DLL independent verification and static research v0.1

Notion research authority: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## V5 G14 — 엔진·DLL 독립 기술 검증 계획 및 초기 정적 조사 v0.1

2026-12-06 KST. 사용자 명시 지시: V1 개발과 독립 병행, G14-01\~09 계획·기준·자료·V5/V6 의존성 등록 및 정적 자료 조사 착수. 문서/정적 조사만 승인; 실제 DLL 다운로드 바이너리 실행·빌드/설치/게임 실행/메모리 변경/Save 쓰기/배포/외부 연결은 별도 승인. G14 전체 OPEN\_PLAN\_VERIFY, 연구 작업 ACTIVE\_STATIC\_RESEARCH, 모든 제품 TV NOT\_RUN. 새 작업 번호는 관리 번호이며 기존 REQ/AC/TV/CL/관계 변경 없음.

## 권위 기준 및 독립 작업 관리

- <mention url="https://app.notion.com/p/42ec68f5db4c810987cee2117dcdb27b">SDD-V5-BASELINE-001 — V5 최종 요구사항 기준선 — v1.0</mention> 35 REQ/35 AC/17 TV/6 승인 CL, 115 관계; [고정 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a7f92fff58cab4aa1d06dd2661123f4dc49c6f9b/docs/architecture/INV-V5-FINAL_Requirements_Baseline_v1.0.json). G11/G13 승인 정책/범위 유지, G14 OPEN.
- <mention url="https://app.notion.com/p/42ec68f5db4c818f8b91c0aefd37b154">SDD-V6-BASELINE-001 — V6 최종 요구사항 기준선 — v1.0</mention> 24 REQ/24 AC/14 TV/7 승인 CL, 133 관계; [고정 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8c9d96841c8d473ee3717d68a3e1c4d885fa2571/docs/architecture/INV-V6-FINAL_Requirements_Baseline_v1.0.json). D06/D18 OPEN, CL-V6-01 A: 기존 허가 API/모의 우선, 실제 DD1 관측/동작은 V5 ENG 근거 후 별도 선택. G14 결과는 조건부 증거이며 V6 시험 PASS 자동 승계 금지.
- <mention url="https://app.notion.com/p/42ec68f5db4c818c83e6ef20a859470a">SDD-V5-ENG-001 — DLL·엔진 확장 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c815e9a88e98964e15773">SDD-V5-CLARIFY-001 — 사용자 결정안 및 추천 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c">BM-V4-THM-001 — 오버홀 비교 표본 확보 및 분석 준비 — v0.1</mention> · <mention url="https://app.notion.com/p/42bc68f5db4c81fa949fc2e8a96e7897">SDD-ROADMAP — V1~V6 통합 로드맵 및 모딩 연구 — 초안</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c81b39cffe0071550cd8b">TASKS-001 — V1 구현 작업 분해 및 실행 인계 — v0.1</mention>.
- 분리 연구 브랜치 docs/v5-g14-engine-research-20261206, 분기 기준 commit 596bdc2c51ae23d6dd9caec01f4277eb3c6469aa(조회 시 docs/plan-01-traceability). 문서/증거만, main·제품 코드·Master Inventory·V1\~V6 기준선 불변, PR/병합 없음. V1 구현 및 A02\~A06 진행/자동화 독립. G14와 공유 근거가 있으면 동일 build/Source/revision/권리 조건을 확인해 참조만; 기존 위험 및 시험 상태 자동 변경 금지.

## G14-01\~09 작업 분해

상태는 작업 단위 문서/조사 상태이고 TV 실행 상태와 별개. STATIC\_PARTIAL은 실제 확인한 일부 정적 근거가 있다는 뜻; PLANNED는 미착수; 실제 실험 부분은 별도 승인 전 NOT\_RUN. TV 목록은 영향/참조이며 기존 Traceability 역할 변경 아님.

| 작업 | 범위 및 선행 | 필요 입력 | 결과/완료 기준 | V5 TV 참조 | 상태 |
| --- | --- | --- | --- | --- | --- |
| G14-01 | 사례·원문 수집, 독립 착수 | 공식 가이드/최신 릴리스, 공개 repo/고정 commit/tree/파일·license, 사용자 보고 확대 DLL, BM01\~12 | 표본별 출처·revision·권리·정적 주장/실제 증거·누락 기록, 미확보 표시 | 01/02/04/06 | STATIC\_PARTIAL |
| G14-02 | 로딩·ABI·런타임 구조, 01의 확보된 표본 | 소스·빌드/플랫폼/의존 라이브러리, 사용자 게임 PE 메타데이터(읽기 전용), 공식 지원 경로 | 데이터/공식 API/커뮤니티 확장 분리, 로더와 플러그인, 초기화·종료·ABI/빌드 판정·기본 활성화·충돌 목록, 실제 접근 경로 미확정 표시 | 04/06/02/03 | STATIC\_PARTIAL |
| G14-03 | 기존 모드와 확장 방식 비교, 01/02 | 공식 가이드 및 현행 빌드 변경점, V1\~V4 승인 계약, 대상 기능/파일 표본 | 기존 형식 확인/조합 검증/엔진 의존/외부 I/O/불명 5분류, 기능별 근거 및 V4 환원 여부, 실패만으로 엔진 필요 단정 금지 | 01/04 | STATIC\_PARTIAL |
| G14-04 | 런타임 읽기 관측, 02/03 | 공개 이벤트/상태 코드, 권리 확인된 격리 환경·기준 사건·승인 | 관측 대상/식별·스레드/순서/누락/중복/수명주기 표; 실제 승인 시험 시 기준 사건과 대조·원본 불변 | 05/04/02/06/09 | STATIC\_PARTIAL |
| G14-05 | GFX-001/002 우선, 02/03/04의 필요한 증거 | 정확한 확대 DLL 출처/파일·hash·build, GFX 원문, 정상 장면·FX/클릭 기준 | 상태창/던전 표시의 기존 형식 대비 필요성, 실제 렌더/입력/논리 상태 불변·복원 증거(승인 후); 003\~010 개별 지원 구분 | 14/15/16 | BLOCKED\_INPUT (정확한 DLL) |
| G14-06 | 상태·지속성 및 도메인 검증 준비, 04 | 개체·캠페인 식별/정상 상태/Save 관측, 별도 저장 후보·권리/승인 | 실제 상태/정의/임시·지속 구분, 저장/재로드·중복/실패·원본 불변. AI/경제/던전·난이도 개별 검증 명세와 차단 근거 | 07/08/09/10/11/12/13/17 | STATIC\_PARTIAL (상태/sidecar 코드만) |
| G14-07 | V6 Bridge 의존성 비교, 04/06 조건부 | V6 CL01/Bridge/Event/보호 계약, 허가 API 문서·모의 사건 | 읽기 관측과 게임 동작 분리, V6에 전달 가능한 최소 이벤트 후보·식별/권한/실패/중복 조건, 실제 외부 연결/전송 미승인; D06/D18 OPEN | 04/05/06/09/10 | PLANNED |
| G14-08 | 호환성·안전·복구, 02 및 각 도메인 필요 증거 | 대상 빌드/DLC/모드·해시·두 로드 순서, 권리/실행 승인, 격리·복구 계획 | 정상/실패/비활성화/복구 및 원본/Save 불변, 조합별 실제 관측/지원 분리. 강제 구성/자동 실행/쓰기 경로 위험 검토. 보안 설정 약화 금지 | 02/03/06/16 | PLANNED |
| G14-09 | 통합 결과·설계 영향, 01\~08 결과 | 17 TV별 증거·상태, V4 THM/CM 외부 참조, V5/V6 관계와 위험 | 각 TV/AC 조건별 증거·BLOCKED/NOT\_RUN/FAIL/PASS 구분, 미확인·권리·영향·CR/후속 시험 인계. 전체 G14 종료는 실제 필요 증거 및 별도 처분 승인 후 | 01\~17 | PLANNED |

선행 관계는 조사 후보의 논리 순서이지 모든 선행 실제 PASS 전 정적 조사를 금지하는 게 아님. G14-01/02/03/04의 정적 부분 병행 가능. G14-08 안전/권리 준비는 실제 시험 전 반드시 별도 완료/승인. G14-05/06/07 실제 시험은 필요한 공통 게이트 통과 후에만 착수. AI/경제/던전/난이도 기능은 G14-06/09 인계 포함, 각각 실제 TV의 승인/실증 별도. G14-05 우선순위는 사용자 직접 요청 GFX-001/002에 따른 연구 후보, P0/P1 변경 없음.

## 정적 조사 1차 증거 등록 (고정 외부 소스)

| 자료 ID | 소스/버전 | 확인 결과 | 근거 수준 및 한계 |
| --- | --- | --- | --- |
| G14-E01 | [공식 DD1 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757) | 상대 경로의 변경 데이터, 기존 게임 규칙 및 리소스 편집 기준. | 공식 문서; 오래된 작성 내용으로 현행 모든 한계 확정 금지. |
| G14-E02 | [DLL Mod Loader README](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/README.md), [LICENSE](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/LICENSE) | Windows x64 DLL proxy 계열, 자동 탐색/설정/로그, 일반 신규 DLL 기본 OFF와 기본 제공 DD Mod Lib 강제 활성화가 공존. MIT LICENSE 본문 확인. README 중국어/영어 설명은 포함 플러그인의 메모리 변경·코어 강제 활성화/상태 저장 범위를 동일하게 설명하지 않아 안전 판단의 단독 근거 불가. | 고정 commit b0e186403feb958312b5ba68ea70385a7afb4e3b, README blob 662045364eb5b86e58487b99f808bc59ebabaf02; tree 733 항목, truncated false. 문서 주장, 소스 일부 대조. 게임 PE/실행/배포물·의존 라이선스 미확인. |
| G14-E03 | [loader architecture](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/02-architecture.md), [boot ABI](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/common/boot_abi.h), [ABI 검사](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/logic/abi.h), [discovery](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/plugin/discovery.cpp) | 로더·DDCore·DDLua 및 SDK 분리; 초기화 단계, ABI 버전/플러그인 정보 검증, 강제 디렉터리 우선·동명 파일 제외 관련 정적 코드. Core/Lua의 기본 강제 활성화는 프로젝트 OFF/승인과 잠재 충돌. | 소스/설계 직접 확인. 공개 SDK/스크립트 채택·임의 실행 미승인. 내부 ABI와 플러그인 ABI 구분, 실제 호환성/서명/패키지/복구 미확인. |
| G14-E04 | [event coverage](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/07-event-coverage.md), [hub](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/events/hub.h), [phase tracker](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/game/phase_tracker.h), [persist](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/persist/persist.h) | 제작자 이벤트 표에 공격·전투 시작/종료·몬스터 사망·아이템 추가·탐험 단계 등 관측 사례와 미관측 항목, 스레드 차이 존재. hub는 구독/큐·읽기/쓰기 가능성 구분, phase tracker는 수명주기 판단, persist는 저장 관측 및 sidecar 일관성 후보. | 이벤트 표는 제3자 보고된 실험(원본 로그/환경 미확보); 코드는 정적. 현재 프로젝트의 실제 관측/쓰기/저장 안전 PASS 아님. 허용 범위는 읽기 연구만. |
| G14-E05 | [Blindest Dungeon README](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/README.md), [LICENSE](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/LICENSE) | 접근성/음성 안내/키보드 탐색, Windows와 게임 화면/상태·전투 이벤트 관련 제작자 기능 설명. MIT LICENSE 본문 확인. | 고정 commit 85ed4563a1c6bb47414db63125a9b4d28dcd3bd5, README blob 0b895a0977f61659cce1f4a134a802289d98830d; tree 148 항목, truncated false. 제작자 주장, 실제 현재 사용자 빌드 지원 미확인. |
| G14-E06 | [gamebuild](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/game/gamebuild.cpp), [gameread](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/core/gameread.cpp), [eventscroll](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/raid/eventscroll.cpp), [charsheet](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/sheet/charsheet.cpp) | 실행 파일 구분(PE timestamp/size 등), 게임 메모리 읽기와 쓰기 함수 모두 존재, 사건 UI·캐릭터 시트 모듈 확인. | 코드 정적 확인, 읽기 전용 안전 보장 없음. 대상 기능/호환성/저장 불변/실행 검증 필요. 그대로 통합/실행하지 않음. |
| G14-E07 | [Ode to Mods 28385 공식 공지](https://store.steampowered.com/news/app/262060/view/717920898634482364?l=english), [2026-12-01 Mod Manager 업데이트 기록](https://steamdb.info/patchnotes/27064903/) | 최근 모딩 기능 및 관리 방식 변경의 재조사 근거. | 검색 결과 수준; 공식 공지 전체 열람 실패. 실제 현재 사용자 빌드와 적용 범위·공식 신규 기능 세부 미확인. |
| G14-E08 | 사용자 보고 상태창/던전 스탠딩 확대 DLL | 정확한 모드명/URL/파일·hash·version 미확보. | BLOCKED\_INPUT. 위 저장소를 같은 기능/모드로 간주 금지. |
| G14-E09 | <mention url="https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c">BM-V4-THM-001 — 오버홀 비교 표본 확보 및 분석 준비 — v0.1</mention> | 기존 THM/CM 표본 명세만 참조, 실제 패키지 미확보 유지. | BLOCKED\_INPUT; 신규/독립 배포/슬롯/난이도/영상 엔진 확정 불가. |

외부 공개 코드 2개 repository의 README/LICENSE 및 위 선택된 소스/문서 12개(로더 8, Blindest 4) 조회; 전체 소스/의존성·빌드 산출물 보안 감사는 아님. 외부 원문/코드 자체 복제·빌드/설치/실행 없음, 근거 링크만 저장. MIT 표기와 실제 배포·의존 라이선스·게임 자산 권리는 별도. 실행 파일/서명/무결성·보안 도구 경고를 사전 확인하고 보안 설정 변경/예외 추가를 권하지 않음.

## 초기 기능 비교 및 V5/V6 의존성

| 대상 | 현재 지원 분류 | V5 참조 | V6 영향 |
| --- | --- | --- | --- |
| 기존 데이터 편집/리소스·규칙 | 기존 형식 문서 근거, 현행 빌드별 확인 필요 | COM-001/003, ENG-002; TV-01/04 | 기존 API/데이터를 우선 검토, 범용 I/O 별도 |
| DLL 로더/ABI/수명주기 | 커뮤니티 정적 구현 확인, 실제 허용 접근·호환성 UNKNOWN | ENG-001/002/004/005; TV-04/03/06 | CL-V6-01, D06 조건; 실행 승인 별도 |
| 읽기 관측/이벤트 | 정적 코드+제3자 보고, 직접 시험 NOT\_RUN | ENG-003, SYS-001; TV-05/09 | BRG/EVT(특히 V6-TV-05/06/07) 조건 증거, 송신·동작 아님 |
| 게임 상태/sidecar | 별도 저장 후보 정적 구현 존재, 정책 적합/식별·복원 UNKNOWN | SYS-002/004; TV-10, COM-002 | G2G/EVT 및 지속성 조건, 실제 Save 쓰기·외부 공유 미승인 |
| 실시간 AI | 이벤트/문맥 후보 참고만, AI 호출/비용·실제 대사 미검증 | AI-001\~004; TV-07/08 | V6 범용 I/O와 역할 분리 |
| 경제·던전·난이도 | 기능별 실제 지원 UNKNOWN | ECO-001\~003, DUN-001\~004; TV-11/12/13/17 및 10 | G2G는 확인된 내부 결과를 소비할 후보, 외부 거래/상태 변경 별도 |
| GFX | 실제 상태창/던전 렌더 스케일 DLL 미확보, UI 접근 코드가 렌더 제어 증거는 아님 | GFX-001\~010; TV-14/15/16 | 엔진 기반 UI 관측 후보만, V6 장치/오버레이 출력 별도 |
| THM/CM | 기존 표본·리소스·재생 조건 참조 | TV-06/10/14/16/17 및 기존 외부 시나리오 | 직접 의존으로 승격하지 않음 |

V6 D06/D18은 G14의 공통 엔진 증거를 조건에 맞게 참조할 수 있으나 독립 승인/실증·실제 전송/장치 출력/권리·상태 일관성 검증을 대체하지 않는다. V6의 133개 관계와 V5 115개 관계 유지.

## 공통 검증 기준 및 증거 기록

각 기록에 작업/증거 ID, 원문 URL/commit/blob 또는 package SHA-256, 원본 종류·권리/의존성, 대상 game build/platform/architecture/DLC/mod/version/hash/load order/실제 로드, 지원 범위·기대/실제/실패·복구·원본/Save 불변, 시험 승인·조건·증거 수준·stale 기록. 정적 소스 확인 / 제작자 주장 / 제3자 실험 보고 / 자체 합성 fixture / 자체 실제 게임 실증 구분. 지원 분류 5종과 작업 상태·시험 실행 상태 독립. 자료 미확보 BLOCKED\_INPUT, 권한/환경 부족 BLOCKED, 실제 시험 NOT\_RUN, 실제 실패 FAIL, 해당 승인 환경 및 조건 충족 때만 PASS. 실제 시험 승인 없는 상태에서 기술 완료 금지. 테스트별 필수 보호: 원본 4종/실제 Save RO, WorkspaceService 및 명시 Export, A0\~A5 독립, MCP OFF, A16→A13 registry, SAVE\_BLOCK/EXPORT\_BLOCK, 보상 소유 제한, 권리/환경/복구·실행·배포 독립 승인. 7 위험 및 RIGHTS OPEN, BL-R04/05 및 82/16 보존.

## 다음 단계 / 필요한 자료

우선 G14-01\~04 정적 자료 심화: 현행 공식 modding 업데이트 전체 원문 및 build별 차이, 공개 로더의 의존성·라이선스 및 기본 활성화/실패·복구 경계, 읽기 사건의 수명/스레드·식별 근거, 기존 데이터 가능성 5분류. 사용자에게 필요한 최소 자료는 정확한 스탠딩 DLL의 원본 링크 또는 적법하게 확보한 압축본, 실제 게임 버전/플랫폼 및 읽기 전용 실행파일 메타데이터(가능하면 SHA-256), 관련 모드 이름/version/DLC 및 로드 순서(개인 Save/계정/비밀 제외). BM01\~12 실파일은 기존 비교 작업에서 권리 확인 후 별도 수집. 실제 바이너리·설치·실행/패치/쓰기/전송/비용/배포는 이번 승인에 포함되지 않음. 다음 작업에서 G14-01 출처 정리와 G14-02\~04 정적 대조를 진행하며, 미확보 정확한 GFX DLL을 차단으로 유지한다. G14 전체 OPEN\_PLAN\_VERIFY, 실제 TV NOT\_RUN.
