# V5 G14 — L05 Shared Loader 0.3.8 Static Analysis 2026-12-09 v0.1

Notion: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-L05 — winmm.dll Shared Loader 0.3.8 내부 구조 심층 분석 (2026-12-09 KST)

G14-SCOPE-01에 따라 DLL 자체 및 엔진 연동의 정적 분석에 한정. 사용자 첨부 winmm.dll 원본 직접 읽기, SHA-256 재계산, objdump -p/-h/-d/-t 및 ASCII/UTF16LE 문자열 추출, Python PE export/.pdata 및 RIP-relative 참조 대조 수행. 원본 실행·로드·패치·컴파일·설치·네트워크 연결 없음. 전체 디컴파일/간접 호출 전수 감사 아님. 아래 RVA는 분석 표본 내부의 코드 위치를 재확인하기 위한 상대 오프셋이며 게임 실행 파일 패치 위치가 아님. 원본 소스/바이너리/개인 절대 경로/패치 바이트 미복제.

### A. 표본 및 PE 구조

| 항목 | 직접 확인 |
| --- | --- |
| 파일 및 식별 | winmm.dll; 시작 메시지 Shared Loader 0.3.8 |
| 크기 및 SHA-256 | 1126400 bytes / cea1a447640f7a0710b811803dc1dc62badb29a850e8b713cf59c14ff114b503, L01/L02/L03 일치 |
| PE | AMD64 PE32+, 11 sections, entry RVA C860 |
| 주요 섹션 | .text, .rdata, .buildid, .data, .pdata, .tls, .reloc 및 debug 4개 |
| 예외 처리 | .pdata RUNTIME\_FUNCTION 1834개; 전체 함수 수 의미 아님 |
| 보호 메타 | HIGH\_ENTROPY\_VA, DYNAMIC\_BASE, NX\_COMPAT; 인증서/LoadConfig/Delay Import 디렉터리 없음 |
| 도구체인 | MinGW-w64 및 libc++/unwind 문자열, generated proxy.S 디버그 흔적. 정확한 빌드 환경/소스 미확인 |
| Import | 13 DLL 이름, 209 심볼. USER32/KERNEL32 및 CRT API-set 11개 |
| Export 분류 | 214 엔트리/213 이름 = 멀티미디어 proxy stub 181(이름180+ordinal-only1), Native API8, GCC/unwind 계열25 |
| 신뢰 범위 | 임베디드 인증서 없음은 카탈로그 서명/악성 여부/안전성의 판정 아님 |

L03의 213 export 이름 전체를 멀티미디어 API로 읽으면 안 된다. 180개 이름 proxy stub 및 ordinal-only 1개 바이트 패턴과 공통 분기 구조를 대조했고, 나머지 8+25 이름 분리 확인. PE timestamp의 제작 날짜 신뢰성 미검증.

### B. 내부 제어 흐름과 근거

| 연구 ID | 구간/함수 RVA | 직접 확인한 처리 | 잔여/제한 |
| --- | --- | --- | --- |
| WIN-R01 | C860/C880 → 44C0 → 4520 | CRT 진입부에서 attach 처리 함수 호출. PROCESS\_ATTACH 분기에서 DisableThreadLibraryCalls, CreateThread(초기화 worker), 성공 시 CloseHandle. attach 함수는 1 반환; worker 성공 의미 아님. | TLS/CRT 전체 종료 흐름 및 스레드 생성 실패 후 관측 미실증 |
| WIN-R02 | proxy stub → C517 → 4370/43D0 | CPU flags/GPR/XMM 상태 저장·복원, 공통 resolver, InitOnceExecuteOnce, GetSystemDirectoryW + winmm.dll, LoadLibraryExW, GetProcAddress로 181개 중계 함수 주소 테이블 구성. | 전체 Windows 버전 export 호환성 미검증 |
| WIN-R03 | 4370/43D0 | 조회 범위/초기화 실패에서 RaiseFailFastException 호출. 해석상 실제 시스템 DLL 또는 요구 export 일부 누락으로 전체 proxy 호출 실패 가능. | 실제 오류 상황/종료 관측 없음 |
| WIN-R04 | 4520 | GetModuleFileNameW로 host/self 경로 취득, Darkest.exe 비교, 설치 위치·로그 경로 구성 및 초기화 메시지. 99\_YA 및 Utility.ini 경로 탐색. | 실제 파일 배치 및 경로 선택의 모든 우회 분기 미복원 |
| WIN-R05 | 66E0 | mods 폴더 탐색, 코드 일치 폴더 검사. 열거/검사 실패와 Ambiguous mod folder code 진단으로 복수 일치 분기 확인. | 재귀 탐색/모든 prefix 비교 규칙 및 전체 모드 우선순위 미확인; 게임 공식 로드 순서와 동일하다고 볼 수 없음 |
| WIN-R06 | 8090 | host/실행 파일 읽기, PE 아키텍처·이미지·섹션 경계 검사, compatibility profile/코드 contract/서명 중복/RTTI 및 resolved section 검증 관련 분기·문자열 참조. | 정확한 지원 build/profile 값, 모든 시그니처 및 현재 Darkest.exe 대응 미확인 |
| WIN-R07 | 4520의 detector 초기화 → 5AA0 | compatibility 검사 성공 후 SDL2.dll GetModuleHandleW, SDL\_GL\_SwapWindow GetProcAddress, hook 관련 함수 호출, 성공 시 ready flag 1 및 원래 함수 포인터 저장. | 화면 출력 호출 자체를 변경하는 메모리 hook; 실제 실행/그리기 성공 미검증 |
| WIN-R08 | 4520 모듈 루프 | 12개 모듈 이름/폴더 코드/Start 함수/기능 mask 테이블을 이용하는 루프. LoadLibraryExW → GetProcAddress(Start) → 간접 호출(첫 인자 0) → 반환값 0이면 INITIALIZED 로그, 비0이면 NativeFailureReason 조회 시도. 누락·실패 NativeReportFailure 분기. | 나머지 인자/정확한 C 타입/로딩 시 DLL 자체 DllMain 부작용/의존성 그래프 미복원 |
| WIN-R09 | 5AA0 → 61A0 | swap hook에서 약 500ms 간격(GetTickCount64 비교)으로 상태 검사, VirtualQuery 기반 읽기 경계 및 게임 심볼 조회, 문자열 marker 검사, Roster/Enabled INI 읽기(기본값1). active mask 원자적 갱신, 일부 접근 실패에서 0 설정. | 게임 내부 marker의 생산자/정확한 의미·캠페인 경계·실제 활성 여부 미확인 |
| WIN-R10 | 5AA0 | Utility → Town → AutoTorch 전용 callback, 일반 overlay 8개 슬롯의 순서 호출, 마지막 원래 swap 함수 호출. | 등록 콜백 내부 예외/수명/스레드 안전성 및 detach 전 정리 미확인 |
| WIN-R11 | 32D0, 3470, 4520 worker loop | 활성 mask 조회와 실패 mask 수집은 별도 상태. 일부 비지원 비트 제외. NativeReportFailure는 허용 마스크와 교집합 후 실패 누적 및 로그. worker Sleep(1000), active mask 변화 로그, 실패 및 창 조건에 따라 EnumWindows/MessageBoxW. detector 불가 시 실패 표시 경로의 별도 마스크 사용. | 표시 마스크를 실제 active mask로 해석 금지. 실패 보고가 이미 적용된 모듈/메모리 변경 원복을 보장하지 않음 |
| WIN-R12 | 3F40 | NativeMods.log 경로 참조, CreateFileW(append 접근/OPEN\_ALWAYS), GetLocalTime, WriteFile, CloseHandle. | 로그 쓰기 실제 결과·로테이션/크기 제한 및 원본 Save 미변경 보장 미검증 |

확인된 흐름: 시스템 winmm 호출 중계 경로(지연 초기화)와 DLL attach 시 worker 경로는 별개. worker의 호환성/activation detector 실패는 후속 모듈 로딩 루프로 이어지는 정적 분기가 존재하므로 호환성 검사 하나만으로 모든 모듈 로드가 차단된다고 볼 수 없다. 모듈별 검증·활성 여부와 로딩 여부는 독립. Start의 성공도 이후 기능 활성/실제 정상 동작을 보장하지 않는다.

### C. 12개 모듈 등록 테이블

| 순번 | 폴더 코드 | DLL | 시작 export | 기능군(이름 기반) |
| --- | --- | --- | --- | --- |
| 1 | 99\_YA | Utility.dll | UtilityStart | 공용 유틸리티 |
| 2 | 99\_ZB | QuirkTransfer.dll | QuirkTransferStart | 기벽 이전 |
| 3 | 별도 분기 | TownRules.dll | TownRulesStart | 마을 복합 규칙 |
| 4 | 99\_ZF | AntiquarianParty.dll | AntiquarianPartyStart | 골동품 수집상 파티 |
| 5 | 99\_ZG | AutoTorch.dll | AutoTorchStart | 횃불 |
| 6 | 99\_ZJ | EpicRetreatQuirks.dll | EpicRetreatQuirksStart | 퀘스트/후퇴 기벽 |
| 7 | 99\_ZH | CurioReveal.dll | CurioRevealStart | 골동품 정보 |
| 8 | 09\_CA | FarmQuestRows.dll | FarmQuestRowsStart | 퀘스트 UI 행 |
| 9 | 99\_ZI | TrinketAdaptation.dll | TrinketAdaptationStart | 장신구 |
| 10 | 45\_CB | FarmLightCycle.dll | FarmLightCycleStart | 농장 조명 |
| 11 | 41\_EA | SpSkillUtility.dll | SpSkillUtilityStart | 스킬 유틸리티 |
| 12 | 99\_ZK | SanitariumPlus.dll | SanitariumPlusStart | 치료소 |

테이블 순서와 Start 이름은 바이너리 포인터 배열 및 12회 루프에서 확인. 기능군의 실제 구현 의미는 이름/진단 기반 후보. TownRules는 배열의 folder code가 null이며 별도 분기. 모든 12종 실제 설치/로드 확인 아님. 이전 로컬 inventory에는 TownRules 및 winmm만 해당 이름으로 확인됨. Hero Skin Viewer 시작 함수는 이 고정 테이블에서 발견되지 않음; 별도 DDModLoader와 같은 제품/로더로 단정 금지. 동적 검색 가능성 전체 감사 아님.

### D. Native API 8개 직접 분석

| Export | 관찰된 계약(정적) |
| --- | --- |
| NativeRegisterLifecycle | non-null 포인터 1개를 원자적 compare-exchange로 빈 슬롯에 등록. 이미 점유 시 0, 성공 1. overlay ready 조건은 이 함수에 없음. |
| NativeEmitLifecycle | 같은 포인터 슬롯 원자적 읽기, 등록 없으면 반환, 있으면 간접 tail-jump. 사건 ID/페이로드 타입 미확인. 다중 subscriber bus 아님. |
| NativeIsFeatureActive | 입력 mask에 특정 제외 비트 포함 시 0. 그 외 현재 active mask에 요청 비트 모두 포함될 때 1. 입력 0의 경우 참 반환 경로 존재. 인가/보안 권한 확인 API 아님. |
| NativeRegisterOverlay | non-null 및 ready flag 확인, 빈 일반 callback 슬롯 8개 중 최초 CAS 성공 시 1, 모두 점유 시 0. |
| NativeRegisterUtilityOverlay | non-null 및 ready flag 확인, 전용 슬롯 1개 CAS 등록. |
| NativeRegisterTownOverlay | 같은 방식, 별도 전용 슬롯 1개. |
| NativeRegisterAutoTorchOverlay | 같은 방식, 별도 전용 슬롯 1개. |
| NativeReportFailure | 첫 인자 mask와 두 번째 메시지 후보를 사용, 허용 비트 필터 후 실패 누적 및 로그 경로. 자동 unload/rollback 근거 아님. |

실제 1 lifecycle 슬롯 + 3 전용 overlay + 8 일반 overlay 슬롯. 총 12 콜백 저장 위치이지만 12개 모듈과 1:1 대응하지 않는다. 반환값 및 슬롯 수는 디스어셈블리에서 직접 확인. export 명칭 외 전체 SDK 헤더/콜백 ABI/ownership 계약 미확보. 8개 Native export 중 명시 unregister/stop 없음. 일반 Import 목록에 FreeLibrary 없음. 내부 정리·간접 해제 가능성은 전수 분석하지 않았으므로 절대 unload 불가 단정 금지.

### E. 활성화와 파일/메모리 영향

- 활성 판단은 Utility.ini Roster/Enabled, 게임 내부 읽기 경계, localization 형태의 marker 문자열과 대응 토큰(예: TOWN\_RULES\_V1, str\_tr\_recruit\_cost\_enabled, ZE\_TRINKET\_TABS\_V1 등)을 사용한다. 설정 파일의 존재 및 DLL 로드 성공과 구별된다. 해당 문자열을 변경하거나 detector를 우회하는 조작은 수행하지 않음.
- NativeIsFeatureActive의 요청 mask 판정은 등록/설치/실행 성공이나 사용자 승인 검사가 아니다. worker의 별도 오류 표시 마스크 역시 기능 강제 활성 증거가 아니다.
- VirtualProtect 및 FlushInstructionCache를 호출하는 내부 함수와 hook 초기화/적용 경로가 확인된다. VirtualAlloc/Free, Thread32First/Next, SuspendThread/ResumeThread, Get/SetThreadContext 등 Import 존재; MinHook 계열 문자열은 L03에서 확인. 전체 실제 실행 경로·원자성/복구 미검증.
- 일반 Import에 네트워크 전용 라이브러리 확인 안 됨. 동적 조회·로드된 제3자 모듈까지 검사한 것은 아님. 안전/외부 통신 없음 단정 금지.
- 로그 파일 쓰기는 함수 호출 근거로 확인. 다른 파일 변경 API는 Import 수준과 구분한다. 실제 원본 Save 쓰기·복구 및 권리 미확인.

### F. 남은 분석 및 상태

STATIC\_DEEP\_REVIEW\_PARTIAL: proxy/attach/worker/12개 모듈 테이블/8개 Native API/activation polling/logging의 선별 제어 흐름 확보. 전체 1834개 .pdata 엔트리 및 모든 간접 호출·프로파일 복원·데이터 레이아웃 감사 미수행. 현재 게임 exe 바이트 미확보, 27064903 Build ID와 해당 DLL 호환 미확인. 정확한 원본 제작자/라이선스/종속 모듈 원본 미확보. DllMain 종료·hook 제거·callback 해제·실패 후 원복/실제 검증 미확인. 다음 작업: TownRules.dll 자체의 TownRulesStart/NativeFailureReason 및 Shared Loader 등록·활성 조회와 연결되는 실제 import/동적 조회/상태 접근 경로를 정적으로 대조. 우리 제품 설계/기술 선정은 범위 밖.

L01\~04 및 G14-SCOPE-01 보존. G14-02/06/08 근거 보강, G14-05 STATIC\_PARTIAL, TV17 BLOCKED\_INPUT, 실제 TV 31/31 NOT\_RUN, G01\~07 완전 충족 0/7, G14/D06/D18 및 위험/RIGHTS OPEN. REQ/AC/TV/CR/기준선/제품 코드 변경 없음.
