# V5 G14 — L07 HeroSkinViewer 1.5 Engine Hook Static Analysis 2026-12-09 v0.1

Notion: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-L07 — HeroSkinViewer 1.5 엔진 접근·초기화·Hook·호환성·복구 구조 (2026-12-09 KST)

G14-SCOPE-01에 따라 제품 설계 제외, L04 모딩 사례와 분리. 사용자 첨부 ZIP 및 내부 DLL을 재열람하고 SHA-256, PE/Import/Export/.pdata, source/viewer.c 및 관련 inc 원문, objdump x64 진입점과 IAT 호출 및 코드 쓰기 분기를 직접 대조. 실행/컴파일/설치/변경/외부 연결 없음. 원문 전체/바이너리/게임 패치 주소 및 바이트 미복제. 소스와 바이너리의 선택적 경로 대응 근거이며 재현 빌드 전수 동치 아님.

### A. 표본

| 항목 | 결과 |
| --- | --- |
| ZIP SHA-256 | fadc7c6d1a8a25fa9de791725420f0af5eaf92b5d97d5a56820f98ee0ac9bfd1 |
| DLL SHA-256 | 0173d4d6c88ebdc2da058a9080b102b0dfe721893352351760ac62f199559dba |
| DLL 크기 | 314368 bytes; L02/L03 동일 |
| 형식 | AMD64 PE32+, 6 sections, entry RVA 1000, .pdata 36 entries |
| Import | KERNEL32 16, USER32 5, 총21. SDL2/FMOD 동적 조회 별도 |
| Export | \_fltused, reloc\_anchor (데이터 2개, Start/Stop 함수 export 없음) |
| 빌드 표기 | build.txt: Zig 0.17.1, x86\_64-windows-gnu, freestanding, custom DllMain entry |
| 보호 | HIGH\_ENTROPY\_VA/DYNAMIC\_BASE/NX\_COMPAT, Security/TLS/LoadConfig/Delay Import directory 없음; 안전/서명 검증 아님 |
| 대상 | project.xml TargetBuild 28385, DDModLoader 및 지원 x64 game build 필요. 사용자 Steam BuildID 27064903과의 일치 미검증 |

### B. 초기화·호환성·Hook

| ID | 원문/정적 증거 | 관찰 및 한계 |
| --- | --- | --- |
| HSV-E01 | viewer.c 487\~489; PE entry RVA1000 시작 reason 비교 | PROCESS\_ATTACH에서 log path 설정/시작 로그/install 호출. 반환값 무시, DllMain 항상 TRUE. DETACH 별도 처리 없음. |
| HSV-E02 | project.xml; build.txt; PE exports/imports | DDModLoader 필요는 제작자 메타데이터. 제공 DLL에는 DDModLoader SDK Start 및 Shared Loader Native 등록 export/명칭 근거 없음. L05 12종 고정 배열에 없음. 실제 로더 원본/공존/로드 순서 미확인. |
| HSV-E03 | viewer.c 245\~249 | GetModuleHandleW(NULL)로 현재 host image base 획득, MZ/PE/AMD64/PE32+/최소 SizeOfImage 검사. 파일명/Steam BuildID/전체 exe SHA-256 확인은 없음. |
| HSV-E04 | viewer.c 250\~253; [verified.inc](http://verified.inc) 36\~109 | 필수 바이트 비교 7개 및 FNV-1a32 검사 영역 50개(길이 합계3443 bytes, 중복 영역 가능); 하나라도 불일치하면 install 중단. 이미지 전수 검사 아님. |
| HSV-E05 | [verified.inc](http://verified.inc) 17\~34,89\~107 | DarkestCrashFix 모듈 존재 및 ActorDot trampoline 형태·분기·VirtualQuery 지역 검사 후 해당 한 영역의 해시 계산에서 원래 바이트로 간주. 실제 게임 바이트 복원/다른 패치 허용 아님. |
| HSV-E06 | viewer.c 254\~332; motion\_[audio.inc](http://audio.inc) 14\~32 | 선택적 10개 검사 그룹: 모션 라벨/현지화/선택 영웅/대형/방어 위치/halo/말풍선/목표 텍스트/배경/음향. 각 기능 제한 또는 native 유지, 핵심 설치는 계속 가능. |
| HSV-E07 | viewer.c 333\~450 | 기본 call-site 25 = 패널4+raid/body16+effect point5. 선택 말풍선2+목표 텍스트3+배경2 = 최대32. actor route5는 raid16 내부 경로 선택, 추가 hook 수 아님. 32는 정적 최대치, 실설치 수 아님. |
| HSV-E08 | viewer.c 341\~450; binary RVA2A9E/2AC2 IAT VirtualAlloc | 근거리 trampoline 메모리 확보·경로 구성·상대 분기 범위 검증. 실패 시 변경 전 종료/할당 해제. MinHook 의존 호출 근거 없음. |
| HSV-E09 | viewer.c 451\~479; binary RVA31CD\~33B8 | trampoline 실행 읽기 보호, 게임 코드 페이지별 보호 변경, 모듈 고정 성공 확인 후 호출 대상 변경, cache flush 및 페이지 보호 복원 시도. 함수 전체 대체와 구별되는 call-site redirection. |
| HSV-E10 | viewer.c 459\~487; binary RVA327E,32DA,33AB,33D6 | 사전 준비 실패 시 보호 복원 시도 및 trampoline 해제. 실제 코드 변경 후 원본 displacement 저장/복원 경로 없음. flush/복원 반환값 미검사, 패치 중 스레드 정지/동기화 근거 없음. |
| HSV-E11 | viewer.c 472,487; binary pin 호출 분기 | GetModuleHandleExW에 pin 및 address 기반 플래그 전달. attach 외 초기화/종료 작업 없음. 기능 OFF와 hook 해제는 다름. 강제 unload·정상 재설치·중복 로드·종료 복구 미실증. |

### C. 엔진 호출 및 상태 접근

| ID | 원문 | 관찰 및 한계 |
| --- | --- | --- |
| HSV-E12 | viewer.c 111\~129,206\~240 | 원래 matrix 함수 호출 전 local transform 수정 후 정상 반환 때 원복; queue 함수가 생성한 draw entry의 sprite pointer/sort key 변경. UI pass 유지 의도. |
| HSV-E13 | [raid.inc](http://raid.inc) 106\~132,279\~374,382\~425 | 현재 raid pointer/영웅 목록/vtable 비교/선택 상태 및 sprite 확인. 원래 render 호출 전 stack/published matrix 64 bytes 각각 백업, 정상 반환 후 복원. 깊이 초과 및 비대상 원래 경로. FX 좌표와 halo 별도. |
| HSV-E14 | [motion.inc](http://motion.inc) 205\~263,264\~343,23\~28,64\~79 | native skin binding 먼저 호출, 영웅 pointer/ID 및 resource definition의 vtable 함수 조회. native resource load/create/rebind/clip 함수, handle release 및 deferred deletion 사용. 텍스처 없거나 clip 실패 시 후보 해제. |
| HSV-E15 | [raid.inc](http://raid.inc) 38\~85; viewer.c 134\~186 | GetModuleHandleW(SDL2.dll), SDL\_AddEventWatch/SDL\_GetModState 동적 조회. 관찰 callback은 이벤트 제거하지 않으며 PID/focus·최근 draw·modifier 검사, atomic pending wheel. 등록 제거 SDL\_DelEventWatch 경로 없음. |
| HSV-E16 | motion\_[audio.inc](http://audio.inc) 14\~32,48\~109 | 코드 5개 검사 후 fmodstudio에서 4개 API 조회. native audio group town active/raid inactive 및 one-shot 확인, native wrapper 또는 GUID 기반 instance create/start/release. attach 시 음향 초기화 실패 후 재시도 경로 미확인. |
| HSV-E17 | raid\_[bark.inc](http://bark.inc); raid\_[objective.inc](http://objective.inc) 5\~15,35\~71; viewer.c 303\~332 | 게임의 draw command·text matrix/clip/sort/pass, body bounds/camera 조회 및 변경. 선택 검사 실패 시 원래 UI 유지 의도. 실제 입력/클릭·게임 판정 불변은 미실증. |
| HSV-E18 | viewer.c 191\~203,487; 전체 제공 runtime source | DLL 인접 HeroSkinViewer.log 생성/초기화 시 덮어쓰기, 이후 append 및 OutputDebugStringA. WriteFile 반환 및 쓰기 길이 미검사. 명시적인 게임 EXE/Save 파일 쓰기 경로는 읽은 소스에서 발견되지 않음. native calls 내부의 파일·상태 효과 미확인. |

### D. 실패 및 복구 판정

| 조건 | 원문상 처리 | 남은 위험 |
| --- | --- | --- |
| host/필수 시그니처 불일치 | 설치 중단, 로그 | DllMain TRUE, 로더의 성공 판정과 불일치 가능 |
| 선택 검사 불일치 | 관련 기능 제한 | 일부 기능만 동작하는 상태의 정확한 관측 필요 |
| trampoline/분기 검증 실패 | 설치 전 종료/해제 | 할당·해제 API 결과 전체 검증 없음 |
| 페이지 보호/pin 실패 | 코드 변경 전 보호 복원 및 해제 시도 | 보호 복원 반환값 미확인 |
| 성공 후 기능 OFF | 렌더링 조건에 따라 원래 표시/동작 경로 | 패치 자체/등록 callback 유지, 전체 기능 비활성 보장 아님 |
| 렌더 정상 반환 | matrix 복원/리소스 정상 경로 해제 | native 함수 예외/비정상 종료 시 원복 보장 없음 |
| DLL 종료/언로드 | 명시적 detach/stop/unregister 없음, pin 사용 | 동적 언로드 및 hot reload/완전 rollback 근거 없음 |

VirtualQuery는 CrashFix trampoline 검사에서 확인되며 모든 game object pointer 검증 수단은 아님. 고정 host RVA/객체 layout/간접 native 함수에 의존한다. CPU 명령어 캐시 갱신 및 정상 경로에서 보호·matrix 복원을 시도하지만 프로세스 종료·예외·동시 실행과 안전한 rollback을 보장하지 않는다. 일반 Import에는 전용 네트워크 DLL 없음. 게임 내부 간접 호출 및 외부 모듈 영향 전수 분석 아님. 권리·실제 host byte/profile 및 로더 원본 미확보.

### E. 종료 상태

L07 STATIC\_DEEP\_REVIEW\_PARTIAL — 소스 18개 근거 행/PE 및 선택된 바이너리 진입·보호·쓰기·pin 분기 대조 완료, 실제 hook 설치/실행 0. 기존 L03, L04, L05, L06 및 G14-SCOPE-01 보존. G14-05 STATIC\_PARTIAL, TV17 BLOCKED\_INPUT, TV 31/31 NOT\_RUN, G01\~07 완전 충족 0/7, G14/D06/D18 및 위험/RIGHTS OPEN. 다음 G14-L08: 3개 DLL의 로더/ABI/엔진 접근/실패·복구 차이 통합 비교, 연구 잔여 증거 정리. 실제 실행 승인이나 제품 설계/REQ/AC/TV/CR/기준선/코드 변경 없음.
