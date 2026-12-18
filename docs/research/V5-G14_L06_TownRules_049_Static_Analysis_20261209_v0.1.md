# V5 G14 — L06 TownRules 0.4.9 Static Analysis 2026-12-09 v0.1

Notion: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-L06 — TownRules.dll 0.4.9 내부 구조 심층 분석 (2026-12-09 KST)

G14-SCOPE-01 범위 준수. 사용자 첨부 TownRules.dll 및 winmm.dll 직접 읽기, SHA-256 재계산, objdump PE/섹션/정적 디스어셈블리, ASCII/UTF16 문자열, Python PE .pdata 함수 범위 및 RIP-relative 참조/IAT 호출 상호 대조. 선별 함수의 명령어 및 분기 확인, 전체 디컴파일·간접 호출·게임 객체 레이아웃 전수 복원은 아님. 아래 RVA는 TownRules 표본 내부 근거 위치로 게임 메모리 주소/패치 바이트가 아님. 사용자 파일/소스/제작자 절대 경로를 복제하지 않음. DLL·게임 실행/로딩·설치·변경·외부 연결 없음.

### A. 표본 및 인터페이스

| 항목 | 결과 |
| --- | --- |
| 파일/식별 | TownRules.dll / 내부 시작 진단 TownRules 0.4.9 |
| 크기/SHA-256 | 2178048 bytes / f2754718bcb0f42bc83c15b6a4c4ea054016e0221625992c29bd54e060cb1157, L01\~03 일치 |
| PE | AMD64 PE32+, 11 sections, entry RVA D3550 |
| 예외 처리 | .pdata 3247 RUNTIME\_FUNCTION 엔트리; 전체 함수 개수 의미 아님 |
| 보호 메타 | HIGH\_ENTROPY\_VA, DYNAMIC\_BASE, NX\_COMPAT. Security/LoadConfig/Delay Import directory 없음; 안전·서명 검증 완료 의미 아님 |
| Import | 19 DLL, 266 심볼. USER32, GDI32, OPENGL32, dwmapi, ole32, KERNEL32, SHELL32, CRT API-set 12개 |
| Export | 27개 이름/엔트리: 모드용 2개(TownRulesStart, NativeFailureReason), GCC/unwind 관련 25개 |
| 라이브러리 단서 | MH\_ERROR\_\* 및 Dear ImGui 1.91.9b, Win32/OpenGL3, json.hpp 관련 문자열. 정확한 버전/전체 SBOM/권리 미확인 |

### B. 초기화·Hook·로더 연동

| 연구 ID | 표본 내부 근거 RVA | 정적 관찰 | 제한 |
| --- | --- | --- | --- |
| TR-R01 | 29500, 32490 | TownRulesStart에서 모듈 경로 취득 및 시작 로그, 자체 compatibility 검사. 실패 분기 반환 1; 통과 후 설정 경로 구성. | 실제 host exe 미제공, 빌드 적합성 미검증 |
| TR-R02 | 10780 | binding 검사 반복 37회(시작/끝/stride 대조), 내부 hook 초기화 호출, 25개 descriptor 반복 및 일괄 적용 호출. 실패 시 반환/정리 관련 함수 호출 분기 존재. Start는 hook 단계 실패 시 2 반환. | descriptor별 실제 target의 의미/전체 rollback·실행 검증 미완료. 37 binding 검사 항목과 25 hook은 별도 수량 |
| TR-R03 | 29500, 2F370 | names.json 및 recruit\_costs.json 처리, GetModuleHandleW(winmm.dll)/GetProcAddress(NativeRegisterTownOverlay) 및 callback 등록. 이름 설정/overlay 실패 보고 후 READY 진단 및 0 반환 가능한 경로. | 초기화 성공이 모든 하위 기능 성공을 뜻하지 않음 |
| TR-R04 | 2A090 → 32420 | NativeFailureReason은 내부 문자열 객체의 내용 포인터 반환. | lifetime/호출자 ownership 계약 미확인 |
| TR-R05 | 12F50, 29500, 7460, F590, 2F3D0, 30510 | winmm.dll의 NativeReportFailure를 동적 조회하고 호출하는 분기. 모집/퀘스트/overlay/장신구 오류 등 보고 경로. | 로더의 보고 수락·비활성화/원복은 실행 미검증 |
| TR-R06 | 2F370 → 2F3D0 | Town 전용 overlay callback 등록; 창 입력 함수 SetWindowLongPtrW, 초기화·렌더 실패 진단 및 보고. | UI 자체 렌더링/창 프로시저 원복·detach 미검증 |

L05 로더의 12개 고정 모듈 테이블에 TownRulesStart가 있으며 L06 export와 일치. NativeRegisterTownOverlay 및 NativeReportFailure는 실제 동적 호출 증거. NativeIsFeatureActive/NativeRegisterLifecycle/NativeEmitLifecycle/NativeRegisterOverlay 명칭은 이번 ASCII 문자열 추출에서 확인되지 않음. 해당 API 직접 사용을 단정하지 않으며, 자체 localization marker 조회·분기 경로와 구분. NativeFailureReason은 로더가 조회하는 실패 사유 인터페이스. TownRulesStart 호출은 L05 근거, 실제 실행은 없음.

### C. 기능별 선별 제어 흐름

| 연구 ID | 기능/근거 RVA | 정적 확인 및 해석 |
| --- | --- | --- |
| TR-R07 | 영웅 이름 3A10/4D30 | str\_tr\_hero\_names\_enabled 확인, NAME guid/class/name 로그와 native name 유지 실패 경로. names.json은 Start에서 참조; 실제 이름 목록/형식 원문 미확보. |
| TR-R08 | 클래스 제한 6F40/7460 | str\_tr\_class\_limit\_enabled, roster 접근/클래스 비교, living\_owned 수 및 2와 비교, REJECT class maximum 2 및 roster full/quirk rejection 관련 참조. 정확한 예외 클래스 전체/모집 경로 미확인. |
| TR-R09 | 역마차 가중치 6370 | COACH weights: owned+available offers; reduced\_entries, factor=0.1 및 native weights 유지 진단에 연결되는 함수. 0.1은 해당 로그·구현 후보이며 전체 클래스별 수식/확률 분포 완전 복원 아님. |
| TR-R10 | 유료 모집 가격 109D0/125D0 | recruit\_costs.json 파서의 schema 및 gold\_by\_resolve\_level, 배열 길이 7 검사·값 검증, resolve XP/threshold/library 검사. 실제 가격 파일/값 미확보. |
| TR-R11 | 유료 모집 확인 7460/110E0 | marker, offer identity/confirmation context/drop point/가격 설정 및 overlay 가능 여부 재검사, 오류 진단. UI의 실제 표시·사용자 입력 동작 미검증. |
| TR-R12 | 유료 모집 처리 11B10 | 재진입 flag 검사, 확인 context 호출, 골드로 해석되는 DWORD 값에서 비용 차감 후 잔액 비교·쓰기, native callback 간접 호출, 결과 확인 함수 12260 및 실패 분기에서 같은 값에 비용 더하기. 성공/환불 진단과 일치. native 반환값만으로 성공 판정하지 않음. 예외·중단·재진입·Save 동기화 전 경로 환불 보장 아님. |
| TR-R13 | 행상인 장신구 9D10 | str\_tr\_unique\_wagon\_enabled, 보유 장신구·정의·limit group·candidate vector 관련 검사와 WAGON selected/requested/owned\_types/effective\_limits=1 및 native selector 유지 경로. 정확한 선택 알고리즘/랜덤 분포 미복원. |
| TR-R14 | Workshop 이벤트 B430/B700 | str\_tr\_llex\_workshop\_guarantee\_enabled, guarantee inactive 및 EVENT Workshop selected: occurrence guaranteed; candidate weights unchanged 진단 참조. 게임 마을 이벤트의 발생/선택 관련이며 Steam Workshop 기능 아님. 실제 발생 확률·조건 전수 미확인. |
| TR-R15 | Dollmaid 퀘스트 C450/C7A0 | 후보 구조/가중치 검증 BC90, living\_owned>=2/drawn\_previous\_week 후보 제외, introductory keys withheld/completion untouched 진단, native 후보 유지 분기. 기존 quest candidate 처리 개입 증거이며 신규 난이도 등록 근거 아님. |
| TR-R16 | 장신구 탭 2F850/301D0/30510 | str\_ze\_trinket\_tabs\_enabled, ZE\_TRINKET\_TABS\_V1, 정의/희귀도 layout 검사, recognized/loaded definitions 및 grid/animation transform 오류 보고. 희귀도 분류 문자열과 UI 함수 근거. 모든 탭/모드 희귀도 지원 미검증. |

### D. 캠페인별 퀘스트 기록

| 연구 ID | 근거 RVA | 관찰 |
| --- | --- | --- |
| TR-R17 | CC80/CDD0/D390 | state/keys\_quests 경로 구성, 게임 객체 포인터 및 VirtualQuery 검사, profile 문자 허용 집합(소문자 a-z, 숫자, underscore) 참조, 주차/quest manager/list/plot flag/dungeon 불일치 진단. 시작 메시지는 save profile read from App. 실제 객체 레이아웃 전수·실제 경로 미확인. |
| TR-R18 | D790 | JSON 로드/해석 경로. version/profile/observed\_week/keys\_draw\_weeks 필드, 파일 크기/형식/범위/주차 검사 및 오류 분기. 실제 기록 파일/정확한 전체 schema 미확보. |
| TR-R19 | E220 | 동일 필드 직렬화, CreateFileW/WriteFile 및 기록 byte 수 확인, FlushFileBuffers/CloseHandle, MoveFileExW(플래그 9: replace existing + write through), 실패 시 DeleteFileW 호출 경로. 별도 기록 파일 교체 처리 근거. 게임 Save와 공유 트랜잭션·충돌/크래시 안전 보장 아님. |
| TR-R20 | F6D0/FBF0/F590 | profile/주차 확인 → history load/quest generation 관련 경로 → E220 저장 호출; previous\_week\_draw/drawn/generation finished 및 journal identity mismatch 진단. 오류 시 native behavior 유지 및 NativeReportFailure. 호출 전후 전체 일관성/실제 native fallback 미검증. |

확인된 JSON field 4개는 관측된 데이터 일부이며 실제 기록 구조 전체 확정 아님. history 파일의 교체 절차는 sidecar 쓰기 근거이지 Save 직접 변경이 없다는 증거가 아니다.

### E. 안전성·미확인 사항

- 자체 호환성 검사(32490)는 host 이름, PE, section bounds, architecture, code signature/중복, RTTI, quest native call layout 및 global binding 관련 분기를 가진다. 실제 Darkest.exe 바이트와 지원 profile 대조 불가. Build ID 27064903의 호환성 미확인.
- 25개 hook 설치 루프와 37개 binding 검사 개수는 실제 정적 명령어의 반복 조건으로 확인했다. MH\_ERROR\_\* 명칭과 hook 관리 호출 근거는 있으나 모든 원래 함수/메모리 변경/종료 원복의 검증은 아님.
- TownRules.log 경로 및 로그 함수 29210의 CreateFileW/WriteFile 호출 확인. state/keys\_quests의 JSON 쓰기 직접 확인. 실제 원본 Save 파일 직접 변경 여부, 게임의 정상 저장 경로를 통한 상태 반영, 거래 및 주차 기록의 원자성은 미검증.
- VirtualProtect/FlushInstructionCache, 창 프로시저 변경, 골드 필드 쓰기 등 코드/데이터 변경 경로 확인. import에 ShellExecuteW 존재, 일반 import에 전용 네트워크 DLL 확인 안 됨. 간접 조회/모듈 및 모든 실행 경로 미감사, 악성 여부·외부 통신 없음 단정 금지.
- 27 export에 명시 Stop/Unload 없음. 내부 hook 설치 실패 정리 호출과 FreeLibrary import는 존재하지만 정상 종료 시 전체 callback 해제/게임 함수 원복/파일 일관성은 미확인.
- 원본 2개 DLL hash 일치, 실행하지 않음. L06 STATIC\_DEEP\_REVIEW\_PARTIAL. L05와 연결 관계/경제·퀘스트 상태 연구 증거 보강, TV17 신규 난이도 BLOCKED\_INPUT, G14-05 STATIC\_PARTIAL, TV 31/31 NOT\_RUN, G01\~07 완전 충족 0/7, G14/D06/D18 및 위험/RIGHTS OPEN. 설계·기술 선정·REQ/AC/TV/CR/기준선·제품 코드 변경 없음. 다음 G14-L07: HeroSkinViewer DLL의 로더 연결, DllMain, 게임 코드 검증, 렌더 호출 및 정상 종료/실패 복구 정적 분석(모딩 사례 L04와 분리).
