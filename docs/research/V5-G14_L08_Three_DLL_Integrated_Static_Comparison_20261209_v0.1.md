# V5 G14 — L08 Three DLL Integrated Static Comparison 2026-12-09 v0.1

Notion: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-L08 — 세 DLL 내부 구조 및 엔진 접근 방식 통합 비교 (2026-12-09 KST)

G14-SCOPE-01 준수: DLL 및 엔진 접근 분석의 통합 검수이며 제품 설계·기술 선정·구현 계획이 아니다. 원본 winmm.dll/TownRules.dll/Hero\_Skin\_Viewer\_1\_[5.zip](http://5.zip) 재열람, ZIP CRC 검사, 내부 DLL 추출 읽기, SHA-256 직접 재계산, PE header/Import/Export/.pdata 독립 파싱 및 Hero source/project.xml/build.txt 선택 대조. L05\~07 고정 GitHub 보고서와 Notion 증거 행 12+20+18=50개 전부 고유 ID/본문 일치 확인. 기존 선별 디스어셈블리 결과를 비교 근거로 사용하였으며 이번 작업에서 전수 디컴파일을 새로 수행하지 않았다. DLL 실행·로드·빌드·설치·원본 변경·외부 접속 없음. 원본 DLL/소스/패치 주소·바이트·개인 경로 미복제.

### A. 표본 및 근거

| 표본 | Bytes | 직접 재계산 SHA-256 |
| --- | --- | --- |
| winmm.dll | 1126400 | cea1a447640f7a0710b811803dc1dc62badb29a850e8b713cf59c14ff114b503 |
| TownRules.dll | 2178048 | f2754718bcb0f42bc83c15b6a4c4ea054016e0221625992c29bd54e060cb1157 |
| HeroSkinViewer\_28385\_1\_5.dll | 314368 | 0173d4d6c88ebdc2da058a9080b102b0dfe721893352351760ac62f199559dba |
| Hero\_Skin\_Viewer\_1\_[5.zip](http://5.zip) | 128308 | fadc7c6d1a8a25fa9de791725420f0af5eaf92b5d97d5a56820f98ee0ac9bfd1 |

[ L05 — Shared Loader ](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/204a0fb4d664cb5bb68ef94a21244c3fbba3f68f/docs/research/V5-G14_L05_Shared_Loader_038_Static_Analysis_20261209_v0.1.md) WIN-R01\~12, blob c169b260006f0d47ff0622e8d592b5bda55c3fa7. [ L06 — TownRules ](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/65f2c40f57fd874b60b2a676b6ec94d07eb88a4b/docs/research/V5-G14_L06_TownRules_049_Static_Analysis_20261209_v0.1.md) TR-R01\~20, blob 77176e820060a69030942c5ec8c4036a3c87c03e. [ L07 — HeroSkinViewer ](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/343b4684d6bfc7c825c81aaa26683464b5089d02/docs/research/V5-G14_L07_HeroSkinViewer_15_Engine_Hook_Static_Analysis_20261209_v0.1.md) HSV-E01\~18, blob 106a470907433609ed13e4c2e5bd65cbd92f6f23. 50개는 이전 정적 근거 행이며 독립 실행 테스트가 아니다.

| PE 항목 | Shared Loader 0.3.8 | TownRules 0.4.9 | HeroSkinViewer 1.5 |
| --- | --- | --- | --- |
| Machine/format | AMD64 PE32+ | AMD64 PE32+ | AMD64 PE32+ |
| Section | 11 | 11 | 6 |
| Import DLL/심볼 | 13/209 | 19/266 | 2/21 |
| Export 엔트리/이름 | 214/213 | 27/27 | 2/2 |
| Export 분류 | proxy181(ordinal-only1 포함), Native8, compiler25 | 모드 전용2, compiler25 | 데이터2 |
| .pdata 엔트리 | 1834 | 3247 | 36 |
| 소스 | 미확보 | 미확보 | C 및 inc 확보 |
| 인증서 directory | 없음 | 없음 | 없음 |

PE 수치 직접 재확인; .pdata는 전체 함수 개수 아님. 크기 및 Import 수로 복잡도/안전성/전체 의존성 판단 금지. 임베디드 인증서 없음은 서명·악성 판정 아님.

### B. 통합 비교 16개 관점

| ID | 관점 | Shared Loader | TownRules | HeroSkinViewer | 근거 |
| --- | --- | --- | --- | --- | --- |
| CMP-01 | 역할 | 시스템 API 중계+고정 모듈 로더 | 마을/모집/경제/장신구/퀘스트 확장 | 렌더링/모션/FX/UI 확장 | WIN-R02/08; TR-R07\~16; HSV-E12\~17 |
| CMP-02 | 진입 | attach에서 초기화 worker 생성, proxy resolver는 별도 지연 초기화 | 로더가 TownRulesStart 명시 호출 | DllMain PROCESS\_ATTACH에서 install 직접 호출 | WIN-R01/02/08; TR-R01; HSV-E01/02 |
| CMP-03 | 연동 | 12개 모듈 테이블, Native API8 | Start/FailureReason export, Shared Loader API 동적 조회 | DDModLoader 요구 메타, Shared Loader 배열에 없음; Native Start export 없음 | WIN-R08; TR-R03\~06; HSV-E02 |
| CMP-04 | 엔진 식별 | host명·PE·profile·코드/RTTI 검사 | 자체 host/PE/profile 및 binding 검사 | host memory PE/최소 크기, 바이트7/영역 해시50 | WIN-R04/06; TR-R01/02; HSV-E03/04 |
| CMP-05 | Hook 방식 | SDL\_GL\_SwapWindow hook/공통 callback; MinHook 계열 단서 | 25개 descriptor 생성/일괄 적용; MinHook 계열 단서 | call-site redirection, 자체 trampoline; MinHook 호출 근거 없음 | WIN-R07; TR-R02; HSV-E07\~10 |
| CMP-06 | Hook 수 | SDL swap hook 확인, 전체 수 미확인 | descriptor25, binding37 | 기본25, 선택 포함 최대32 call-site | WIN-R07; TR-R02; HSV-E07 |
| CMP-07 | 활성 조건 | 약500ms 검사, marker/INI/active mask | 자체 localization marker·개별 조건 | 선택 그룹10, 상태·입력·장면 조건 | WIN-R09/11; TR-R07\~16; HSV-E06/12\~17 |
| CMP-08 | 이벤트 | Lifecycle 슬롯1, 일반 overlay8, 전용3 | Town overlay 등록, 오류 보고. Lifecycle 직접 사용 미확인 | SDL 이벤트 watch 및 game call-site | WIN-R10/11; TR-R03/05/06; HSV-E15 |
| CMP-09 | UI | swap 시 콜백 순서 호출 | Win32/OpenGL/ImGui 기반 overlay | 게임 native draw/matrix/clip/queue 직접 변경 | WIN-R07/10; TR-R06/16; HSV-E12/17 |
| CMP-10 | 읽기 | game marker/상태, PE 및 설정 | roster/가격/인벤토리/퀘스트/profile/week | hero/raid/resource/skin/animation/vtable | WIN-R06/09; TR-R07\~18; HSV-E13/14 |
| CMP-11 | 쓰기 | 프로세스 코드/메모리 및 callback 상태 | 코드/골드로 해석되는 필드/규칙 및 UI | 호출 지점/행렬/렌더링 데이터 | WIN-R07/10; TR-R02/12/06; HSV-E09/12/13 |
| CMP-12 | 저장 | NativeMods.log; 별도 gameplay persistence 미확인 | TownRules.log 및 keys\_quests sidecar JSON 교체 | HeroSkinViewer.log, 세션 내 임시 배율; 영속 프리셋 근거 없음 | WIN-R12; TR-R17\~20; HSV-E18; L03/L04 |
| CMP-13 | 초기화 결과 | attach 성공≠worker 성공; detector 실패 후 로딩 진행 분기 | Start 0/1/2 관찰; 설정/overlay 일부 실패 후 0 가능 | install 실패도 DllMain TRUE | WIN-R01/08/11; TR-R01\~03; HSV-E01 |
| CMP-14 | 부분 실패 | 실패 mask/로그/창 보고; proxy 조회 실패 fail-fast | native fallback 및 골드 환불 분기, sidecar 쓰기 검사 | 필수 불일치 중단, 선택 기능 제한, 사전 준비 정리 | WIN-R03/11; TR-R12/19/20; HSV-E04/06/10 |
| CMP-15 | 원복/종료 | unregister/stop export 없음, 전체 정리 미확인 | 실패 정리 호출/FreeLibrary import; 전체 detach 복구 미확인 | module pin, 정상 matrix 복원; detach/stop/원본 call-site 복원 근거 없음 | WIN-R10/11; L05 F; TR-R02; L06 E; HSV-E10/11/13 |
| CMP-16 | 권리/호환성 | 정확한 upstream/지원 profile 미확인 | 원본 설정/라이선스/실제 build 미확인 | TargetBuild28385/소스는 확보, 자체 라이선스 및 실제 DDModLoader 미확인 | L05 F/L06 E/HSV-E02; L03 |

Hook descriptor, call-site, binding 검사 수는 서로 다른 단위. 합산 또는 숫자로 침습성 순위 매김 금지. 정적 코드에 존재하는 실행 경로와 실제 활성/정상 동작은 별개.

### C. 상호 관계 및 확실성

| ID | 관계 | 판정 | 근거/제한 |
| --- | --- | --- | --- |
| LINK-01 | Darkest.exe → 로컬 winmm.dll | proxy 설계 정적 확인, 실제 host 로드 미확인 | L05 proxy exports/resolver, L01 배치. Darkest.exe 바이너리/실제 module list 미확보 |
| LINK-02 | winmm.dll → 시스템 winmm.dll | 직접 정적 호출 근거 | WIN-R02, 시스템 DLL 및 함수 조회; 실제 Windows별 성공 미검증 |
| LINK-03 | Shared Loader → TownRules | 양쪽 근거 일치 | WIN-R08의 TownRulesStart/NativeFailureReason 조회 및 L06의 해당 export2 |
| LINK-04 | TownRules → Shared Loader | 양쪽 근거 일치 | NativeRegisterTownOverlay/NativeReportFailure export와 TR-R03/05의 동적 조회/호출 일치 |
| LINK-05 | Shared Loader → 나머지 11 모듈 | 테이블 등록 확인만 | 실제 DLL·설치·로드·동작 확인 안 됨 |
| LINK-06 | DDModLoader → HeroSkinViewer | 제작자 메타 의존성 | project.xml, 실제 로더 원본/ABI/동작 미확보 |
| LINK-07 | Shared Loader ↔ HeroSkinViewer | 관계 미확인 | L05 12종 고정 배열에 없음, Hero의 Native API 등록 근거 없음. 동적 검색/공존 전체 미검증 |
| LINK-08 | HeroSkinViewer ↔ DarkestCrashFix | 제한적 호환 처리 소스 확인 | HSV-E05의 ActorDot 특정 영역 해시 검사 예외, 현재 설치 및 동작 미확인 |

TownRules와 Shared Loader의 두 방향 연결은 독립 표본에서 일치하는 정적 근거가 있으며 실제 SDK 전체 ABI/호출 규약/수명/오류 처리가 모두 복원된 것은 아니다. Hero가 동일 로더를 사용한다거나 절대 공존 불가라고 단정하지 않는다. 파일이 같은 게임 폴더에 존재한 것만으로 실제 로드 순서/정상 동작을 확정하지 않는다.

### D. 데이터 모딩과 DLL 모딩 비교(사례 분류)

세 표본에서 발견된 기법을 사례로 분류: (1) proxy 기반 모듈 로딩 및 공통 콜백, (2) 설정/게임 marker에 따른 네이티브 규칙 변경, (3) 게임 내 재화/후보 선택 변경 및 별도 상태 기록, (4) call-site 렌더링 변환·native 자산 재생, (5) 기존 게임 데이터와 DLL 기능 결합. DLL이 새로운 기능을 제공하는 정적 근거이며 신규 난이도 등록, 엔진 전체 수정 가능성, 공식 SDK 여부를 입증하지 않는다. L04는 MODDING\_CASE\_REFERENCE로 유지. 제품 설계, 기술 선택, 요구사항 추가 없음.

### E. 공통 위험 및 잔여 자료

| ID | 미해결 항목 | 필요한 근거 | 현재 상태 |
| --- | --- | --- | --- |
| GAP-01 | 정확한 host 호환성 | L01 Darkest.exe SHA-256에 대응하는 권한 있는 실제 exe/정적 profile 증거; Steam Build ID와 game version 분리 | BLOCKED\_INPUT |
| GAP-02 | 실제 DDModLoader 및 로더 공존 | 실제 로더 패키지/버전/해시/설정/권리 및 정적 로드 규칙 | BLOCKED\_INPUT |
| GAP-03 | ABI/종료/복구 | 원본 소스 또는 추가 선별 역분석, callback ownership/동시성/해제 경로 | PARTIAL\_STATIC |
| GAP-04 | 모드 설정/상태 | TownRules 설정·별도 기록 schema 및 샘플(개인/실제 Save 제외), 관련 mod metadata | BLOCKED\_INPUT |
| GAP-05 | 나머지 로더 모듈 | 실제 존재하는 권리 확인 표본에 한해 별도 확보 | OPTIONAL\_INPUT |
| GAP-06 | 권리 및 의존성 | 자체 라이선스/상위 프로젝트/third-party notices 및 SBOM | OPEN |
| GAP-07 | 실제 동작/로드 순서/원복 | 별도 승인된 격리 시험 증거; 현재 수행하지 않음 | NOT\_RUN |
| GAP-08 | 신규 난이도 TV17 | 등록 기능을 입증할 별도 표본·자료 | BLOCKED\_INPUT |

세 DLL 모두 코드/프로세스 상태 변경 경로가 있으므로 순수 읽기 전용 도구로 분류하지 않는다. 실제 원본 Save 직접 쓰기 여부와 게임 정상 저장을 통한 영향 구분 필요. 일반 Import에 전용 네트워크 라이브러리가 보이지 않는다는 사실은 간접 호출/다른 모듈의 외부 통신 부재를 보장하지 않는다. 기능 OFF, 초기화 성공, 파일 교체, 오류 보고, 정상 렌더링 복원은 각각 완전 rollback/트랜잭션/안전성의 증거가 아니다.

### F. 통합 종료 판정

L08 STATIC\_COMPARISON\_COMPLETE (비교 작업에 한정). L05\~07 STATIC\_DEEP\_REVIEW\_PARTIAL 유지; 근거 행 50/50 일치, 표본 DLL 3/3 해시 일치, 비교 관점16/관계8/잔여8. G14-05 STATIC\_PARTIAL, TV17 BLOCKED\_INPUT, 이전 연구 분류 제안 14/16/1 유지, 제품 TV31/31 NOT\_RUN, G01\~07 충족0/7, G14/D06/D18 및 위험/RIGHTS OPEN. E01\~39 및 L01\~07/범위 정정 이력 보존. 다음은 현재 확보 표본의 정적 비교를 종료하고 GAP-01/02/04/06의 필요한 자료를 우선 확보하는 방향을 권고; 신규 분석 번호나 구현 승인 자동 생성 없음. G14의 연구 전체 종료나 기술 검증 완료가 아니다. 기준선·REQ/AC/TV/CR·제품 코드/main 변경 없음.
