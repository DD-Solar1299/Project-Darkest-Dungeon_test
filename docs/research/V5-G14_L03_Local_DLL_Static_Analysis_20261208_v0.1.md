# V5 G14 — L03 Local DLL Static Analysis 2026-12-08 v0.1

Notion: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-L03 — 로컬 DLL 3종 및 Hero Skin Viewer 소스 정적 분석 (2026-12-08 KST)

사용자 첨부 TownRules.dll, winmm.dll, Hero\_Skin\_Viewer\_1\_[5.zip](http://5.zip) 원본 바이트 직접 열람. 파일 해시 재계산, ZIP CRC 검사/목록/내부 소스 읽기, PE32+ 헤더·섹션·Import/Export 파싱, ASCII/UTF16 문자열, 바이너리 전용 2종의 일부 export 진입부 objdump 정적 디스어셈블리 수행. DLL 로딩/실행·게임 실행·소스 빌드·패치·설치/교체·Save 변경·네트워크 연결 없음. 실제 실행 검증 아님. 사용자 제공 원본 DLL/소스 전체, 주소/패치 바이트, 제작자 로컬 절대 경로는 Notion/GitHub에 복제하지 않음. 분석 요약/해시/파일명/함수명만 저장. 권리 미확인.

### A. 표본 지문 및 직접 검증

| 표본 | Bytes | SHA-256 (직접 계산) | L02 대조 |
| --- | --- | --- | --- |
| Hero\_Skin\_Viewer\_1\_[5.zip](http://5.zip) | 128308 | fadc7c6d1a8a25fa9de791725420f0af5eaf92b5d97d5a56820f98ee0ac9bfd1 | 새 ZIP 지문 |
| HeroSkinViewer\_28385\_1\_5.dll | 314368 | 0173d4d6c88ebdc2da058a9080b102b0dfe721893352351760ac62f199559dba | 일치 |
| TownRules.dll | 2178048 | f2754718bcb0f42bc83c15b6a4c4ea054016e0221625992c29bd54e060cb1157 | 일치 |
| winmm.dll | 1126400 | cea1a447640f7a0710b811803dc1dc62badb29a850e8b713cf59c14ff114b503 | 일치 |

DLL 3/3 동일 크기/해시. ZIP 22개 항목(디렉터리 2, 파일 20, source/ 내부 파일 16), CRC 검사 오류 없음. ZIP에는 C 원문 viewer.c, 13개 inc, build.txt, generate\_fx\_[map.py](http://map.py), project.xml, audio load order JSON, DLL, 빈 modfiles.txt 포함. 앞서 로컬 목록의 README/Upstream\_LICENSE/DDModLoader 디렉터리는 이번 ZIP에 없음. 외부 loader 설치물·자체 라이선스 미확보. project.xml은 private/직접 업로드 메타, v1.5, TargetBuild 28385, x64 DDModLoader 요구 및 캐릭터 창 모션/확대를 명시. build.txt는 Zig x86\_64-windows-gnu C 빌드 기술(실제 빌드 금지). 소스 진단 문자열 7개를 DLL에서 모두 발견(시작 버전·확대·던전 확대·대형 간격·시그니처 불일치·CrashFix 예외·모션 라벨). 이 일치는 소스 관련성의 보강 근거이지 재현 빌드/전체 바이너리 동일성 인증 아님.

| PE 항목 | HeroSkinViewer | TownRules | winmm |
| --- | --- | --- | --- |
| 형식 | PE32+ AMD64 DLL | PE32+ AMD64 DLL | PE32+ AMD64 DLL |
| 섹션 수 | 6 | 11 | 11 |
| .text 파일 크기 | 56832 | 1482240 | 660992 |
| .rdata 파일 크기 | 240640 | 640512 | 423424 |
| Import 라이브러리/심볼 수 | 2 / 21 | 19 / 266 | 13 / 209 |
| Export 함수 테이블/이름 수 | 2 / 2 | 27 / 27 | 214 / 213 |
| PE 인증서 디렉터리 | 없음 | 없음 | 없음 |
| Delay Import 디렉터리 | 없음 | 없음 | 없음 |
| 정적 분석 수준 | PE + 원문 소스 + 문자열 대조 | PE + 문자열 + export 진입부 일부 디스어셈블리 | PE + 문자열 + export 진입부 일부 디스어셈블리 |

인증서 디렉터리 없음은 PE 내 임베디드 인증서 부재만 뜻함. 카탈로그 서명/신뢰·악성 여부·실제 로드 확인 아님. PE timestamp는 빌드 날짜 신뢰 근거로 사용하지 않음. 일반 정적 Import에 네트워크 전용 DLL 확인 안 됐으나 동적 API 조회/간접 호출·포함 라이브러리 경로 전수 분석 아님. 안전/네트워크 없음 단정 금지.

### B. Hero Skin Viewer — 소스 기반 G14-05 심화

| 항목 | 소스 근거 | 확인한 기능/한계 |
| --- | --- | --- |
| 캐릭터 창 스탠딩 | source/viewer.c 57\~59,111\~129,153\~187,204\~221 | 배율 OFF 100%, ON 초기 200%, 확대 상태 Ctrl+휠 105\~250% / 5% 단위. 논리 1920x1080 canvas의 추정 몸체 중심; 우클릭 드래그 위치 보정. 인식 불가 행렬은 확대만 하는 fallback. 실제 렌더링 결과 미검증. |
| 던전 영웅별 확대 | source/[raid.inc](http://raid.inc) 1\~20,102\~119,142\~191,298\~374 | 초기 115%, 105\~130% / 3% 단위, 4명 고정 용량. Ctrl+휠 선택 영웅, Ctrl+Shift+휠 파티 전체. 대상 영웅 포인터에 임시 배율 저장, 탐험 포인터 변경 시 설정/휠 초기화, 전체 조정 시 개별 설정 초기화. 지속 ID/영속 프리셋 아님. |
| 렌더링 분리 | source/viewer.c 204\~221, queue\_front; source/[raid.inc](http://raid.inc) 344\~374 | 렌더링 호출에서 행렬 배율/이동, 그리기 후 기존 로컬/스택/게시 행렬 복원. 앞쪽 정렬 키 적용, 렌더 패스 보존 의도. 논리 대형/스킬/이동/입력 불변은 실증 필요. |
| 대형/FX·방어 동작 | source/[raid.inc](http://raid.inc) formation\_offset, raid\_defend\_origin\_shift, raid\_effect\_point, draw\_actor\_effect | 동료 표시 간격, 방어 루트 보정, FX 위치/몸체 배율 및 halo 개별 처리. 실제 FX 누락·클릭·겹침/대형 변화 여부는 별도 시험. |
| 모션/스킨 | source/[motion.inc](http://motion.inc) 205\~240,285\~342,484\~550 | 영웅 포인터+ID 및 atlas 경로 기준 선택, 리소스 재바인딩/텍스처 확인, 미리보기/FX/대상 동작 분리, 반복 주기/재구축·지연 해제. 모션/스킬/효과 별도 매핑 inc 다수. 실제 모든 스킨 지원 아님. |
| 모션 음향 | source/motion\_[audio.inc](http://audio.inc) 14\~31,66\~109; audio/hero\_skin\_[viewer.town](http://viewer.town).load\_order.json | FMOD Studio 동적 함수 조회 및 게임 one-shot 경로 재사용, 마을 그룹 활성/던전 그룹 비활성 확인 후 재생. 마을 추가 bank 로드 목록 21개. 실제 bank 재생/모드 간 충돌/새 슬롯 지원 미검증. |
| 대사/목표 UI | source/raid\_[bark.inc](http://bark.inc), source/raid\_[objective.inc](http://objective.inc), source/motion\_[label.inc](http://label.inc) | 몸체 화면 투영·말풍선 겹침/화면 경계 보정, 목표 텍스트 위치/배경 및 모션 라벨. 선택적 시그니처 확인 실패 시 해당 보정 제외/기본 표시 유지 의도. |
| 활성/안전 | source/viewer.c 191\~203,245\~253,452\~487; source/[verified.inc](http://verified.inc) | 프로세스 attach 시 DllMain에서 초기화·검사·렌더 호출 변경을 시도, 50개 코드 영역 FNV-1a32 비교 및 바이트 확인, 특정 DarkestCrashFix 패치 예외 인식. 모듈 고정, 원복 API/분리 시 해제 경로 확인되지 않음. DLL 파일 위치의 HeroSkinViewer.log 쓰기. 파일 원본 EXE 수정 없음은 소스 설명/관찰된 호출 범위에 한정, 실제 프로세스 메모리 변경 있음. |

Hero의 정적 Import KERNEL32/USER32만 직접 확인, SDL2 이벤트 관찰 및 FMOD Studio는 GetProcAddress 동적 경로. export \_fltused/reloc\_anchor 2개는 데이터 심볼이며 일반 플러그인 SDK의 함수 ABI 증거 아님. 컴파일 원문과 바이너리 7개 진단 문자열 일치하나 소스↔바이너리 전수 동치 미입증. 공개 DDModLoader main E10\~15/20\~30의 SDK ABI와 동일한 API로 해석 금지. 실제 사용자 Darkest.exe 해시 L01 및 Steam BuildID27064903은 확보, 28385 TargetBuild 메타와 일치 여부는 실제 exe 바이트/시그니처 확인 전 UNKNOWN. 게임 exe는 이번 첨부 범위 밖.

### C. winmm.dll — 별도 native shared loader (정적 증거)

| 관찰 | 근거 | 판정 |
| --- | --- | --- |
| 정체/버전 | 내부 진단 문자열 Starting shared loader 0.3.8; 실패 진단 및 NativeMods.log, PE 자체 winmm.dll | 공유 로더 0.3.8이라는 자체 식별 문자열. Windows 일반 winmm 시스템 DLL로 분류 금지. 이전 조사 DDModLoader와 동일 제품/소스 근거 없음. |
| 프록시 역할 | PlaySoundW 등 winmm exports 213개 이름, GetSystemDirectoryW/LoadLibraryExW/GetProcAddress, 일부 multimedia export 진입부 점프 확인 | 프록시/중계 구조 유력. 전체 API 전달 정확성/실제 시스템 DLL 로드 경로 미검증. |
| 확장 ABI | NativeRegisterLifecycle, NativeEmitLifecycle, NativeIsFeatureActive, NativeReportFailure 및 NativeRegisterOverlay/TownOverlay/UtilityOverlay/AutoTorchOverlay 총 8개 사용자 정의 export | 공유 lifecycle·기능 활성화·오버레이·오류 보고 인터페이스 존재. 전체 함수 인자/호출 규약/상태/스레드·SDK 호환 미확인. |
| 플러그인 후보 | TownRulesStart/NativeFailureReason 문자열; Utility/QuirkTransfer/TownRules/AntiquarianParty/AutoTorch/EpicRetreatQuirks/CurioReveal/FarmQuestRows/TrinketAdaptation/FarmLightCycle/SpSkillUtility/SanitariumPlus DLL 명칭 문자열 12개 | 고정 명칭 기반 구성 후보. 문자열만으로 설치·실제 활성/로드 목록 또는 지원 기능 확정 불가. |
| 검사/권한 | Unsupported executable architecture, code contract changed/missing, ambiguous code signature, RTTI 불명 및 초기화 오류; feature mask/Enabled 문자열 | 검사/기능 활성 관리 의도. 전체 기본 OFF/승인·호환성 조건 미확인. |
| 실행 위험 | CreateThread, VirtualProtect/Alloc, SuspendThread/ResumeThread, LoadLibraryExW, WriteFile 및 파일 생성·교체 관련 import | 동적 로딩·스레드/메모리·파일 조작 능력 후보. 호출 가능성과 실제 경로/효과 분리. 설치/실행 승인 없음. |

### D. TownRules.dll — 마을 규칙과 UI 확장 (정적 증거)

| 관찰 | 근거 | 판정 |
| --- | --- | --- |
| 정체/연동 | Starting TownRules 0.4.9 자체 진단 문자열; TownRulesStart/NativeFailureReason export; winmm.dll 및 NativeRegisterTownOverlay 문자열 | winmm 공유 로더와 상호 연동 후보. 일반 PE Import에는 winmm 직접 의존 없음; 런타임 조회 유력, 실제 ABI/로딩 순서 미확인. |
| 영웅 모집 및 가격 | recruit\_costs.json, gold\_by\_resolve\_level, 모집 확인/조건·roster limit, PAID RECRUIT 성공/거절·환불 진단 | 가격/영웅 명부 검증·유료 모집 및 환불 구현 후보. 자원 실제 차감·환불 원자성/재시도 미검증. |
| 영웅 이름 | names.json, Names disabled 및 schema 오류 | 이름 확장/config 후보. 정확한 입력 형식·대상/권리 미확인. |
| 장신구 UI/분류 | TRINKET TABS, 정의/희귀도/보유 수·grid/filter 진단 | 필터·탭 및 오버레이 후보. 인벤토리 쓰기/동작 검증 안 됨. |
| 퀘스트 생성/갱신 | quest candidate, weights, weekly refresh, quest history/keys profile/week/generation 진단 | 후보·주기·캠페인 구분 및 일부 특수 퀘스트 제어 후보. 신규 난이도/등록 증거 아님. |
| 상태/파일 | state/keys\_quests, observed\_week, keys\_draw\_weeks, history load/create/flush/replace 실패 및 profile 검증 문자열, CreateFileW/WriteFile/FlushFileBuffers/MoveFileExW/삭제 관련 import | 별도 퀘스트 history 상태/저장 후보. 실제 경로/형식/원본 Save 직접 쓰기 여부·공동 원자성·오류 회복/재로드 미검증. |
| 렌더/UI 의존성 | Dear ImGui 1.91.9b 문자열, Win32/OpenGL3 백엔드 흔적, USER32/GDI32/OPENGL32/dwmapi/ole32 및 SHELL32 import | 게임 외부 UI 오버레이 라이브러리 후보, 라이선스/실제 SBOM 미확인. ShellExecuteW 등 import는 실제 실행/외부 연결 증거 아님. |
| hook/검사 | READY: 25 hooks installed 진단 문자열, MH\_ERROR\_\* 문자열, 규칙/레이아웃 mismatch | hook·검사 경로 후보. 25는 코드에 포함된 메시지이지 우리 환경에서 설치된 hook 수 아님. MinHook 계열 흔적, 버전/라이선스 확정 불가. |

TownRulesStart/NativeFailureReason, winmm의 NativeRegisterTownOverlay/NativeRegisterLifecycle/NativeIsFeatureActive/PlaySoundW 6개 export 진입부 일부를 objdump로 읽음. 코드·분기/호출 존재를 확인했지만 함수 경계 완전 복원·데이터 흐름/간접 호출·전체 제어 흐름 감사 미수행. 해당 두 DLL의 기능은 정적 문자열·export 기반 후보로 분류하며 실제 지원/구현 동작 단정 금지.

### E. 설계 반영 및 검증 상태

| 기존 참조 | 이번 확보 결과 | 잔여 |
| --- | --- | --- |
| G14-02 | 별도 shared loader/마을 확장 ABI export 직접 확인, Hero C 모듈 직접 확인 | 3자 ABI·패키지 대응/권리/실제 지원 및 전체 구성 미확인 |
| G14-05 / TV14 | 표본·소스 확보. GFX-001/002 표시 배율 제어 소스 근거 및 위치/FX 보정 확인 | 실제 사용자 exe 대상 적합성·표시/클릭·논리 규칙 불변 및 복구 |
| G14-05 / TV15 | 세션 영웅별 배율 및 대상 전환 소스 근거 | 안정적 Source/ID/instance 식별, 범위·프리셋·영속화/충돌 정책 실제 시험 |
| G14-05 / TV16 | 오디오 bank 목록, 모션/FX, 선택적 시그니처·CrashFix 예외 정적 근거 | 두 로드 순서/권리·환경·실제 화면/음향 및 비활성화/회귀 |
| G14-06 / TV09/10/11/12/13 | TownRules의 모집/가격·퀘스트 history/생성 문자열 후보, Hero 임시 상태 | 개별 실제 거래·상태 일관성·동작/복구 및 게임 Save 보호 미입증 |
| TV17 | 신규 난이도 등록 직접 증거 없음 | 기존 BLOCKED\_INPUT 유지; BM 및 신규 난이도 표본 |
| G14-08 | 세 DLL 파일 직접 해시/정적 메모리·파일 조작 경계, 인증서 디렉터리 부재 및 의존성 | 전체 권리·라이선스/SBOM, exe 대응, 완전한 비활성화 및 보호/격리 증거 |
| G14-09 / V6 D06 | 증거 보충 L03, 별도 loader와 Hero/TownRules 역할 구분 | 실제 접근/이벤트 공급·Bridge 권한 미검증, D06/D18 OPEN |

G14-05는 자료 부족 → STATIC\_PARTIAL (표본/소스 확보, 실제 시험 전 차단)로 연구 상태 개선 제안. TV14/16 기존 B 분류는 직접 정적 근거 S로 재분류 제안(제품 검증 통과 아님, TV16 전체 오디오/로드 회귀 증거 부족 유지). v0.5 연구 분류 대비 V5 S11/M5/B1, V6 S3/M11/B0; 총 14/16/1. TV17 핵심 자료 부족 1개 유지. 제품 TV 31/31 NOT\_RUN, 7 게이트 완전 충족 0/7, G14/D06/D18 및 RIGHTS/7위험 OPEN. 별도 정적 증거 L03이며 E01\~39/L01/L02 및 과거 v0.5 본문 보존. 신규 REQ/AC/TV/CR/제품 코드 변경 없음. 현재 확인한 기능은 기존 GFX/SYS/ECO/DUN 연구 범위로 유지. GFX 기본값/범위/임시 포인터 구현을 우리 정식 제품 정책으로 채택하지 않음. 향후 재현 빌드/실행 전 필요한 권리/정확한 upstream LICENSE·README(가능 시), loader 구성/실제 설정 및 안전한 격리 조건. 사용자 실제 Save/원본 4종 RO, 자동 설치/전송/배포 금지.
