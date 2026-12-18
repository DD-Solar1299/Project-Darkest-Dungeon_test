# V5 G14-01~04 — Static Analysis v0.2

Notion research authority: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-01\~04 — 정적 기술 분석 심화 v0.2 (2026-12-06 KST)

ACTIVE\_STATIC\_RESEARCH / G14 OPEN\_PLAN\_VERIFY. 사용자 요청에 따라 동일 고정 커밋의 DLL Mod Loader 및 Blindest Dungeon을 재조회하고 구조·ABI·이벤트·상태·의존성 및 파일 기반 기능 경계를 대조. 이번 정적 분석 범위 완료와 G14 작업 전체 종료는 별개. V1\~V6 기준선, V5 35/35/17/6 및 115 관계, V6 24/24/14/7 및 133 관계 불변. V1/A02\~A06 독립. 실제 게임/DLL 빌드·설치·실행·패치·Save 쓰기·외부 전송·배포 없음. 소스/문서 조회만 수행했으며 바이너리/패키지 검증 및 전체 보안/라이선스 감사 아님. 모든 실제 TV NOT\_RUN.

### G14-01 — 출처·버전·자료 상태 재확인

| 자료 ID | 근거 | 결과 및 제한 |
| --- | --- | --- |
| G14-E10 | [README.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/README.md) · [LICENSE](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/LICENSE) · [docs/02-architecture.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/02-architecture.md) · [docs/adr/0018-no-version-compat-until-p7.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0018-no-version-compat-until-p7.md) | 고정 L commit b0e186403feb958312b5ba68ea70385a7afb4e3b, tree 733항목(비절단), MIT 원문. ADR 0018 개발 단계 P7 이전 버전 호환 미보장. 현재 ABI 숫자가 안정 API 보장 아님. |
| G14-E11 | [sdk/include/dd/dd\_api.h](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/sdk/include/dd/dd_api.h) · [core/src/logic/abi.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/logic/abi.cpp) · [core/src/logic/deps.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/logic/deps.cpp) | ABI 1.0 및 메이저/마이너 검사·의존성 거부 코드 확인. SDK 계약의 존재만 확인, 게임 ABI/실행 호환성 미검증. |
| G14-E12 | [xmake/native.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/xmake/native.lua) · [xmake/lua.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/xmake/lua.lua) · [core/xmake.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/xmake.lua) · [lua/xmake.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/lua/xmake.lua) · [loader/xmake.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/loader/xmake.lua) · [xmake.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/xmake.lua) | 빌드 선언 및 라이브러리 후보 확인. Lua 5.4.9 패치 포함, 전체 종속 버전/라이선스/바이너리 확인 미완료. 빌드 스크립트 실행 없음. |
| G14-E13 | [docs/07-event-coverage.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/07-event-coverage.md) · [core/src/events/hub.h](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/events/hub.h) · [core/src/events/hub.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/events/hub.cpp) · [docs/adr/0009-off-thread-events-deferred.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0009-off-thread-events-deferred.md) · [docs/adr/0011-pvp-no-mutating-dispatch.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0011-pvp-no-mutating-dispatch.md) | 156행 기계 집계, 이벤트 역할·스레드·지연·권한 코드/설계 확인. 제작자 보고 관측 67, 미관측 79, 후속 미구현 10. 원본 실행 로그/환경 미확보. |
| G14-E14 | [docs/03-lua-system.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/03-lua-system.md) · [docs/adr/0014-sandbox-no-raw-memory.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0014-sandbox-no-raw-memory.md) · [core/src/persist/store.h](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/persist/store.h) · [docs/adr/0031-persist-sidecar-content-hash.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0031-persist-sidecar-content-hash.md) · [docs/adr/0032-fs-write-data-dir.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0032-fs-write-data-dir.md) | 상태/핸들, 스크립트 제한·예산, sidecar 내용 비교와 저장 후보. 별도 파일 쓰기/정상 게임 Save 이벤트 연계 존재. 실제 쓰기 및 복구 실증 없음. |
| G14-E15 | [tools/baseline/steam.json](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/tools/baseline/steam.json) · [tools/baseline/nosteam.json](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/tools/baseline/nosteam.json) | 두 환경 기준 파일 format 2 존재. 사용자 실제 실행파일/빌드와 일치 여부 미확인; 기준 파일 존재만으로 지원 인정 금지. |
| G14-E16 | [README.md](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/README.md) · [LICENSE](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/LICENSE) · [Source/Mod/build.ps1](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/build.ps1) · [Source/Mod/src/game/gamebuild.cpp](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/game/gamebuild.cpp) | 고정 B commit 85ed4563a1c6bb47414db63125a9b4d28dcd3bd5, tree 148항목(비절단), MIT 원문. Windows x64 C++17 빌드 및 Steam/DRM-free 구분 코드. 현재 사용자 build 일치 미확인. |
| G14-E17 | [Source/Mod/src/core/gameread.cpp](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/core/gameread.cpp) · [Source/Mod/src/dllmain.cpp](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/dllmain.cpp) · [Source/Mod/src/core/speech.cpp](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/core/speech.cpp) · [Source/Mod/src/core/updatecheck.cpp](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/core/updatecheck.cpp) | 읽기/쓰기 함수, 메인 스레드 UI 관측, 음성 처리 스레드 및 GitHub HTTPS 업데이트 확인 코드. 실제 호출/전송 조건·배포물 전체 안전성은 별도 검증. |
| G14-E18 | [Source/Mod/lib/prism/LICENSES/prism/mpl-2.0.txt](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/lib/prism/LICENSES/prism/mpl-2.0.txt) · [Source/Mod/lib/prism/LICENSES/nvdaController/lgpl-2.1.txt](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/lib/prism/LICENSES/nvdaController/lgpl-2.1.txt) · [Source/Mod/lib/prism/LICENSES/simdutf/apache-2.0.txt](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/lib/prism/LICENSES/simdutf/apache-2.0.txt) | 저장소의 Prism 계열 MPL-2.0/NVDA Controller LGPL-2.1/simdutf Apache-2.0 라이선스 본문 조회. 바이너리 실제 구성/재배포 의무 및 전이 의존성 미감사. |
| G14-E19 | [Red Hook 공식 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757) (2016-12-21 작성, 2017-07-10 갱신) · [2026-11-04 Ode to Mods](https://www.darkestdungeon.com/news/darkest-dungeon-ode-to-mods-update/) · [공식 공지 연결 변경 명세](https://docs.google.com/document/d/1zkAFFAiRS-q11wW06DiSHo5QSGyzACnXgr8CAxW1dfY/edit?tab=t.x0y9ern28ubv) · [2026-12-01 Mod Manager 소식](https://steamdb.info/patchnotes/27064903/) | 기존 공식 가이드 본문 열람, 2026-11-04 신규 PC 모딩 개선 공지 검색 결과 본문 확인, 12-01 Steam retail 관리 도구 릴리스 검색 결과 확인. 최신 변경 명세 Google Doc 및 개별 공지 직접 열기 실패. 게임 번호 28385와 Steam Build ID 26437048/27064903 구분, 사용자 실제 build는 미확인. 구 가이드의 한계를 현행 한계로 확정하지 않음. |

기존 E01\~09는 이력 보존. E08 정확한 스탠딩 확대 DLL과 E09 BM01\~12 원본 여전히 BLOCKED\_INPUT. 이번에 새 증거 ID 10개(E10\~19)는 관리 기록, REQ/AC/TV 추가 아님. 공개 두 repo의 tree 및 선택 파일/문서만 조사; 외부 원문 자체 복제·재배포 없음.

### G14-02 — 엔진 구조 및 ABI 비교

| 계층/책임 | DLL Mod Loader (L) | Blindest Dungeon (B) | V5/V6 적용 판단 |
| --- | --- | --- | --- |
| 진입 및 분리 | 커뮤니티 로더 → DDCore → native SDK → DDLua 구조; 기존 DLL 경로 병행. 내부 boot 계약과 외부 플러그인 계약 구분. | 접근성 DLL에 게임 해석/UI/입력/음성/업데이트 모듈 포함. | L 구조적 참고 우선; B UI 관측 사례. 어느 쪽도 직접 통합 승인 아님. |
| ABI | dd\_api.h ABI major 1, minor 0. major 동일·plugin minor≤core; 이름·의존 항목 검증. ADR0018 P7 이전 버전 조합 호환 미보장. | 조회한 빌드/소스에 공개 범용 플러그인 ABI 확인 안 됨. 자체 게임 해석/플랫폼별 빌드 판정. | API(기능 계약)/ABI(바이너리 호출 계약)/게임 빌드(실제 대상) 별개 검증. 버전 번호·동일 DLL 이름은 호환 증거 아님. |
| 의존성/로드 | deps.cpp: 자기 의존·누락·최소 버전 미충족·거부된 의존·순환 거부. 강제 디렉터리 및 동명 DLL 제외 정책 존재. | 기능 모듈은 하나의 DLL 산출물을 구성, 공개 범용 플러그인 의존 그래프는 미확인. | V3 MA/AMM 기존 모드 순서와 DLL 의존/실행 순서 별개. 공통 Source/환경 ID 및 실제 로드 증거 필요. |
| 수명주기 | Early/AppReady/AssetsReady/CampaignLoad/Tick/CampaignUnload 등 구분; 상태 추적/구독·타이머/코루틴 정리. 직접 종료 시 완전 정리 미보장(문서). | 메인 스레드 프레임 관측 및 별도 음성 처리; 화면별 기능 모듈. 종료/완전 정리 계약 추가 감사 필요. | 캠페인/장면 변경 및 재진입에서 관측 ID/큐·구독 정리, 누락/복구 검증. 종료가 안전한 복구라는 보장 없음. |
| 기본 권한 | 일반 DLL 기본 OFF이나 기본 제공 DD Mod Lib 및 DDCore/DDLua 강제 활성화. 스크립트는 Save 활성 목록과 연동, dev 경로 예외. | speech 설정 기본 modEnabled=true, 읽기/쓰기/입력 동작 기능 존재. 업데이트 확인은 설정 off·개발 빌드 등의 차단 분기 존재. | 우리 프로젝트 실제 실행 별도 승인·기본 OFF와 다름. 사용자가 선택하지 않은 구성·자동 실행/외부 통신·쓰기 경로를 모두 분리 검증. |
| 호환성 | steam/nosteam 기준 파일 별도, ABI·런타임 layout 제한 개념 존재. | PE timestamp/SizeOfImage, Steam/DRM-free/이전 DRM-free/UNKNOWN 판정 코드. UNKNOWN이 항상 모든 접근 차단한다는 근거 없음. | 실제 실행파일 SHA-256/build/platform/architecture 및 의존 파일 revision 필요. 현재 빌드/조합 미검증. |
| 보호·위험 | native는 신뢰 실행 코드로 보아야 함. Lua 제한 문서와 패치된 VM/예산은 보안 증명 아님. persistence와 파일 쓰기 존재. | SEH 예외 보호 읽기/쓰기 함수는 데이터 일관성 보장 아님. 업데이트 네트워크·입력 합성 경로 별도. | 원본 RO, 권한 최소화, 실행/전송/비용 승인, 안전 중단/복원. 안티바이러스 예외/보안 설정 약화 금지. |

근거 E10\~17. 특정 엔진 주소, 패치/설치 절차, 실행 가능한 hook 코드 작성 없음. ABI 계약 연구의 우선 후보 L, 실제 UI 관측 사례 B라는 역할 분리는 분석 제안이며 엔진 구현/제품 결정 아님. CL-V5-01/05의 기존 형식 우선·권리 확인·격리 및 별도 승인 불변.

### 의존 라이브러리 및 라이선스 점검

| 계열 | 정적 근거 | 책임·검토할 점 |
| --- | --- | --- |
| L 빌드 | [xmake/native.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/xmake/native.lua) | nlohmann\_json, spdlog, xbyak, simpleini 요구 선언; DKUtil 별도 경로; Windows ole32/shell32/user32/version 및 core shlwapi 링크. 실제 선택된 종속 버전·해시/라이선스 및 전이 의존성 확인 필요. |
| L Lua | [xmake/lua.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/xmake/lua.lua) · [lua/xmake.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/lua/xmake.lua) · [docs/02-architecture.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/02-architecture.md) | Lua 5.4.9 버전 및 소스 SHA-256 선언, C++ 컴파일·자체 수정/정적 빌드; sol2 3.5.0 헤더 언급(실제 DDLua는 Lua C API 직접 사용으로 문서 설명). nlohmann\_json 의존. 전체 패치/실제 빌드 검증 필요. |
| L 선택 기능 | [README.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/README.md) | 기본 배포 목록 MinHook.x64.dll 및 자체 확장 DLL. MinHook 런타임을 모든 모듈 공통 필수라고 단정하지 않음. 기본 배포/옵션/개발 전용 구분 필요. |
| B 빌드 | [Source/Mod/build.ps1](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/build.ps1) | MSVC x64, C++17, /MT, Prism static 링크, ole32/onecore/runtimeobject/UIAutomationCore/rpcrt4/PowrProf/user32/shell32/winhttp. 실제 산출물 import/signature/라이선스 미검증. |
| B Prism/전이 | [Prism MPL-2.0](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/lib/prism/LICENSES/prism/mpl-2.0.txt) · [NVDA LGPL-2.1](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/lib/prism/LICENSES/nvdaController/lgpl-2.1.txt) · [simdutf Apache-2.0](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/lib/prism/LICENSES/simdutf/apache-2.0.txt) | 이 외 concurrentqueue, djinni, dr\_wav, fmt, highway, moderncom, nvgt 관련 라이선스 파일 목록 존재. 실제 각 라이브러리 버전/정적 포함 여부·재배포 의무는 감사 필요. |
| 권리 | [L MIT](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/LICENSE) · [B MIT](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/LICENSE) | 프로젝트 자체 MIT 확인. 게임/제3자 자산, 바이너리, 전이 의존성 및 수정된 VM의 조건은 별개. RIGHTS OPEN 유지. |

의존성 목록은 빌드 선언과 문서 기반 inventory이며 SBOM 완성 아님. 어떤 패키지도 설치/빌드하지 않음. 향후 해시 및 라이선스 확인, 승인 빌드, 바이너리 서명·import/실제 포함 관계, 보안 검토 별도. xmake의 빌드 이후 배치 관련 코드가 존재하므로 실제 빌드도 이번 범위 밖.

### G14-03 — 기존 파일 기반 모딩 가능성 분류

분류는 기존 승인 COM-001의 5종 유지: F=기존 형식 근거 확인(정적/문서), T=기존 기법/조합 실증 필요, E=엔진 의존 연구 후보(파일만으로 동등 기능 입증 안 됨), X=외부 런타임 I/O(범용 V6 또는 제한된 V5 AI 연결), U=불명. E는 특정 DLL 필수 또는 현행 엔진의 불가능 증명이 아니다. 한 기능 안의 정적 정의와 런타임 동작을 분해해 표시. 기존 파일 방식은 V1\~V4 재사용/환원, 신규 엔진 동작은 V5 연구 범위 유지. V6 외부 실제 연결은 별도.

| 분류 | 기능 단위 | 근거/기존 책임 | V5 경계 |
| --- | --- | --- | --- |
| F | 영웅/몬스터 신규 정의·스킬·스탯·스킨·애니메이션·텍스트 | E19 공식 가이드 Heroes/Monsters/Strings 및 원본 경로 구조. V1\~V4 Viewer/편집/Localization/리소스. | 실제 게임 중 개체별 표시 변환·상태 수정과 구분. |
| F | 기벽·장신구·효과·버프·골동품·전리품·기존 몬스터 AI | E19 기존 정의/규칙 및 효과 대상/조건. V1\~V4. | 완전히 새로운 엔진 효과/AI 알고리즘 동작은 T/E/U로 분리. |
| F | 기존 난이도 수치/제한·기존 던전 생성 파라미터·퀘스트/타운 이벤트 | E19 rules.json, 퀘스트/생성/이벤트 항목. | DUN-001/004 및 SYS-004의 기존 구성은 V4; 신규 단계 등록/런타임 구조 변경 별도. |
| F | 기존 가격·비용/시설/보상 규칙 및 정적 리소스 교체 | E19 supplies/loot/inventory/town shops/audio/art. | 동적 가격, 실제 거래 일관성 및 전역 슬롯 증설 증거 아님. |
| T | 관계·질병·변신·소환·희생·반격 기법의 기존 버프/효과 조합 | SYS-003; E19 기존 기능, E14 제작자 스크립트 상태 후보. | 개별 기술과 조합의 실제 동작/해제/중복 검증. 기존 조합 가능하면 V4. |
| T | 캠페인 분기·퀘스트 해금·이벤트 연쇄·조건부 보상/기존 시설 처리 | SYS-004/DUN-002/ECO-002/003 및 V4 STY/ECO. | 기존 표현과 실제 저장·중복 처리의 한계 확인. 기존 형식만으로 새 상태 지속 보장하지 않음. |
| T | 정적 캐릭터 크기/위치·스킨 이미지/Spine/FX·UI 리소스 조정 | 기존 리소스/스킨 편집 가능; E19, V1 HS/V4 THM. | GFX-001\~004/006/008의 실제 장면별 표시 제어와 독립. 정적 크기 조정으로 실제 입력 영역 보장 없음. |
| E | 실제 게임 사건/상태 읽기 및 개체 수명주기 | E11/E13/E14/E17 정적 커뮤니티 엔진 접근 사례. | ENG-003/SYS-001, TV-05/09. 실제 권한·관측·지원 빌드 별도. |
| E | 신규 범위 상태 모델·임시 상태 및 별도 지속성 | E14 sidecar/actor handle 연구 사례. | SYS-001/002, TV-09/10. 기존 Save 표현 우선; 파일 쓰기/별도 저장 미승인. |
| E | 실시간 대화 표시/문맥 선택/응답 보호의 게임 실행 부분 | E13/E17 관측·UI 후보; 실제 생성형 AI 표시 코드 확인하지 않음. | AI-001\~003, TV-07/08. 외부 연결/비용은 X. |
| E | 기존 표현으로 충족 못하는 동적 통화/가격·생산/투자/세금 및 거래 규칙 | E14 상태/이벤트는 참고만, 해당 경제 기능 실제 근거 부족. | ECO-001\~003; TV-11/12. 새 통화 등록/원자성/경제 공식 미확인. |
| E | 실제 진행 중 던전 생성·재구성 및 장기 상태·신규 난이도 엔진 후보 | E13/E14 런타임 상태/사건 근거는 해당 신규 기능 직접 증거 아님. | DUN-001\~004, TV-13/17 및 TV-10. 기존 파일 지원 먼저 검사. |
| E | 실제 런타임 개별 영웅/스킨/장면별 설정 선택 및 프리셋 적용 | E14 개체 핸들 참고, G11 정책 채택; 정확한 표시 제어 증거 없음. | GFX-005/006/009/010, TV-15/14/16. 도구 내부 프리셋 편집/저장은 별도 기존 후보. |
| X | 실시간 AI 외부 호출/응답, 연결·비용·전송 | AI-001\~004의 외부 연결 조건. E17의 GitHub update 확인은 일반 네트워크 코드 사례일 뿐 AI 증거 아님. | V5 제한된 AI만, 기본 OFF/수동 우선. 실제 provider/전송/비용 별도. |
| X | 게임 간 이벤트 전달·스트리밍·기기/IoT·외부 명령 | V6 CL01/BRG/EVT/G2G/STR/DEV; G14 공통 읽기 근거만 조건 참조. | V6 실제 외부 연결·출력·게임 변경 독립 승인 및 검증. |
| U | 상태창·던전·전투 실제 스탠딩 크기/기준점·카메라 확대·UI 런타임 배치 | GFX-001\~004/007/008의 정확한 확대 DLL 미확보 E08; E17 캐릭터/화면 관측이 렌더 변환 증거 아님. | G14-05 BLOCKED\_INPUT; 기존 파일/엔진 방식 판정 보류. |
| U | 신규 난이도 단계 등록 자체, 신규 통화 등록/전역 음향 슬롯/CM 신규 등록 및 코덱 | E19 최신 공식 모딩 기능 상세 문서 미확보, E09 BM01\~12 미확보. | DUN-004/ECO-001/G13 범위 검토, 기존 형식 우선. CM/슬롯 독립 신규 ID 보류 유지. |

분류 17개 기능 단위(F4/T3/E6/X2/U2). 기능 단위 수는 REQ 개수나 구현 비율이 아님. 2026-11-04 공식 개선 공지와 12-01 모드 관리자 소식은 기존 파일 기반 가능 범위 재조사가 필요함을 뒷받침하지만 세부 필드 지원/기존 한계 해소를 확정하지 않는다. 원본 게임 폴더 구조/기존 모드 표본을 다음 조사에서 동일 build로 대조. 새로운 기능이 기존 방식으로 확인되면 기존 버전 책임에 환원하는 CR 후보를 검토하며 동결 기준선 자체는 지금 변경하지 않는다.

### G14-04 — 런타임 이벤트·상태 관측 계약

E13 event coverage의 Markdown 표를 고정 commit에서 구분별 기계 집계. 156행 중 관측 여부가 기록된 앞 3군 146행, 후속 미구현 별도 10행. availability는 문서의 '可用' 열이고 실제 수신과 별도.

| 구분 | 목록 | 제작자 사용 가능 표기 | 관측 보고 | 미관측 | 후속 미구현 |
| --- | --- | --- | --- | --- | --- |
| native | 91 | 90 | 29 | 62 | 0 |
| query | 11 | 10 | 4 | 7 | 0 |
| semantic | 44 | 44 | 34 | 10 | 0 |
| 후속 | 10 | 해당 없음 | 해당 없음 | 해당 없음 | 10 |
| 합계 | 156 | 144 (146행 중) | 67 | 79 | 10 |

문서상 관측 예: native.BattleCreatedEvent/BattleDestroyedEvent/MonsterDeathEvent/RaidGoalsCompleteEvent, InventoryAddItemEvent/RaidStartEvent, campaign.load/unload. OptionsSavedEvent는 사용 가능 표기이나 관측되지 않음. [campaign.save](http://campaign.save)는 이 coverage 스냅샷의 후속 P4 행에 있지만 ADR0031 및 persist 소스에 이후 구현 설계/코드 존재. <b>문서별 단계 불일치</b>를 별도 기록한다. 오래된 이벤트 표의 미구현 표시를 현재 코드 전체 미구현으로, 이후 코드 존재를 실제 관측 성공으로 간주하지 않는다. 실제 원본 test\_events.log, exact executable/모드 조합 미확보로 제3자 보고이며 V5-TV-05 PASS 0.

| 관측/상태 | 정적 확인 및 제한 | 향후 V5 검증 기준 |
| --- | --- | --- |
| 스레드 및 큐 | Hub 구독/해제·owner/scope/큐 처리 및 메인 스레드 dispatch, ADR0009 비주 스레드 사건 복사/지연·읽기 전용·포인터 NULL 설계. | 발생/수신 시점, origin/dispatch 스레드, 순서/누락/중복·지연, 실제 기준 사건 대조. 지연 payload에 없는 객체를 추정 금지. |
| 구독 수명주기 | owner 및 process/campaign/raid/battle 범위, scope 종료 제거. 문서에 캠페인/장면 변화·직접 종료 예외. | 대상 전환/해제 후 잔류 구독, 재진입·중복 호출, 강제 종료/실패 복구. 미승인 스크립트 실행 금지. |
| 읽기 vs 변경 | SDK에 읽기/쓰기·취소 가능성 표시, .pre와 나머지 계약 차이; PvP 비변경 정책 ADR 존재. B는 safeRead와 safeWrite·입력 코드 존재. | 이번 연구 읽기 전용; 변경·취소·입력 합성·PvP 동작 제외. 기능/권한별 capability 구분 및 차단 확인. |
| 개체 식별 | Lua 문서 actor handle은 kind/id/campaign/raid/battle 순번 등 값으로 재해석; 전투별 monster guid 재사용, 무효 핸들 처리. | 정의 Source/RecordRef와 실제 개체 ID 분리; 이름/포인터/클래스만으로 동일 개체로 판단 금지. 전투/캠페인 종료 후 무효화. |
| 상태/예산 | Lua VM 캠페인 단위, 제한 환경·예산/타이머/코루틴, dev 재로딩 및 파일 경로 제한. 문서상 예산·종료 예외 존재. | 정상/실패·지연/취소 및 다중 모드, 제한 우회/권한 범위, 회귀. native 확장 및 sandbox 보안 보장 아님. |
| 별도 저장 | ADR0031/store.h: 계정/프로필/플러그인/key/버전, roster/raid hash+size, current/prev, mismatch/empty/unavailable 분리. FNV-1a64는 일관성 비교용이며 보안 해시 아님. | 실제 Save 도구 쓰기 금지. 새 캠페인·동일 슬롯/계정 분리·정상 저장/재로드·오래된 상태/mismatch 거부, 별도 저장 승인 전 연구만. |
| 거래/복구 | sidecar와 게임 저장 사이 원자적 거래가 없다는 제작자 명시; 비동기 쓰기 및 종료 대기·실패가 별도. | 중간 장애/동기화/복원·이전 세대/중복 처리, 실제 게임-별도 저장 간 일관성 증명. 경제 원자성 추정 금지. |
| B 화면 관측 | main thread focus/상태 관측, UI 텍스트/Localization 해석 및 speech 분리. 읽기/쓰기 및 업데이트 통신 경로 함께 존재. | 관측 결과와 실제 렌더/입력/상태 변화 구분. 외부 통신 및 입력/변경 분리, 실패/정상 게임 회귀. |

최소 관측 증거 모델 제안: 사건/지원 분류, Source/build/revision, 캠페인/raid/battle/개체 식별, 발생/관측 시각과 순서, origin/dispatch 스레드, 관측 필드 및 누락/지연/중복/불명, 독립 기준 사건, 권한/환경, 실패·원본/Save 불변, evidence\_level. 실제 인터페이스/저장 형식/SDK는 채택하지 않음. V6 D06/D18의 BRG/EVT 조건 근거로만 연결(실제 I/O/송신/기기/동작 승인 아님).

### 현행 작업 상태 및 다음 단계

| 작업 | 현행 상태 | 다음 처리 |
| --- | --- | --- |
| G14-01 | STATIC\_PARTIAL — 심화 1차 완료 | 정확한 GFX DLL·BM01\~12·최신 상세 명세/사용자 build 확보 전 전체 종료 금지. |
| G14-02 | STATIC\_PARTIAL — 구조/ABI/의존성 심화 완료 | 빌드별 허용 경로·실제 의존/라이선스·강제 활성화/복구 감사 필요; 실행 미승인. |
| G14-03 | STATIC\_PARTIAL — 17 기능 단위 분류 완료 | 최신 공식 변경 상세/실제 파일 대조 및 개별 조합 실증 필요. |
| G14-04 | STATIC\_PARTIAL — 이벤트 표/관측 계약 심화 완료 | 원본 로그·현재 build·권리 및 별도 실행 승인 이후 기준 사건 실제 대조. |
| G14-05 | BLOCKED\_INPUT | 정확한 스탠딩 확대 DLL 이름/링크/압축본과 build 필요. 일반 UI 관측 코드로 대체하지 않음. |
| G14-06 | STATIC\_PARTIAL | 상태·sidecar 분석 진전; 파일/게임 지속성 및 도메인 시험 별도. |
| G14-07 | PLANNED | V6 읽기/외부 I/O 권한 및 전달 계약 분리, 독립 연구. |
| G14-08 | PLANNED | 정적 안전·권리/의존성/기본 OFF 검수 및 격리 환경 준비(실제 시험 전 필수). |
| G14-09 | PLANNED | 17 TV별 통합 증거 검수 및 CR 여부 판단. |

다음 작업 추천: G14-06 상태·지속성 심화와 G14-08 정적 안전/권리/호환성 사전 감사. G14-05는 정확한 모드 자료 미확보 상태에서 별도 수집. 최신 공식 변경 상세 원문을 확보하면 G14-03 분류 revision 검토. 실제 실행은 사용자 별도 승인 및 권리·격리/복구 계획 충족 전 금지. G14 OPEN\_PLAN\_VERIFY, 7 위험/RIGHTS OPEN, BL-R04/05 및 82/16 유지. 실제 TV NOT\_RUN 17/17. 기존 문서 초기 상태는 이력이며 이 섹션의 정적 작업 상태가 현행.
