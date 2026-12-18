# G14-L09 — Host evidence and material sourcing

Notion: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-L09 — 실행 파일 확보 및 잔여 자료 확보 경로 (2026-12-09 KST)

사용자 첨부 두 파일 직접 읽기 및 기존 Hero Skin Viewer ZIP 소스 재확인. 원본 실행/변경/설치 없음. 제품 설계 제외.

| 자료 | 확인 결과 |
| --- | --- |
| Darkest.exe | 19428352 bytes, SHA-256 f9d914ca1d7d9ad3ff4f151a46e4853e532ce1f5f109f700b0c1381a3f7e0d12. L01 일치, PE AMD64/PE32+ |
| [DDModLoader.zip](http://DDModLoader.zip) | 1044 bytes, SHA-256 82ca73db1ed2348c7a7902161a5907bf31225094acac4a02b4d1707553705502, CRC 정상 |
| ZIP 구성 | Official Releases.url 93 bytes, Upstream\_LICENSE.txt 1065 bytes. 실제 로더 바이너리/소스/버전 없음 |
| 상위 권리 | MIT License, Copyright (c) 2026 InuiDame. 해당 상위 고지 확인이며 Hero/TownRules/Shared Loader 자체 라이선스 또는 전체 SBOM 확정 아님 |
| 배포처 | ZIP 바로가기 [공식 Releases](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/releases). Hero에 대응하는 정확한 버전은 미확인 |

### HeroSkinViewer 필수 호스트 검사 선행 대조

첨부 EXE의 PE section raw-file mapping을 사용하여 source/viewer.c의 필수 byte 비교 7개와 source/[verified.inc](http://verified.inc) motion\_signatures의 FNV-1a32 50개 영역을 직접 재계산. 각 영역 전체 raw-backed 경계 확인, 메모리 내 relocation/기타 패치 미적용 상태의 파일 비교임. SizeOfImage 50073600, 소스 최소 크기 조건 충족. 7/7 byte 비교 일치, 50/50 영역 해시 일치(예외 정규화 불필요). 소스의 필수 정적 조건에 대해 직접 긍정 근거 확보. 실행 중 메모리 상태/선택 기능별 검사/설치·실행·복구 및 다른 DLL profile 호환은 미검증. L08 GAP-01은 HOST\_BINARY\_ACQUIRED / HERO\_REQUIRED\_SIGNATURES\_MATCH\_ON\_DISK, 부분 해소; 실제 검증 통과 아님.

### 잔여 자료 확보 안내

TownRules 원본에서 UTF16 문자열 names.json, recruit\_costs.json, state/keys\_quests, 99\_ZC 확인. [누더기팩 V3 공개 목록](https://kone.gg/s/somisoft/acWjA6XuB7Tg9ZV1dtvkeb?p=25)의 검색 인덱스에 99\_ZC\_HeroRecruitCost (DLL) 표기 확인; 페이지 직접 조회는 실패. 동일 제작물/버전 및 정확한 파일 위치는 미확정. 로컬 mods 하위 파일명과 99\_Z\* 폴더 검색 우선, 설정 JSON만 확보. 실제 캠페인 기록/Save 요청하지 않음.

V5-DUN-004 및 TV17 고정 기준선 a7f92fff58cab4aa1d06dd2661123f4dc49c6f9b 재조회. 목표는 기존 단계 조정과 신규 단계 정의/등록 구분, 기존 형식으로 가능한 경우 V4로 분류. 반드시 DLL일 필요 없음. [The Nightmare](https://steamcommunity.com/workshop/filedetails/?id=953578540) 페이지 삭제 안내 표시, 기존 권한 있는 보유본만 후보. [Exaelus' Arduous Edition](https://steamcommunity.com/sharedfiles/filedetails/?id=1443535842) 제작자 설명 v26.1e, 2/4/6 던전 난이도와 DLC 의존성 표기, 기존 미사용 ID 활성화와 실제 신규 단계 등록 구분 필요. [The Nightmare - Sunward Isles](https://steamcommunity.com/workshop/filedetails/?id=2121246993) 추가 비교 후보, 실제 파일/권리/호환 및 DLL 사용 여부 미검증. 먼저 기존 Workshop/로컬 보유 여부 확인, 없으면 공식 배포처에서 권한 확인 후 원본 자료만 확보. 설치/실행/삭제/교체 금지.

GAP-02 실제 DDModLoader 패키지 여전히 BLOCKED\_INPUT, GAP-04 설정 미확보, GAP-06 권리 OPEN, GAP-08 TV17 자료 후보만 식별. L05\~08 보존, G14-05 STATIC\_PARTIAL, G14/D06/D18 OPEN, TV 31/31 NOT\_RUN, 7게이트 완전 충족 0/7, 기준선/코드/REQ/AC/TV/CR 변경 없음.

### G14-L09 후속 — DDModLoader 대체 표본 확보 (2026-12-11 KST)

사용자 지시 "이 자료로 대체"에 따라 [3837597206.zip](http://3837597206.zip)을 기존 [DDModLoader.zip](http://DDModLoader.zip)(바로가기/상위 라이선스만 포함)의 대체 분석 표본으로 지정. 기존 자료는 출처·라이선스 증거로 유지하며 물리 삭제/덮어쓰기하지 않음. G14-SCOPE-01 적용.

| 항목 | 확인 결과 |
| --- | --- |
| ZIP SHA-256 | 79898d4a8b45d986b75d88fea100010c4cad8f7f92a856c4b094ae11638ade5f |
| ZIP 구성 | 7개 항목(파일6, 폴더1), 압축 해제 크기 합계2988816 bytes, CRC 오류 없음 |
| 설치 파일 | DDModLoader\_Setup.exe, 2813228 bytes |
| 설치 파일 SHA-256 | f6187e628196a1bbc96397777aa94750f5d171581ca5f00dddef4e99544401bb |
| 설치 파일 형식 | PE32 i386 GUI, Inno Setup Setup Data 6.7.0 문자열. 설치 프로그램 아키텍처이며 내부 로더 아키텍처를 의미하지 않음 |
| 모드 메타데이터 | DD Mod Loader, PublishedFileId 3837597206, VersionMajor 1/Minor 0, TargetBuild 0. 실제 게임 빌드 호환성 주장 아님 |
| 공식 배포 대조 | GitHub releases API의 tag 0.24, DDModLoader\_Setup.exe size 2813228/digest sha256 일치. [Release 0.24](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/releases/tag/0.24) |
| 공개 출처 | [Steam Workshop 3837597206](https://steamcommunity.com/sharedfiles/filedetails/?id=3837597206), 제작자 설명의 GitHub 저장소 동일. 조회 페이지 삭제 안내 표시. |

기존 0.26fix3 표본과 구별. GAP-02는 설치 패키지 확보 및 공식 release 지문 일치까지 부분 해소(PACKAGE\_IDENTIFIED), 내부 DLL 추출/해시/ABI/설치 흐름/실제 로더 공존은 미확인. 현재 환경에 Inno Setup 전용 추출 도구가 없어 설치 파일 내부 미추출. 설치 프로그램 실행·설치·빌드·패치·사용자 파일 변경 없음. 공개 0.24 배포본과 파일 일치는 확인했으나 안전성/라이선스 전체/실제 호환성 및 HeroSkinViewer가 0.24를 요구하는지 미검증. TownRules 설정 및 TV17 자료를 대체하는 파일은 아님. GAP-04/08, RIGHTS 및 G14/D06/D18 OPEN, 실제 TV NOT\_RUN 유지. 다음 정적 작업은 설치 패키지 내부 로더 파일을 확보하고 기존 0.26 및 Shared Loader와 구분해 분석하는 것. 원본 바이너리/개인 경로는 Notion/GitHub에 복제하지 않음.

### G14-L09 후속 — 0.24 고정 소스 및 로딩 경로 대조 (2026-12-11 KST)

사용자 요청에 따라 프로젝트 가이드, WORK-AREA-001 W39/W40 및 DA-06 A/공용 원본·산출물 선택 조회, G14 최신 기록과 기존 호환성 연구를 선별 조회. 원본 재요청/중복 저장 금지. L09의 0.24 패키지 지문을 현재 첨부로 재현: [3837597206.zip](http://3837597206.zip) 2423047 B SHA256 79898d4a8b45d986b75d88fea100010c4cad8f7f92a856c4b094ae11638ade5f, CRC 정상, 파일6/폴더1. installer 2813228 B SHA256 f6187e628196a1bbc96397777aa94750f5d171581ca5f00dddef4e99544401bb, PE32 i386 GUI 및 Inno Setup 6.7.0. [공식 0.24 release](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/releases/tag/0.24) 기존 size/digest 일치. modfiles.txt의 5개 경로 및 크기와 실제 ZIP 일치(자기 자신 제외); LOC2 4163 B, XML 196 B, icon 170458 B, project.xml 614 B, modfiles.txt 157 B. 설치 EXE 내부 추출 미실시: innoextract/innounp/7z 등 부재, 외부 패키지 저장소 DNS 실패. 설치 프로그램 및 게임 실행, DLL 로딩, 빌드/패치 없음. 0.24 tag는 commit ea788bfb0ad18a24313b595e1247a95beb77d4d8, recursive tree 661 entries, truncated=false; .iss 파일 확인 안 됨. README의 배포 구성은 설명이며 installer 내부 manifest 실측 아님. 실제 포함 DLL의 해시/PE/버전/설치·백업·제거 스크립트와 source-binary 동치 미확인.

TownRules.dll 및 TownRules(1)/(2).dll 세 사본 모두 2178048 B, SHA256 f2754718bcb0f42bc83c15b6a4c4ea054016e0221625992c29bd54e060cb1157. L06 동일 표본, 신규 버전 아님. 새 소스 분석은 기존 다른 버전과 구별. Darkest.exe 19428352 B SHA256 f9d914ca1d7d9ad3ff4f151a46e4853e532ce1f5f109f700b0c1381a3f7e0d12; objdump -p 직접 재조회에서 dbghelp.dll MiniDumpWriteDump 1개와 WINMM.dll timeBeginPeriod/timeEndPeriod/timeGetTime 3개 확인. DA-06의 다른 host(19357184 B)와 혼동 금지.

| 관점 | 0.24 고정 소스 근거 및 관찰 | 경계 |
| --- | --- | --- |
| Proxy | loader/proxy.def, loader/xmake.lua, loader/dllmain.cpp 62\~95: dbghelp.dll로 배포, MiniDumpWriteDump 한 함수 시스템 DLL 중계, 실패 FALSE | 첨부 installer 내부 실제 DLL 미추출, Windows별 동작 미검증 |
| Attach | loader/dllmain.cpp 400\~425: 로그/설정 초기화, early hook 설치 시도, worker 생성, detach 로그 종료, TRUE 반환 | DllMain 성공과 hook/worker/플러그인 성공 구별 |
| Core | loader/early\_hook.h 63\~145/156\~228: CreateAppSystems 고유 signature/입구 검사, 실패 시 기존 경로 유지; main thread에서 DDCore.dll 및 Boot/After export 호출 | signature를 현재 host에 이번 재계산하지 않음, 실행 안전·완전 복구 미검증 |
| Boot ABI | common/boot\_abi.h: internal version1, Disabled=-1/Dormant=0/Running=1, gameRoot/binDir/함수 정보 | Native SDK ABI와 별도 |
| Legacy | loader/dllmain.cpp 337\~395: worker, Sleep(1500), DD Mod Lib 우선 → local mods → Workshop262060 → extra\_mods.cfg | DD1 게임 공식 모드 load order와 동일하지 않음, 폴더 내부 열거 순서 보장 없음 |
| 설정 | loader/dllmain.cpp 177\~210: cfg path별 1/0, 소문자/구분자 정규화. cfg 없음/미등록 DLL은 true | 후속 b0e1864의 일반 DLL 기본 OFF와 다름. 권한/안전 보장 아님 |
| 제외 | loader/dllmain.cpp 144\~164: 13개 이름 제외, force 성공 basename 중복 억제, DDCore 및 신 프로토콜은 legacy 경로에서 별도 처리 | winmm.dll/TownRules.dll 제외 목록에 없음. 모든 모드 basename 전역 중복 제거 아님 |
| 신규 프로토콜 | common/pe\_exports.h 19\~20/127\~163: DDPlugin\_Query와 DDPlugin\_Load 둘 다 PE export 존재 시 분류, read-only mapping; 실패 false로 legacy 흐름 | 잘못된 PE/접근 실패가 안전 거부와 동일하지 않음 |
| DDCore | core/src/main.cpp 10\~23, core/src/core.cpp 1800\~1962/2031\~2186: 후보 LoadLibraryExW 후 Query, ABI/정보 검사, 의존성 해결, Load; 실패 콜백/hook rollback 경로, crash 후 일부 module 유지 | DllMain은 ABI 검사보다 먼저 실행될 수 있음. arbitrary write 원복/격리 보장 아님 |
| ABI | core/src/logic/abi.cpp 47\~106: 동일 major, plugin minor\<=core minor, 이름 및 deps 최대64 검사. SDK의 Query/Load/Unload 선언 | ADR0018 P7 전 신구 조합 보장 없음; 해당 배포판 바이너리 ABI 미측정 |
| UI/config | README 및 GUI 소스 SaveConfig 경로, DDModLoader.cfg, extra\_mods.cfg, log, gui.ini. README의 내장 6개 DLL: buff\_icon/FmodCrashFix/DarkestCrashFix/DeathBlowCapMod/ProtectionCapMod/MinHook.x64 | README 설명에 한정, DDCore/DDLua 포함 여부 및 실제 payload 목록/설치 상태 미확인 |
| 공존 | host 두 import 확인; Shared Loader는 winmm proxy, DDModLoader는 dbghelp proxy. Hero는 Query/Load 없는 legacy 후보. TownRules/Shared Loader도 legacy scan 후보, TownRulesStart 직접 호출은 이 legacy 흐름에 없음 | actual loader 선택·순서·중복 경로·Hook 충돌/강제 활성 미확인. 동일 폴더 존재≠활성. 설치/실행 권고하지 않음 |

고정 근거: [0.24 tree](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/tree/ea788bfb0ad18a24313b595e1247a95beb77d4d8), loader/dllmain.cpp blob c073ee2a97f9fb638682e5fc8ea6e31ebbd77e50, early\_hook.h 8bfc0f84117bf01df6113cdd831d7195b403c3ec, boot\_abi.h a9a2c06256e0c254289a84ed4e5a3d2a3e73f12e, pe\_exports.h 287a5b42e767550ae3a61f8edeca83a0f9e1784b, discovery.cpp d2ce2097fbd060ad6a36cf372403ad25f8e454d4, core.cpp bae55a66853e00ae707edbfa36b616034b012859, abi.cpp 5e24cee2010574b806156ffb131ddaea0674cf00, README 00d7fcd82388d48b3151006ed5efc816368dbcde, SDK c2bae54951fd6a200b6eb28d997194e2a057d1c7. 후속 비교 [b0e1864 loader/dllmain.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/loader/dllmain.cpp) blob 2d443aa3e8594745196bde39cf65dba34359b232. 기존 MIT 고지 재사용; 전체 SBOM/각 payload 권리 미확인.

GAP-02 PACKAGE\_IDENTIFIED/SOURCE\_STATIC\_PARTIAL, INNER\_PAYLOAD\_BLOCKED\_TOOL. 0.24의 기본 ON은 해당 태그 소스에서 직접 확인한 버전 차이로 기록. 실제 설치본 내부 동일성 및 호환성 미검증. 기존 G14-05 STATIC\_PARTIAL, TV17 BLOCKED\_INPUT, 실제 TV31/31 NOT\_RUN, G01\~07 0/7, G14/D06/D18 및 RIGHTS/위험 OPEN 유지. L04 모딩 사례 보존, 제품 선정/설계/코드/기준선 변경 및 새 작업 ID 없음. DA-06 관련 기존 자산 참조와 WORK-AREA 협업 통보만 갱신; 원본 바이너리 외부 재업로드 없음.

### G14-L09 후속 — 실제 0.24 payload 복원 및 바이너리 분석 (2026-12-11 KST)

기존 DA-06/WORK-AREA-001/G14 기록을 확인. 동일 [3837597206.zip](http://3837597206.zip)의 공식 0.24 installer SHA256 f6187e628196a1bbc96397777aa94750f5d171581ca5f00dddef4e99544401bb 재확인. 기존 INNER\_PAYLOAD\_BLOCKED\_TOOL 해소. 설치·DLL 로드·게임 실행 없이 원본 파일 읽기 및 격리 임시 파일 복원. 기존 도구 부재로 Python stdlib의 lzma/struct/zlib/hashlib와 공식 Inno Setup 6.7.0 형식을 사용. ZIP CRC 정상. 아래 오프셋은 installer 내부 파일 구조 또는 복원 DLL 내부 근거 위치이며 게임 패치 주소가 아니다.

#### 추출·검증 근거

- Inno Setup 6.7.0 setup data marker 0x187cfe, 압축 payload chunk 0xda400, LZMA1 property와 dictionary8MiB 확인. 압축된 chunk 710906 B(5-byte properties 포함), raw 복원 4258142 B, stream SHA256 ad8e05a9bcfa5ccb9c3d5aa8a8bf965e5b253e0b1e80976dcfec96243fd62953. 이 스트림의 실행 파일 부분은 installer의 최적화 변환 상태이므로 개별 파일 원본 해시로 사용하지 않음.
- metadata block header 두 개 CRC32 일치; 압축 block 내부 chunk CRC 7+1=8/8 일치. 압축 해제된 header0 69023 B, file-location header1 1424 B = 89 bytes \*16. 위치/길이/flags/SHA256를 파싱. 파일별 범위 연속, 전체 stream 크기 일치. 파일 이름은 header0의 15개 문자열과 ANSI string 뒤 LocationEntry 필드를 대조하여 0\~15 각각 연결. 11개 PE 파일은 floCallInstructionOptimized 플래그에 따라 64KiB 단위 inverse transform 수행, 나머지5개는 그대로 사용. 모든 원래 파일의 SHA256이 metadata와 16/16 일치. 명령어 복원 이전의 PE carving 해시는 사용하지 않음.
- 포맷 근거: [Inno Setup 6.7.0 Compression.Base](https://github.com/jrsoftware/issrc/blob/is-6_7_0/Projects/Src/Compression.Base.pas) blob c9c5e184478678db96a07782b56b7bcd512d4dcc, [Setup.FileExtractor](https://github.com/jrsoftware/issrc/blob/is-6_7_0/Projects/Src/Setup.FileExtractor.pas) blob 4b05230d11f25acd826ee4de0b36394f57871d53, [Shared.Struct](https://github.com/jrsoftware/issrc/blob/is-6_7_0/Projects/Src/Shared.Struct.pas) blob 71caf63946663ab2da981e353e0016b3fc4675bd, Compiler.CompressionHandler blob 860793ac53b2a18c16e0a2e2cc108848180d32d1. 사용자 원본 전체/추출 바이너리/설명서 전체를 외부에 업로드하지 않음.

| Index | 실제 payload 이름 | Bytes | SHA256 (metadata 일치) | PE Import DLL/심볼; Export |
| --- | --- | --- | --- | --- |
| 00 | DDModLoaderGUI.exe | 104960 | 3e295eec4eb5b505d87954afc0772bfe4da0d4ac459ee3d6519ce86f2b605a6c | 16/107; 0 |
| 01 | DDModLoader.dll | 62976 | b1d7f9b7b7a20f54060ae963b9b27b71b9ea7efa1c600b9dc7e2fc170a02b67d | 10/66; 1 |
| 02 | Built-in Features.txt (중국어 제목 포함) | 38339 | 9bc8a9ac4fae3704d0a55e9e817c54145c9afa09f7317993840eb9cce323a750 | text |
| 03 | buff\_icon.dll | 666112 | d95ac3d461f188844f36b0330745195a3dffb7c4496838bfa5d992d59c6a6d9c | 3/125; 0 |
| 04 | custom\_type\_effects.dll | 672768 | f588d2a63b54fbb334d4e903fa5240ab2a2ae64d53a945e01a2d55dbbd34d06b | 3/126; 0 |
| 05 | DarkestCrashFix.dll | 779776 | 94abf5e305f9d6d18fca07ec75a56f5df1f736890ab79da2db120571afdf411f | 3/122; 0 |
| 06 | dd\_immune.dll | 654848 | 50c7b8ec6c037ff81878e0478c5d223dd07d7d60725e0c2234249e23d4848e0f | 3/127; 0 |
| 07 | DeathBlowCapMod.dll | 17408 | 036d52815360dc56e32829e11df816be170ebc2992c58076d5ec37eed42f1957 | 6/46; 0 |
| 08 | FmodCrashFix.dll | 549376 | 1647f6d4c0dd7c57ac2159c21a8f6b8b9593c6dea8145f0e216ea42add2c217f | 3/120; 0 |
| 09 | MinHook.x64.dll | 16384 | 033e55af8995c3b260e56de73daf99ff4a7ce2fcbe4b3872db2270678d8c6585 | 1/34; 12 |
| 10 | ProtectionCapMod.dll | 17408 | a83fc74dd009684c5e0507fdd548629ed5eb2da7536c818738eeb014d77ac692 | 6/46; 0 |
| 11 | scroll\_wheel.dll | 671744 | 2984c73b509f74c4bf3adf608ae6f535c0b61a3af4e2e7b1e0e81f9445763450 | 3/137; 0 |
| 12 | CustomTypeEffects.cfg | 461 | d557ee6a3a6e0ea20e75e1f40ebb60178136c888e2608ed3d6271819b9e4e219 | text |
| 13 | DeathBlowCap.cfg | 417 | 47cdd751dfaa76fba0d04c9b47dbe230c03dd124232c04263934d7a7aaa5b8a2 | text |
| 14 | ProtectionCap.cfg | 464 | 7ae4813a6a4d265f6a96894f07e2003ea830437ff2b94498750073c148b68eb3 | text |
| 15 | ScrollWheel.cfg | 4701 | 6e0bb1a148612f14e7ce66942eaebe8a3e4b94603ea59d0fa2e1d4edc20f1c7b | text |

11/11 PE AMD64/PE32+, 인증서 directory 없음(안전성/카탈로그 서명 판정 아님), DLL 10개, GUI1, text5. 설치 metadata상 GUI/loader/설명서는 app 위치, 내장9 DLL은 mods/DD Mod Lib, cfg4는 DDModLoader/cfg. 설치 메시지·문자열에서 dbghelp.dll 배치 의도 확인; compiled installer 스크립트 전수 복원 및 실제 설치/백업/제거 미검증.

#### 실제 loader 선별 디스어셈블리

DDModLoader.dll: 6 sections, .pdata 157 entries, export MiniDumpWriteDump 1개, KERNEL32/MSVCP140/SHLWAPI/VCRUNTIME140 계열 및 CRT API-set 5개. objdump 및 직접 PE parsing 대조.

- RVA 1DB9/1E90/1EB0: GetSystemDirectoryW/LoadLibraryW/GetProcAddress 호출, system dbghelp.dll 및 MiniDumpWriteDump 문자열 일치. export RVA1F30.
- RVA 2E80\~3079: 설정 경로 정규화/해시 테이블 조회 및 미등록 분기(3060\~3066)에서 isNew=1 및 AL=1 반환 직접 확인. 3887은 미등록 기본 활성 로그, 38DB는 강제 내장 로딩 로그. 설정 누락 기본 로딩 진단도 존재.
- RVA 3080 이후 재귀 scan, FindFirstFileW/FindNextFileW, 3A05/3A19/3A43의 SetDllDirectoryW/LoadLibraryW/검색 경로 복원 호출. worker 4430 및 4464 Sleep(1500), 48AF/4A17/4D6A/4F9A의 scan 호출, DD Mod Lib/local mods/workshop262060/extra\_mods 문자열 일치.
- RVA 58DF CreateThread의 worker 인수 4430, 성공 시 CloseHandle. DisableThreadLibraryCalls import 존재. 일반 import에 VirtualProtect/VirtualAlloc/WriteProcessMemory/FreeLibrary 없음. 동적 API/모듈 내부 부작용 및 완전한 종료 복구 증거 아님.
- 실제 payload에 DDCore.dll/DDLua.dll 없음. 실제 DDModLoader.dll의 ASCII 및 UTF16LE에서 DDCore, DDPlugin\_Query, CreateAppSystems 명칭 발견되지 않음. 0.24 고정 tag ea788bfb의 early hook/SDK 소스와 실제 배포 바이너리 차이 확인. tag 소스에 존재하는 DDCore 부팅 기능을 이 패키지의 실행 능력으로 상속 금지. 해당 코드의 정확한 빌드 commit 및 소스 전체 동치 미확인. 실제 loader는 관측 범위에서 legacy proxy/scan 방식이며 신규 프로토콜의 구현 근거 미발견(전체 간접 호출 감사 아님). 기존 0.24 소스 분석은 별도 source snapshot으로 유지하고 실제 배포본 판정은 본 절이 우선.
- MinHook.x64.dll 12개 MH\_ export(Initialize/Uninitialize, CreateHook/CreateHookApi/CreateHookApiEx, Enable/Disable/Remove, QueueEnable/QueueDisable/ApplyQueued, StatusToString). 다른 내장8 DLL은 export 없음. 따라서 DLL 단위 export만으로 기능 없음 판단 금지. 각 내장 DLL의 실제 hook 대상/상태 변경/호환성 및 정확한 라이브러리 버전 별도 미검증.

#### 모딩 사례 및 설정 관측

복원된 제작자 설명서는 2026-11-17 개정 표기. buff\_icon 필드와 overlay asset 및 자체 source 우선순위/extra dir 제외 규칙; custom\_type\_effects 스킬 유형 트리거와 blocked\_types; dd\_immune의 kill/control/capture 면역 기능; 죽음 저항/보호 상한 설명을 포함. 실제 CFG 기본값: blocked\_types = teleport, melee, ranged, move; DeathBlowCap cap=0.87; ProtectionCap cap=0.80; ScrollWheel enabled/provision/raid\_inventory=1, guild 설정은 주석상 폐기/미지원, patch\_native\_step=0. 설명서/설정은 모드 제작 규격 사례이며 엔진 실효 동작/제품 요구사항 채택 증거 아님. 8개 기능 DLL과 MinHook 별도 심층 분석 후보.

#### 상태

GAP-02 INNER\_PAYLOAD\_EXTRACTED\_HASH\_VERIFIED / LEGACY\_BINARY\_STATIC\_PARTIAL. 패키지 추출 단계 종료, 실제 배포본과 tag 소스 차이 등록. 전체 설치 스크립트/기능 DLL별 제어 흐름/실제 호환성·공존·권리/SBOM·실행/복구 미완. G14-05 STATIC\_PARTIAL, TV17 BLOCKED\_INPUT, TV31/31 NOT\_RUN, G01\~07 0/7 및 G14/D06/D18/RIGHTS OPEN 유지. 제품 설계/REQ/AC/TV/코드/main 변경 없음. 원본과 추출 파일은 외부에 재업로드하지 않으며 기존 첨부와 재현 가능한 추출 근거를 재사용.

### G14-L09 후속 — 내장 custom\_type\_effects.dll 심층 정적 분석 (2026-12-11 KST)

G14-SCOPE-01 준수. 제품 설계/기술 선정이 아닌 DLL 및 모딩 사례 연구. 프로젝트 가이드, W39/W40, DA-06 현행 7b46d5d 근거 확인. 현재 원본 ZIP의 installer SHA256 f6187e628196a1bbc96397777aa94750f5d171581ca5f00dddef4e99544401bb 재확인. 기존 Inno 6.7.0 방식으로 임시 작업 공간에서 payload 재복원(메타데이터 2개 header CRC, 내부 CRC8/8, 16/16 SHA 일치). 원본 실행/게임 실행/로딩/설치/변경 없음. 소스 미확보. objdump 명령어, PE .pdata 및 문자열 RIP 참조를 직접 비교. 아래 위치는 분석 DLL 자체의 상대 오프셋이며 게임의 패치 주소 아님.

| 표본 | Bytes | 재계산 SHA256 |
| --- | --- | --- |
| custom\_type\_effects.dll | 672768 | f588d2a63b54fbb334d4e903fa5240ab2a2ae64d53a945e01a2d55dbbd34d06b |
| CustomTypeEffects.cfg | 461 | d557ee6a3a6e0ea20e75e1f40ebb60178136c888e2608ed3d6271819b9e4e219 |
| Built-in Features.txt | 38339 | 9bc8a9ac4fae3704d0a55e9e817c54145c9afa09f7317993840eb9cce323a750 |

AMD64 PE32+, 7 sections, entry RVA49690, .pdata 1909 entries(전체 함수 수 아님), Import3/126, Export0, TLS 및 LoadConfig 존재, PE certificate directory 없음. USER32, VERSION, KERNEL32. DKUtil hook/Trampoline/DetourHook, spdlog, nlohmann json 3.12.0 관련 문자열 확인(전체 SBOM/권리 미확정). MinHook.x64.dll 직접 Import 없음. 자체 DKUtil 방식의 hook 근거와 구분.

#### 제작자 규격 및 실제 CFG (설명서 244\~420행)

- 원본 스킬 melee/ranged 추가 효과 조건을 사용자 정의 .type까지 확장한다는 제작자 설명. .effects.darkest 정의를 기존 게임에서 조회. 두 suffix \_type\_additional\_effect\_ids / \_type\_additional\_effects 모두 buff와 trinket에서 허용, buffs/entries 배열의 문자열 id 필요. type 대소문자 및 앞뒤 공백 정규화, effect name은 대소문자 구분. 값 단일 문자열 또는 배열, 같은 필드 내부 중복 효과 제거. 여러 장비/버프 간 또는 원래 목록과의 전역 중복 제거를 의미하지 않음.
- 시작 시 1회 JSON scan, 주석 허용/후행 쉼표 불허라는 설명. base/dlc/local/workshop 대상, extra\_mods.cfg의 추가 경로 제외. 같은 ID+type의 우선순위 local > Workshop > base, 다른 type 누적이라는 설명. DLC/동일 출처 내 동률 및 정확 파일 순서 미검증. 공식 게임 활성 모드 순서와 동일하다고 단정하지 않음.
- 실제 CFG의 blocked\_types=teleport, melee, ranged, move. 설명서상 # 및 // 주석, 반복 키 병합, 명시적 빈 값은 차단 없음, 기본값/누락 처리 및 전체 설치 단위 공통 적용. 변경 후 재시작. 차단 해제/설치/실행은 하지 않음.
- 제작자 설명상 기존 hit/miss/crit/queue 처리 유지, 공격/아군 스킬 등 같은 수집 함수 경로 대상, 활성 buff 및 착용 trinket별 처리. 실제 모든 게임 경로/두 슬롯/전투 결과에 대한 검증은 아님.

#### 내부 기능별 직접 근거

| 관점 | DLL 내부 RVA / 정적 근거 | 관찰 및 제한 |
| --- | --- | --- |
| 초기화 | 2A730\~2A8C1 | reason==PROCESS\_ATTACH 분기, DisableThreadLibraryCalls 호출, 로그 초기화 관련 코드 뒤 Rules::Load(38570), Hooks::Install(19EB0) 순서 호출. 명시 detach hook 제거 경로 확인되지 않음. |
| 규칙 로딩 | 38570\~38957 | 내부 컨테이너 준비, LoadConfig(38960), CollectRoots(376C0), 루트 반복 ScanDirectory(3B850), 요약 로그. 재시작 없이 reload하는 기능은 확인 안 됨. |
| 루트·탐색 | 376C0\~381DA; 3B850\~3BD62 | shared/buffs/trinkets, steamapps/workshop/content/262060, mods 문자열 직접 참조, steamapps 실패 시 Workshop 제외 진단, recursive\_directory\_iterator 및 .entries.trinkets.json 검사. 설명서 우선순위는 별도; 전체 DLC·파일 순서/활성 모드 여부 전수 미복원. |
| CFG | 38960\~39A9C | blocked\_types 키, 기본값/override 구분, 없는 '=' 및 unknown key 경고, 열기 실패 기본값 로그. 기본 cfg 작성 함수/파일 실패 문자열도 존재. 실제 파일 생성/설치 유지/삭제 미시험. |
| JSON 파싱 | 39C30\~3AD3C | JSON parse failed, entries 및 <i>type\_additional</i> 참조, 차단 type 경고 및 Register(3AD40) 호출. suffix 2개 문자열 직접 확인. 모든 문법/동률 규칙 전수 확인 아님. |
| 규칙 등록 | 3AD40\~3B84C | 문자열 아닌 effect id, 값 형식 오류, \[RULE\] 및 effect별 로그 참조. 문서의 단일/배열과 중복 제거는 제작자 규격이며 전역 중복 제거 증거 아님. |
| 호환성 | 19EB0\~1A920 | game section 검색·바이트 비교, Collect/EffectLookup/VectorPush/BuffActive 관련 네 포인터 null 검사 및 Layout 조건 검사, 실패 시 hook NOT installed 진단 분기. 현재 Darkest.exe로 각 signature 재대조 안 함. |
| hook 설치 | 1A23F\~1A2FF | callback 19E60을 전달하여 DKUtil AddDetourHook 관련 함수 호출, 원래 함수 포인터 보존. 실행 설치/충돌/원복 미검증. |
| 기존 처리 유지 | 19E60\~19EAA | 원래 함수 간접 호출을 먼저 수행, 반환값 저장, 추가 처리 194B0 호출 후 원래 반환값 반환. 기존 엔진의 효과 수집 결과에 추가하는 직접 근거. |
| 스킬 조건 | 194B0\~195BD | 규칙 없음/필수 포인터 null 검사, 최대 64-byte type 읽기, 정규화 함수 39B40, 차단/대상 규칙 검사 후 처리. 객체 전체 접근 안전 보장 아님. |
| 버프 | 195BD\~1966C; 381F0 | 버프 후보 컨테이너 순회, 32-bit 식별자+type 규칙 조회, 기존 BuffActive 함수로 해석되는 간접 호출 true일 때만 AppendIds(19750) 호출. 실제 게임 객체 layout/모든 buff 조건 미검증. |
| 장신구 | 1966C\~196EA; 382D0 | 별도 컨테이너 순회, 양수 상태 필드 검사, 32-bit 식별자+type 규칙 조회, AppendIds 호출. 정확 슬롯 수/실제 장비 판정은 문서와 대조한 해석. |
| 효과 추가 | 19750\~19864 | effect name 전달, EffectLookup 간접 호출, null이면 Undefined additional effect 로그 및 다음 항목, 성공 시 기존 vector에 포인터 추가(공간 있으면 직접 쓰기, 없으면 VectorPush 간접 호출). native 적용 타이밍/실제 결과 미검증. |

원래 함수 선행 호출, native 활성 검사, 효과 이름 조회 및 기존 벡터 추가는 실제 명령어 근거. 일반 Import에 VirtualAlloc/Protect/Query 및 WriteFile 존재, DKUtil 로그/메모리 쓰기 관련 함수 단서. 프로세스 코드 변경과 효과 목록 쓰기 때문에 읽기 전용 DLL 아님. Save 직접 쓰기/외부 통신/정상 종료 전체 해제·예외 복구 및 모든 간접 호출 미감사. 제작자 설명서의 정상 동작·무파일 변경 주장을 실제 시험 결과로 사용하지 않음.

현재 판정: custom\_type\_effects STATIC\_DEEP\_REVIEW\_PARTIAL (내장8 기능 DLL 중 첫 표본, MinHook 별도). 실제 host 코드 시그니처 대조 및 게임 동작/권리 미검증, 신규 난이도 등록 증거 아님. 기존 TV31/31 NOT\_RUN, G01\~07 0/7, G14/D06/D18/RIGHTS OPEN. 제품 채택 NONE, REQ/AC/TV/CR/제품 코드 변경 없음. 원본 바이너리/설명서 전체/개인 경로/게임 패치 정보 외부 복제 없음. 다음 내장 DLL dd\_immune.dll.

### G14-L09 후속 — 내장 dd\_immune.dll 심층 정적 분석 (2026-12-11 KST)

G14-SCOPE-01 범위: DLL 자체/게임 엔진 접근과 모딩 사례, 제품 설계 제외. 기존 복원본 직접 재열람, ZIP SHA256 79898d4a8b45d986b75d88fea100010c4cad8f7f92a856c4b094ae11638ade5f, 이전 복원 payload와 Inno file-location metadata 16/16 SHA 일치 재확인. 재추출/재설치 불필요. dd\_immune.dll 654848 B SHA256 50c7b8ec6c037ff81878e0478c5d223dd07d7d60725e0c2234249e23d4848e0f, Built-in Features.txt 38339 B SHA256 9bc8a9ac4fae3704d0a55e9e817c54145c9afa09f7317993840eb9cce323a750. 원본 C++ 미확보. objdump -p/-h/-d, PE .pdata와 RIP-relative 문자열 참조, 선별 명령어 대조. 모든 RVA는 분석 DLL 내부 근거 위치이며 게임 patch 주소/patch bytes가 아님. 설치/실행/DLL 로드/수정 없음.

PE AMD64/PE32+, 7 sections, entry RVA45B10, .pdata1850 entries(전체 함수 수 아님), imports USER32/VERSION/KERNEL32 3/127, exports0, TLS/LoadConfig 존재, Security directory 없음. DKUtil 및 nlohmann JSON 3.12.0 문자열; MinHook 직접 import 없음. 실제 hook은 아래 확인한 call-site 경로. 전체 라이선스/SBOM/안전성은 미확인.

#### 제작자 규격 — 설명서 431\~575행

세 독립 모듈 kill=1, control=2, capture=4, 클래스와 버프 mask OR. info.darkest의 top-level immune: 또는 이전 // DD\_IMMUNE: 주석, 앞뒤 공백/대소문자 처리, 쉼표/공백 구분, .kill true/false/1/0 및 bare token. 같은 파일의 후행 명시 false로 이전 비트 해제. 영웅/몬스터 클래스 폴더명에서 bare name, hero\_class\_name\_, str\_monstername\_ 세 이름 후보. buffs.json immune\_kill/control/capture boolean(기본 false). shared/buffs/trinkets/DLC/local/Workshop scan 및 문서상 동일 buff ID 우선순위 local>Workshop>base, 명시 false도 상위 규칙으로 덮어쓸 수 있음. 클래스 파일 간 충돌 순서 및 DLC 상대 순서 전수 미복원. 시작 시 읽고 재시작 필요. 별도 dd\_immune cfg는 16개 payload에 없음. 별도 독립 trinket entry 면역 필드는 문서에 없음(장신구가 제공하는 buff에 의한 면역과 구분).

제작자 설명: kill은 .kill/.kill\_enemy\_types, control은 .control만 차단하고 .uncontrol 및 stun/daze/immobilize 관련 독립 필드 유지, capture는 .capture와 .capture\_remove\_from\_party 같이 차단. 일반 피해/AI 타겟/기존 효과의 기타 필드 유지 의도. 최종 보스의 반복 즉사 시도/전투 교착 가능성 및 riposte/reflect 활용은 제작자 모딩 사례이며 이번 실제 시험 결과 아님. 설명서의 실게임 검수 완료 표기는 제작자 주장, 우리 TV 통과 아님.

#### 실제 함수 근거

| 관점 | DLL 내부 RVA | 관찰 / 제한 |
| --- | --- | --- |
| 초기화 | 28D90\~28FAA | PROCESS\_ATTACH 분기, 로그 준비, Rules::Load(36360) → Hooks::Install(18A30), ready/armed 요약 호출. 명시 detach의 전체 hook 복구 미확인. |
| 규칙 로딩 | 36360\~36806, 351D0\~35A63 | 컨테이너 초기화, CollectRoots 및 ScanBuffs/ScanInfo 관련 호출, Workshop 경로 발견 실패 시 진단, 규칙 수/없음 로그. 전체 루트 우선순위·동률 전수 복원 아님. |
| 클래스 파서 | 382F0\~38B27, 38B30\~391B9 | INFO-RULE 및 immune:/dd\_immune: 참조, bool 누락·unknown token 경고 분기. 등록 이름 규격은 설명서와 문자열 참조. 모든 파일명/충돌/명시 false 구현 전수 검증 아님. |
| 버프 파서 | 36FF0\~382E8, 36AF0\~36FE4 | BUFF-RULE, immune\_kill/control/capture 문자열 및 1/2/4 비트, 비Boolean 경고, true 조건에서 OR 직접 확인. 전체 override 규칙은 문서 수준. |
| 활성 버프 제한 | 3799C/379FB, 366E5\~3674B, 39430\~39496 | immune\_require\_active 읽기 및 rule-gated mode NOT enforced in v1 경고 직접 확인. 런타임은 actor buff container를 0x418 stride로 순회하며 최대128개 32-bit 값 수집, native buff 조건 호출 없음. buff가 존재함과 게임 실제 규칙 활성 상태는 다름. |
| 클래스 런타임 식별 | 394A0\~3951C, 368C0\~36AE0 | vtable slot 호출, 클래스 구조 내 두 ID 후보 읽기, 하나라도 읽기 성공 처리. 클래스 식별 실패는 진단 및 buff 결과 유지 경로. 실제 객체 구조/모든 몬스터 호환 미확인. |
| 최종 mask | 368C0\~36AE0 | buff ID lookup의 비트 OR 누적, 클래스 후보 lookup 결과와 OR 합산 후 byte 반환. 128개 상한 이후 규칙 및 해시 충돌 영향 미시험. 클래스 false가 buff true를 취소하지 않는 OR 구조. |
| 대상 선택 | 39220\~3922F, 17F7F\~17F95 | effect 내부 flag에 따라 두 전달 객체 중 하나 선택 → mask 조회. swap flag 진단과 대응; 정확한 모든 스킬 대상 의미/실제 ABI 미검증. |
| 복사본 사용 | 17F6B\~18005, 35A70\~35AB3 | null 또는 mask0이면 원 effect 전달, mask nonzero이면 0x618 B(1560B)를 stack-local 복사, 복사본에만 필드 처리, 원래 함수에 선택 포인터 전달. 복사된 pointer 멤버의 수명/alias 및 원래 함수의 포인터 보존 여부 미확인. |
| 효과 차단 | 34C80\~34CB2 | bit1: kill 값 zero 및 관련 범위 end를 begin으로 변경하는 형태, bit2: control DWORD zero, bit4: capture+remove DWORD 두 개를 함께 zero. 필드 의미는 제작자 문서와 대조한 해석. uncontrol 위치 직접 쓰기 없음. 전체 효과 보존/원본 native side effect는 미검증. |
| 원래 함수 호출 | 180054\~1800CB | 원래 함수 포인터 nonnull 확인, 기존 인자와 원본/복사본 effect 포인터 전달. 13개 인자 전달 모양 및 제작자 ABI 진단 존재, 실제 게임 C++ ABI 완전 일치 독립 입증 아님. |
| 호환성 검사 | 18A30\~18B25, 18BDC\~195B2 | 규칙 없음이면 설치하지 않음, host base 검사, call-site opcode/target/.text 고유 일치 및 prologue, buff layout 검증 분기. V3 informational, V4/V5는 소스 signature/static\_assert 기반이라는 로그, V7 런타임 SEH 확인 표기. V0\~V8 전체가 실측 검증이라는 해석 금지. 현재 host byte 재대조 미실시. |
| call-site 변경 | 1908E, 19238\~194AA | detour 범위/relay 확보 분기, VirtualProtect 및 호출 경로 변경, 보호 복원/캐시 flush 호출 경로. HeroSkinViewer와 유사 call-site 방식, 실제 설치/복구 및 모든 실패의 처리 미검증. |
| 오류·로그 | 18000A\~180054, 18100\~18323, 18330\~183E2 | 면역 처리 예외에서 원본 효과 선택 후 원래 함수로 전달하는 경로와 예외/diagnostic 로그. 정상 함수 실행 자체의 예외 안전·원복 보장 아님. 로그의 최대16회 제한/공유 진단 카운터 관찰. |

정적 불일치/주의: 설치 진단의 V6 문자열은 Buff+0xA4를 언급하나 실제 ID 수집 루프 3946D는 entry+0xAC 읽기. 이 차이가 필드 기준점/구조체 배치/문자열의 오래된 값 중 무엇인지는 미확인; 게임 객체 layout 확정에 사용 금지. 실제 rule-gated 활성 검사 미적용은 문서 및 바이너리 양쪽 근거가 있으므로 custom\_type\_effects의 native BuffActive 호출과 분리. 실제 원본 effect 전체 덮어쓰기 대신 stack-local 복사 전달이 관측되나 shallow copy와 native 호출/동시성/exception 및 원본 코드 복구는 검증하지 않음. 프로세스 코드 변경 경로 때문에 읽기 전용 DLL 아님. Save 직접 변경/외부 통신 전체 감사 아님.

현재 판정: STATIC\_DEEP\_REVIEW\_PARTIAL, 내장8 기능 DLL 중 2개 선별 분석, MinHook 별도. 제품 채택 NONE, REQ/AC/TV/CR/코드/main 불변, TV17 BLOCKED\_INPUT, TV31/31 NOT\_RUN, G01\~07 0/7, G14/D06/D18/RIGHTS OPEN. 다음 buff\_icon.dll. 기존 원본 및 권리 정책 유지; 바이너리/설명서 전체/개인 경로/패치 정보 외부 복제 없음.

### G14-L09 후속 — 내장 buff\_icon.dll 심층 정적 분석 (2026-12-11 KST)

G14-SCOPE-01 범위, DLL 내부/모딩 사례만 연구. 기존 복원 파일 직접 재열람 및 Inno 6.7.0 file-location metadata의 16개 SHA256 전부 재대조 일치. 신규 설치/재추출/실행/로드 없음. buff\_icon.dll 666112 B SHA256 d95ac3d461f188844f36b0330745195a3dffb7c4496838bfa5d992d59c6a6d9c; Built-in Features.txt 38339 B SHA256 9bc8a9ac4fae3704d0a55e9e817c54145c9afa09f7317993840eb9cce323a750(기존 검증 기록 참조). PE AMD64/PE32+, section7, entry RVA48510, .pdata1876 entries(전체 함수 수 아님), USER32/VERSION/KERNEL32 import3/125, export0, TLS/LoadConfig 존재, 인증서 directory 없음. 소스 미확보, objdump -p/-d 및 PE .pdata/RIP 문자열 참조 대조. DKUtil DetourHook/Trampoline 및 nlohmann JSON 3.12.0 단서, MinHook 직접 import 없음. 모든 RVA는 분석 표본 내부 위치, 게임 patch 주소/바이트 아님. 정확 라이선스/SBOM 미확인.

#### 제작자 규격(설명서 14\~166행)

- buffs 배열의 문자열 id 및 문자열 buff\_icon, 빈 문자열은 미설정. shared/buffs/\*\*/\*.buffs.json을 시작 시 1회 읽으며 JSON 주석 허용, 후행 쉼표 불허. Base/Local/Workshop 탐색, Extra Mods 제외. 문서상 동일 id의 아이콘 지정 우선순위 Local > Workshop > Base. DLC 및 동률 순서 전체 미확인.
- overlays의 PNG; 원본 tray 24x24. basename은 tray\_ 접두사 우선, 다음 원래 이름, .png 생략 가능, 대소문자 무시. subfolder는 자동 tray\_ 접두사 없음. 이미지 검색 순서는 정의 mod → 다른 Local → Workshop → Base. 같은 파일에 매핑된 여러 buff는 한 아이콘. 규칙 우선순위와 이미지 찾기 우선순위 구분. 실제 활성 게임 모드 순서와 같다는 근거 없음.
- custom icon으로 기존 그룹에서 분리, 미설정 buff는 원래 icon 유지. tooltip은 기존 그룹의 원래 문구에 해당 아이콘 buff만 집계, 사용자 정의 tooltip 문자열 미지원. 같은 파일이 buff/debuff에 함께 쓰이면 tooltip 한 종류만 표시. 원래 tray에 표시 가능한 buff만 대상; DOT amount>0 조건. 일반 buff/debuff, poison/bleed/burn/stress/shift/heal DOT, never-again, resolve XP, town events, death's door effects, riposte, combat modifiers를 문서상 지원. 별도 상태 아이콘(affliction, virtue, mark, death's door 자체, guard, stealth 등) 및 JSON id 없는 임시 buff 미지원. death's door 효과와 상태 자체를 구별.
- 제작자 로그 경로 DDModLoader/log/buff\_icon.log, MAP/누락 PNG/JSON parse/hook 성공·불일치/overlay 추가 count 로그. Steam/offline 64bit 지원은 제작자 주장으로 기록. 현재 host 및 실제 화면 시험 아님. 별도 buff\_icon cfg는 기존 payload 목록에 없음.

#### 실제 함수 흐름 및 근거

| 관점 | DLL 내부 위치 | 관찰 및 제한 |
| --- | --- | --- |
| 초기화 | 444D0\~4465B | PROCESS\_ATTACH 분기, 로그 관련 초기화 후 BuffIcons::Load(23BA0) 및 Hooks::Install(3F590) 순차 호출, TRUE 반환. 명시 detach 처리 없음(전체 CRT 종료 미감사). |
| 루트 수집 | 22010\~22392, 223E0\~22C71 | AddChildDirectories/스캔 로그, steamapps/workshop/content/262060 경로 조합, steamapps 실패 경고. 문서상 Local/Workshop/Base. 전체 root 순서, 활성 모드 여부 및 DLC 완전 검증 아님. |
| 이미지 색인 | 22F80\~23B96 | overlays 문자열 및 IndexOverlays 예외 로그, 이미지 색인 구성. 전체 확장자/경로 동률 처리 미복원. |
| 버프 파싱 | 23DE0\~24C7C, 25D40\~262EB | ParseBuffFile, buffs 배열, shared/buffs 경로, JSON parse failed 문자열 참조. 실제 JSON 문법 전체와 우선순위는 설명서 근거. |
| 경로 해석 | 25320\~25D3C, 24C80\~25319 | tray\_/overlays 참조, Register가 경로 해석 함수 호출, 빈 문자열 건너뜀, 실패 시 Custom icon not found 로그. 접두사/대소문자/동률의 전 경로 검증 아님. |
| 매핑 | 24C80\~25319, 22C80\~22DF2 | buff\_icon: 및 MAP 로그, 32bit key별 두 hash lookup, 공통 40-byte icon record 반환. 원래 buff ID와 icon ID lookup 분리 해석, ID 생성/충돌/정규화 전수 확인 아님. |
| 시작 로드 순서 | 23BA0\~23D32 | 루트 생성 → IndexOverlays → 루트 배열 역순 ScanBuffFiles → 임시 컨테이너 정리 → buff/icon 수 로그. Local>Workshop>Base 우선순위는 문서 기준이며 이 역순 자체가 모든 충돌 동작 증명은 아님. |
| 호환성 | 3F590\~3FE5B, 400A0\~40675 | 코드 패턴 비교, 포인터 및 layout 검사, CreateOverlay/IsIconActive/ShowTooltip/PlayIconPulse/QueryBuffs/CreateImage/IsListedInGroup/ReallocCallSite/Layout 9개 진단 항목. 실패 시 hook 설치 전 분기 및 오류 로그. 고유성/현재 host 바이트 및 layout 전수 미검증. |
| Hook 설치 | 3FEB8\~4006F | 5개 detour 생성 및 활성 호출(4개 5-byte, 1개 7-byte template 근거), 각 원래 함수 포인터 저장. CreateOverlay/IsIconActive/ShowTooltip/PlayIconPulse/QueryBuffs 명칭은 설치 로그와 제어 흐름 대조. 9개 검사 항목과 5개 detour 구분. 실제 설치/전체 성공 보장 아님. |
| Overlay 등록 | 3EEB0\~3EEDB, 3E4F0\~3E6E7 | 원래 CreateOverlay 선행 호출 및 반환값 유지, AddCustomIcons 호출. 기존 icon vector의 용량 검사·native 재할당 함수 호출, 24-byte entry 추가, icon 식별자 및 경로로 native 이미지 생성 간접 호출. 픽셀 자체 디코딩/화면 출력은 미검증. |
| 활성/분리 | 3EEE0\~3F13F, 3E730\~3E8FB | 원래 IsIconActive 경로, custom index 범위 검사, icon ID→record 조회, buff id→icon 매핑 비교, 조건별 원래 조회 및 group 검사. 기존 group과 custom group의 분리 근거. 정확한 category enum 및 native 조건 의미는 완전 복원 아님. |
| Tooltip | 3F300\~3F58B | custom icon index 확인 및 그룹 산출, native tooltip 호출 전 TLS 임시 filter mode와 icon ID 설정, 정상 호출 후 이전 TLS 값 복원. 원래 tooltip 사용, 임의 문자열 삽입 근거 없음. 모든 예외/재진입에서 복원되는지 미검증. |
| QueryBuffs | 3F1D0\~3F2FE | 원래 QueryBuffs 선행 호출, TLS mode0은 변경 없음. 다른 mode에서 pointer 목록 순회 및 buff ID lookup, 일반 그룹이면 custom-mapped 제외, custom 그룹이면 일치 icon만 유지하는 분기. 남은 결과의 vector end 갱신. 원본 actor buff container 자체 삭제의 증거 아님. caller별 조회 결과 영향 및 동시성 미검증. |
| Pulse | 3F140\~3F1C5 | custom group/index 유효 및 매핑 존재 시 native pulse 호출을 건너뛰는 경로, 그 외 원래 함수 호출. 실제 펄스 UI 동작/모든 조건 미검증. |

관찰: 사용자 정의 데이터 해석 → icon resource map → native overlay에 icon entry 추가 → 기존 그룹 활성/tooltip/query/pulse를 선택적으로 연결. 단순 이미지 교체와 달리 프로세스 코드 및 UI 조회 결과 변경. 일반 버프의 전투 계산이 불변이라는 전체 증거는 없음. Import에 VirtualAlloc/Protect/Query, 파일 쓰기/읽기, FreeLibrary 및 TerminateProcess 존재. 이는 capability로 구분하며 실제 모든 호출 효과/Save 직접 변경/네트워크/정상 종료·hook rollback/asset release 미검증. 사용자 정의 데이터 규칙은 제작자 문서 수준과 직접 명령어 근거를 구분. 현재 Darkest.exe에 signature 재대조 안 함. 기존 G14/DA/WORK-AREA 최신 기준 참조; 제품 채택 NONE.

판정 STATIC\_DEEP\_REVIEW\_PARTIAL. 내장 기능 DLL 3/8 선별 분석(MinHook 별도). G14-05 STATIC\_PARTIAL, TV17 BLOCKED\_INPUT, TV31/31 NOT\_RUN, G01\~07 0/7, G14/D06/D18/RIGHTS OPEN. 제품 설계/REQ/AC/TV/CR/코드/main 변경 없음. 원본 바이너리/제작자 설명서 전체/개인 경로/게임 patch 정보 외부 복제 없음. 다음 DeathBlowCapMod/ProtectionCapMod 공통 상한 변경 기법 비교.

### G14-L09 후속 — DeathBlowCapMod / ProtectionCapMod 공통 상한 변경 및 충돌 근거 (2026-12-11 KST)

G14-SCOPE-01 및 W39/W40 협업 분담 확인. G14는 DLL 자체의 구현 및 개별 변경 후보를 제공, 모드 호환성 담당이 교차 빌드/전체 조합/최종 충돌 판단 관리. 동일 0.24 설치 ZIP CRC 정상, installer SHA256 f6187e628196a1bbc96397777aa94750f5d171581ca5f00dddef4e99544401bb, 기존 복원 파일 16/16 SHA256 Inno metadata 재대조 일치. 두 DLL 및 cfg/설명서 직접 읽기, objdump PE/정적 명령어 및 문자열 비교. 현행 host 19428352 B SHA256 f9d914ca1d7d9ad3ff4f151a46e4853e532ce1f5f109f700b0c1381a3f7e0d12 직접 재확인. host PE sections의 읽기 전용 바이트 검색만 수행, 원본/메모리/설정 변경 및 DLL/게임 실행 없음. 소스 미확보. 아래 내부 RVA는 DLL 자체 위치; host의 패치 주소/바이트 원문은 복제하지 않음.

| 표본 | Bytes | SHA256 |
| --- | --- | --- |
| DeathBlowCapMod.dll | 17408 | 036d52815360dc56e32829e11df816be170ebc2992c58076d5ec37eed42f1957 |
| ProtectionCapMod.dll | 17408 | a83fc74dd009684c5e0507fdd548629ed5eb2da7536c818738eeb014d77ac692 |
| DeathBlowCap.cfg | 417 | 47cdd751dfaa76fba0d04c9b47dbe230c03dd124232c04263934d7a7aaa5b8a2 |
| ProtectionCap.cfg | 464 | 7ae4813a6a4d265f6a96894f07e2003ea830437ff2b94498750073c148b68eb3 |
| Built-in Features.txt | 38339 | 9bc8a9ac4fae3704d0a55e9e817c54145c9afa09f7317993840eb9cce323a750 |

공통 AMD64/PE32+, section6, import6 DLL/46 심볼, export0, .pdata65 entries(함수 전체 수 아님), LoadConfig 존재, TLS/Delay Import/Security directory 없음. KERNEL32/VCRUNTIME140 및 CRT API-set4. 직접 MinHook import 없음. Death entry2210 / Protection2230. 자체 라이선스/SBOM 미확인.

#### 제작자 규격 및 실제 기본값 (설명서 170\~230행)

DeathBlowCap.cfg 배포 cap=0.87, ProtectionCap.cfg 배포 cap=0.80. DLL .data 초기 float는 Death 0.87 / Protection 0.95. 설정 파일 없거나 유효 cap 없으면 내부 초기값 유지; 누락 파일은 기본 cfg 쓰기 시도. Protection 설정 삭제/잘못된 값이 원본 0.80 복귀가 아니라 0.95 변경으로 이어질 수 있음. 설치 cfg 정상·원래 값이면 아래 네 scan 모두 old==new로 skip. 숫자/백분율 입력, # 및 // 주석, 0\~10 경계 clamp, 게임 설치 단위 공통 적용/재시작 필요. 문서상 재설치 시 설정 유지·제거 시 삭제는 compiled installer 전수 복원/실제 실행 미검증. 1.0 초과 음수 확률/피해 위험 및 Protection1.0의 무피해 설명은 제작자 주장으로 분리, 실제 전투 결과 미검증. 상한 변경은 능력치 실제 값 강제 설정과 다름.

#### 공통 함수 흐름 대조

| 관점 | Death / Protection DLL 내부 RVA | 직접 관찰 및 제한 |
| --- | --- | --- |
| Attach | 1CD0 / 1CF0 | PROCESS\_ATTACH 분기, DisableThreadLibraryCalls, GetModuleFileNameA, 경로 구성 및 CreateDirectoryA, CreateThread로 worker 전달, TRUE 반환. worker handle CloseHandle 및 별도 detach rollback 근거 없음. |
| CFG | 1230 / 1230 | fopen\_s/fgets/strtof, 공백 및 주석 제거, cap 대소문자 무시 비교, 끝 % 처리, max/min clamp, 유효 값 기록. 끝 포인터가 입력 시작과 같은지만 invalid로 판정하는 분기 관측; 전체 숫자 문법/특수값 안전 검증 아님. |
| Worker | 1A40 / 1A60 | Sleep(3000), 현재 main module 및 K32GetModuleInformation, PE section table에서 .text 찾기. 실패 로그/종료. 실제 host build/hash/signature allowlist 검사 근거 없음. |
| 상수 표기 | 1C55\~1C9C / 1C75\~1CBC | old cap과 old cap<i>100 두 float 표현에 대해 새 cap 및 새 cap</i>100으로 네 scan 호출(정렬형 두 번 후 코드형 두 번). old==new이면 각 scan skip. |
| 정렬형 scan | 1660 / 1680 | module base\~SizeOfImage를 VirtualQuery region 단위 순회; committed, 특정 읽기 가능 protection, guard 제외. region base부터 4-byte stride로 원래 float 비트와 동일한 DWORD 조회, VirtualProtect(PAGE\_READWRITE), 4-byte 쓰기 및 protection 복원. .text도 포함될 수 있음. section별 능력치 의미 검사 없음. |
| 코드형 scan | 1860 / 1880 | .text 범위 bytewise 탐색, RIP-relative memory immediate 형태 및 register immediate 형태의 제한된 opcode/ModRM 판별, 동일 DWORD 교체. 전체 명령어 경계 decoder나 의미 검증 아님. PAGE\_EXECUTE\_READWRITE 및 복원, FlushInstructionCache 호출. |
| 실패·복구 | 각 scan | 보호 변경 실패 해당 후보 skip, 나머지 진행; 보호 복원/캐시 flush 결과 확인 없음, 정렬형 scan의 cache flush 근거 없음. 동시 스레드 정지·전역 lock·all-or-nothing transaction·원본 저장/복구 근거 없음. |
| 로그/파일 | 10D0 / 10D0, CFG | OutputDebugStringA \[DeathBlowCap\]/\[ProtCap\] 및 생성/누락 cfg 처리, 별도 로그 파일 구현 근거 없음. 원본 EXE 디스크 쓰기 직접 근거 없음; 프로세스 메모리 변경 확인. |

두 DLL은 함수 Hook/Trampoline을 설치하는 방식이 아닌 동일 수치 검색/직접 쓰기 방식. 동일한 cap 상수가 다른 의미의 코드/데이터에도 존재할 수 있다는 제작자 경고와 실제 넓은 검색 범위가 일치. 메모리 scan 범위는 region 기반이라 raw-file-backed section 범위의 정적 count와 실제 count가 다를 수 있음.

#### 현재 host 읽기 전용 후보 대조

실행하지 않은 원래 Darkest.exe PE의 raw-backed virtual section 범위만 검사(4-byte 정렬 DWORD 동등 비교와 .text의 두 immediate 형식 및 길이 경계). actual mapped page protection/zero-filled region/relocation/dynamic changes/다른 모드 변경은 반영하지 않음. 두 종류 검색의 동일 시작점 중복 제거, 4-byte 후보 범위 교차 검사. 실제 쓰기/호스트 패치 없음.

| 원래 값 | 정렬형 후보 | 코드형 후보 | 같은 시작점 중복 | 고유 후보 | 섹션 |
| --- | --- | --- | --- | --- | --- |
| Death 0.87 | 1 | 1 | 1 | 1 | .text 1 |
| Death 87.0 | 0 | 0 | 0 | 0 | 없음 |
| Protection 0.80 | 3 | 1 | 0 | 4 | .text 3, .rdata 1 |
| Protection 80.0 | 1 | 0 | 0 | 1 | .rdata 1 |

Death 고유1 / Protection 고유5, 같은 시작점0, 서로 겹치는 4-byte 구간 쌍0. .text의 Death1 및 Protection3 후보를 해당 .pdata 함수 범위 내 objdump로 확인: Death1 및 Protection1은 RIP-relative memory immediate 초기화, Protection 나머지2는 객체/stack memory immediate. Protection의 .rdata2 사용 의미는 미확인. 이 위치들의 모든 의미가 능력치 상한이라는 근거는 없음. 정렬형과 코드형의 중복 Death1은 첫 scan 변경 성공 시 두 번째 동일 old 검색에서 사라질 수 있음; 실제 로그 count 합산 금지. 현재 파일의 후보 교집합0은 전체 게임 기능·타 빌드·실행 중 충돌 없음의 판정이 아님.

#### 충돌 근거 및 인계

- 제작자 문서에 상대 DLL 원래 값으로 변경 시 상대가 다시 변경할 수 있다는 명시 경고. 현재 바이너리의 값 기준 순차 scan과 일치. 원본 값의 후보 위치가 서로 달라도 선행 변경이 후행 검색 대상의 값을 만들 수 있음.
- 배포 cfg 정상 원래 값이면 두 DLL 모두 skip하므로 해당 상수 쓰기 경로는 발생하지 않음(초기화/설정 접근까지 없다는 의미 아님).
- 추상 값 전이 예시(실행/패치 없음): Death가 0.87을 0.80으로 변경한 후 Protection이 0.80을 다른 값으로 변경하면 Death가 변경한 위치도 검색 후보가 될 수 있음; 역순으로 Protection이 0.80→0.87 이후 Death가 0.87을 변경하는 상황도 동일. 상대의 scan이 실제로 실행되는 조건(old!=new), 성공적인 쓰기 및 동일 검색 범위 전제. 단독 상한 변경과 독립적인 동시 실행/로드 순서 보장 없음.
- 3초 대기 worker가 각각 생성되므로 모듈 로딩 순서 자체가 scan 완료 순서를 보장하지 않음. 정렬/코드 scan은 페이지 권한을 직접 변경하므로 다른 모듈의 코드 검사/메모리 접근과 경쟁할 가능성. actual scheduling/쓰기 성공/중간 상태/복구 미검증.
- W39/W40 기존 REQUEST에 host SHA와 정적 후보 집계·범위 종류·원래 값 기반 재검색 위험·검사/실패 조건을 응답 자료로 연결. 전체 교차 빌드/다른 DLL과의 exact hook 및 write-range overlap 판정은 호환성 담당 유지. 원본 game patch 위치/bytes는 외부 복제하지 않으며 같은 host의 위 읽기 전용 검색 근거 재사용.

현재 판정 STATIC\_DEEP\_REVIEW\_PARTIAL, 내장 기능 DLL 5/8 선별 분석(MinHook 별도), 두 상한 DLL의 원본 host 후보 직접 교집합 없음/값·실행 순서 의존 충돌 후보 있음. 호환성 확정/실제 게임 검증 없음. G14-05 STATIC\_PARTIAL, TV17 BLOCKED\_INPUT, TV31/31 NOT\_RUN, G01\~07 0/7, G14/D06/D18/RIGHTS OPEN, 제품 채택 NONE. 기존 코드/main/기준선/REQ/AC/TV/CR 및 권한 불변. 다음 scroll\_wheel.dll.
