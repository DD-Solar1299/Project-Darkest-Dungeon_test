# V5 G14 — Local Environment Inventory 2026-12-08 v0.1

Notion: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-L01 — 사용자 설치 환경 지문 수집 (2026-12-08 KST)

사용자가 전달한 PowerShell Get-ChildItem/Get-FileHash 출력 및 appmanifest\_262060.acf의 기술 필드만 기록. 절대 경로·Steam 계정 식별자·개인 정보 제외. 사용자 보고 메타데이터(USER\_REPORTED\_LOCAL\_INVENTORY), AI가 파일 자체를 취득하거나 해시를 재계산한 것은 아님. 상대 경로 구분자를 /로 정규화, 빈 버전은 미표기로 보존. G14-L01은 환경 증거 보충 번호, 기존 E01\~39 통합 연구 번호/REQ/AC/TV/CL 변경 없음.

App ID 262060, Windows Steam, Build ID 27064903, 언어 koreana, SizeOnDisk 2366271771 bytes. 설치 manifest: 262061 / 3770208380046727011; 262062 / 4507281052667341665; 262067 / 5349926802271348691. DLC 소유·활성·실제 로드는 미확인. [SteamDB 2026-12-01 패치 기록](https://steamdb.info/patchnotes/27064903/)은 Mod Manager retail release에 대응. 게임 내부 버전과 Steam Build ID 구분, 공식 파일 지문과 일치 및 순정 상태 미검증.

| 상대 경로 | Bytes | FileVersion | SHA-256 |
| --- | --- | --- | --- |
| DD1 Mod Manager Desktop.exe | 94422096 | 0.9.22.0 | BBF2963A5B9EF1458E4C9DBA5D7E3DA1D4A743DECBC2D0188C0E4D55276E1C69 |
| DD1 Mod Manager.exe | 330752 | 미표기 | C13D7418C0EF1BE78D44B5578B038AC8214AD363A57BFB56F153C954A8FDC04A |
| addons/conflict\_analyzer/bin/dd1\_conflict\_gdextension.dll | 2836480 | 미표기 | 76CCD1D0883AB7BF98F0C63AA15A5AFEE679F896C3DAA0D47928DB46073AEEB1 |
| tools/mod\_manager/addons/archive\_extractor/bin/archive\_extractor\_gdextension.dll | 591872 | 미표기 | 31AEF5E1395F747AFA7E94B515C05DD385BD51FD55732AB1C4BD2096664DBA24 |
| tools/mod\_manager/addons/archive\_extractor/bin/unarr.dll | 286720 | 미표기 | E3FBFC00A7EDDED4A8B9C32ACFD9CD884C9CAF06790E9B7C367F0EB7E402F90D |
| tools/mod\_manager/addons/dson\_converter/bin/dson\_converter\_gdextension.dll | 1038336 | 미표기 | 3C951955630A1C80C5CB63E1E352C168607FA1206102238ED7387019E49A8354 |
| tools/mod\_manager/addons/steam\_cloud\_register/bin/steam\_api64.dll | 296408 | 07.30.20.28 | 46688ECD8849A86BF8B807C5DE1ADBB8B8DDDAA48583D68B3518B72C77C15BD0 |
| tools/mod\_manager/addons/steam\_cloud\_register/bin/steam\_cloud\_register\_cli.exe | 295936 | 0.9.8.0 | AE15AEDDC4A4A4ED21696652EEEB52C94CC62ABF6F4373C5DB1EA20BA056054F |
| tools/mod\_manager/addons/steam\_cloud\_register/bin/steam\_cloud\_register\_gdextension.dll | 269312 | 0.9.8.0 | AAF36B086BF19BE7078316714BF9DBEF39D5D2153A4FFD8DB26FD0EFA6AF4562 |
| tools/mod\_manager/addons/steam\_workshop/bin/steam\_api64.dll | 296408 | 07.30.20.28 | 46688ECD8849A86BF8B807C5DE1ADBB8B8DDDAA48583D68B3518B72C77C15BD0 |
| tools/mod\_manager/addons/steam\_workshop/bin/steam\_workshop\_helper.exe | 391680 | 미표기 | ECFCDA6A2B196FCBDC9200196F95F95BF9068DA638AA0829FB42C8ABC65AC311 |
| \_windows/steam\_workshop\_upload.exe | 21515264 | 미표기 | B8B74103921A421C73D141B5632964932BD6425F299CF13E3E3EB4E8B2452020 |
| \_windows/win64/Darkest.exe | 19428352 | 미표기 | F9D914CA1D7D9AD3FF4F151A46E4853E532CE1F5F109F700B0C1381A3F7E0D12 |
| \_windows/win64/fmod.dll | 1901568 | 2.3.14 (build 164239) | B07035752ED88BE7A492C31FC45A7A33E935D003610677D2495BECA0ACA61514 |
| \_windows/win64/fmodstudio.dll | 1579520 | 2.3.14 (build 164239) | 3132A935C312FB6FFFC8FEB71AF070837341EFF95EF12F105E7D7D6A4D0993B0 |
| \_windows/win64/SDL2.dll | 1629696 | 2, 30, 9, 0 | 7BA3AA8B03E43690E2B1D4696A3BEB90611224A9FEE77CA2D4A19295BB4961DD |
| \_windows/win64/steam\_api64.dll | 296408 | 07.30.20.28 | 46688ECD8849A86BF8B807C5DE1ADBB8B8DDDAA48583D68B3518B72C77C15BD0 |
| \_windows/win64/TownRules.dll | 2178048 | 미표기 | F2754718BCB0F42BC83C15B6A4C4EA054016E0221625992C29BD54E060CB1157 |
| \_windows/win64/winmm.dll | 1126400 | 미표기 | CEA1A447640F7A0710B811803DC1DC62BADB29A850E8B713CF59C14FF114B503 |

19개 파일(13 DLL/6 EXE), SHA-256 형식 19/19 유효, 17개 고유 해시. steam\_api64.dll 3개 크기/해시 동일. 최초 잘린 표의 6개 EXE 해시가 상세 출력에서 경로와 연결됨. \_windows/win64/Darkest.exe 사용자 지문 확정(보고 기준), 실제 PE 및 런타임 지원 미검증.

분류: Mod Manager 관련 DLL 7개(충돌 분석·압축·DSON·Steam 등록/Workshop, 경로와 이름으로 분류), 일반 게임 의존성 후보 4개(FMOD 2/SDL2/Steam API), 출처 미확인 2개(TownRules.dll/winmm.dll). 이름·크기·버전/해시만으로 안전성, 실제 로드, 기능, 출처 확정 불가. 공개 [DD2→DD1 모드 설명 미러](https://catalogue.smods.ru/archives/531657)는 winmm.dll 로더 설치를 설명하나 사용자 파일과 동일하다는 근거 없음. 공식 Workshop 원문 및 해당 설치 manifest의 공개 파일 목록/해시 대조 미완료. 이전 SteamDB 파일 목록은 다른 날짜 manifest로 현재 순정 판정에 사용할 수 없음.

G14-G02 / 통합 R01 환경 식별: PARTIAL\_METADATA → USER\_REPORTED\_BUILD\_AND\_FILE\_FINGERPRINTS (부분 확보); 사용자 빌드 및 파일 지문 자료 부족 해소, 실제 exe/패키지/ABI/OS·DLC·로드 순서·권리/공식 해시 및 출처 검증 잔여. G14-05 정확한 확대 DLL 미확보 BLOCKED\_INPUT, TV14/16/17 및 31 TV NOT\_RUN 유지. G14-G01\~07 완전 충족 0/7, G14/D06/D18 OPEN, 기준선/CR 변경 없음. 다음 정적 작업: 게임 mods 및 Workshop 기존 보유 파일에서 TownRules.dll/winmm.dll 이름과 SHA-256 비교, 모드 ID/project.xml·배포처 확인. 동일 해시는 바이트 일치 근거이지 설치 주체/실제 실행/안전 보장 아님. 별도 모드 다운로드·설치·실행·원본 삭제/변경 없음.
