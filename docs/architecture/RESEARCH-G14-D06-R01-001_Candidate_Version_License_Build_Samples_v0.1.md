# V5 G14 · V6 D06 — R01 후보 버전·라이선스·빌드·표본 조사

## 범위와 결론

RESEARCH-G14-D06-R01-001 / v0.1 / 2026-12-06 KST. [R00 연구 계획](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/bbea16bcbc8efc9722e38221ffddcd6fe8c94564/docs/architecture/RESEARCH-G14-D06-001_Integrated_Technical_Research_Plan_v0.1.md)의 R01 중 공개 문헌·저장소·릴리스 메타 조사 및 표본 확보 조건을 작성. R01 문헌 조사 완료, 전체 R01은 PARTIAL (사용자 설치 환경·권리·실제 표본 미확보). V5 G14 / V6 D06 OPEN_PLAN_VERIFY. 제품 시험 모두 NOT_RUN. 기존 REQ/AC/TV·Master Inventory·기준선 및 코드 변경 금지. 사용자가 승인한 범위는 연구 계획·선행 증거 조사이며 실제 바이너리 다운로드/설치/게임 실행·외부 송수신·비용·배포를 허가하지 않음. 후보 우선순위는 제안.

출처: 공식 GitHub REST repository, branches/main, releases, releases/latest, commits/tag 및 contents/README/LICENSE 직접 조회. 태그 목록 endpoint 제한으로 전체 tag 전수 조회는 못 했으나 두 최신 공개 릴리스의 개별 tag commit은 조회됨. 날짜는 UTC로 기록(한국시간 +9시간). 모든 최신 표기는 조회 시점 2026-12-06 KST 기준.

## 1. 후보별 버전·라이선스·지원 빌드

| 후보 | 확인된 버전/소스 | 권리 근거 | 지원 환경(작성자 문서) | 게임 빌드 근거/한계 | 처분 |
| --- | --- | --- | --- | --- | --- |
| DDX | GitHub Releases 0건(API 조회); 소스 main 6417ea9c36d8e48ebe0a70b3e42236aa656d81a3 | 저장소 license=null; 루트 LICENSE 없음; CONTRIBUTING 및 build 문서 검토 | Windows x64·Intel macOS, Apple Silicon Rosetta; Linux 미지원(README) | 11월 대응은 Workshop 설명의 제3자 미러 주장; 정확한 exe/build 조합 미확인 | 정적 조사 우선, 사용/복제/실행/배포 권리 BLOCKED |
| DD DLL Mod Loader | tag 0.26 / release title 0.26fix3 | MIT, 0.26 태그 원문 확인 | Windows x64 필수; Steam/오프라인 호환 주장 | 지원 게임 build/해시·포함 DLL별 호환성 미확인 | 공식 릴리스 메타 확보; 설치/실행 BLOCKED |
| Blindest Dungeon | v1.2.2 | MIT, v1.2.2 태그 원문 확인 | Windows x64 경로; v1.2 릴리스 Wine/Proton 로딩 주장; native Mac/Linux 미확정 | 11월 4일 업데이트 대응 및 후속 수정 기록; 12월 설치본 미검증 | 공식 ZIP 메타 확보; 실행 BLOCKED |

DDX: [고정 README](https://github.com/coderdifference/ddx/blob/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3/README.md), [고정 빌드·배포 문서](https://github.com/coderdifference/ddx/blob/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3/docs/build-and-release.md), [저장소 메타](https://api.github.com/repos/coderdifference/ddx), [공개 릴리스 목록](https://api.github.com/repos/coderdifference/ddx/releases). 빌드 문서는 소스 트리에 포괄적 라이선스 부여가 없다고 명시. root license=null 및 LICENSE/LICENSE.md 미확인. 권리 확인 전 소스는 출처/개념/공개 문서 비교의 근거로만 사용하며 코드 복제·편입·빌드/배포·실행을 채택하지 않음. Windows 코드의 단일 특정 실행 파일 빌드 대상 설명 및 검증 로직은 확인했으나 그 빌드를 현재 사용자 설치본 또는 28385와 동일하다고 판정하지 않음. GitHub main 조회 commit은 10월 27일; 저장소 pushed_at 11월 16일이라는 메타와 별개다. [Workshop 설명 미러](https://catalogue.smods.ru/archives/530545)는 11월 16일 갱신 및 11월 업데이트 대응을 주장하지만 2차 출처이며 공식 item ID·패키지·해시 및 고정 소스 대응 미확인. 미러에서 바이너리 취득하지 않음.

Loader: [최신 공개 릴리스 API](https://api.github.com/repos/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/releases/latest), [tag 0.26 README](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/ae036f1db9e53a91907e1313847687ec75ffcbb2/README.md), [tag LICENSE](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/ae036f1db9e53a91907e1313847687ec75ffcbb2/LICENSE), [main README](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/README.md). 0.26fix3 공개 2026-11-29 18:01:25 UTC, 릴리스 갱신 2026-12-05 16:45:29 UTC. 릴리스 설명에 영웅 레벨 상한 관련 안정성 문제 가능성 및 해당 버전 Steam 동기화 보류, DDCore.dll 인터페이스 미완성 명시. main README의 신규 DLL 기본 OFF 설명을 tag 0.26/바이너리에 자동 전이 금지. tag README의 포함 DLL 항상 활성화 설명 확인. 게임 exe를 변경하지 않는다는 설명은 설치·포함 DLL 메모리 변경 없음과 동치 아님. 로더 네트워크 없음은 작성자 주장, 전체 패키지·플러그인의 네트워크 없음 증거 아님. 서명 인증서 미보유 주장, 보안 예외 등록/보안기능 비활성화 금지.

Blindest: [최신 공개 릴리스 API](https://api.github.com/repos/Vicorin/Blindest-Dungeon/releases/latest), [v1.2.2 README](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/README.md), [LICENSE](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/LICENSE), [v1.2 릴리스](https://github.com/Vicorin/Blindest-Dungeon/releases/tag/v1.2), [v1.2.1](https://github.com/Vicorin/Blindest-Dungeon/releases/tag/v1.2.1), [v1.2.2](https://github.com/Vicorin/Blindest-Dungeon/releases/tag/v1.2.2). v1.2.2 공개 2026-11-09 23:57:45 UTC. 11월 4일 업데이트 대응 v1.2, v1.2.1 확인 대화/스킬 회귀 및 새 빌드 시도 정책, v1.2.2 장신구/모집/스킬 대상 수정. 최신 태그가 가리키는 commit 메시지는 v1.2.1 (2026-11-08); 배포 ZIP과 동일 소스 빌드인지 별도 확인. README의 Windows 및 Mac/Linux 미완성 설명과 v1.2 Wine/Proton 로딩 보고는 양립; 실제 native 지원 증거 아님. 시작 시 자동 업데이트 알림, 디버그 로그 기본 OFF 및 수동 공유 기능 기재. 접근성 텍스트/로그의 관측과 입력·게임 행동 변경 기능을 분리해서 연구. 외부 연결/업데이트/로그 전달·게임 조작은 허가하지 않음.

MIT 라이선스 두 건은 해당 소스 범위의 권리 근거. 저작권/라이선스 고지 유지 조건, 별도 라이브러리/게임 데이터/에셋/패키지·배포 권리는 독립 조사. DDX 권리 OPEN, 세 후보 전체 RIGHTS 일괄 종료 금지.

## 2. 소스 식별자 고정

| 후보 | ref | commit SHA | commit 일자 UTC | 확인한 주요 파일 blob SHA |
| --- | --- | --- | --- | --- |
| DDX | main | 6417ea9c36d8e48ebe0a70b3e42236aa656d81a3 | 2026-10-27 00:13:18 | README b153e34a0298cb2db48b7b64e5255dddb3977e73; CONTRIBUTING eb103264b98675836a37d84a7dee11a598d303ae; docs/build-and-release.md abce79038bf78c585585c590c015267e6aa5a974; syms_win.c 0bd5792cee2a3a290640a1b578dc5b4f494adec7 |
| Loader | 0.26 | ae036f1db9e53a91907e1313847687ec75ffcbb2 | 2026-11-29 17:54:19 | README a7ed8ff7694c7a1ca7528db37e6ee7ae9cb3f885; LICENSE 9cc4a81fa9d1667d88e068020fbf52e7d2096efe |
| Loader | main | b0e186403feb958312b5ba68ea70385a7afb4e3b | 2026-12-05 15:50:21 | README 662045364eb5b86e58487b99f808bc59ebabaf02 |
| Blindest | v1.2.2 및 main | 85ed4563a1c6bb47414db63125a9b4d28dcd3bd5 | 2026-11-08 23:54:11 | README 0b895a0977f61659cce1f4a134a802289d98830d; LICENSE d21227d7637918253531c15eafd61ad0642725f8 |

위 commit/파일 blob은 실제 GitHub 텍스트 조회 결과. commit SHA와 asset SHA-256은 다른 식별자. Loader 0.26 태그와 main 소스, 12월 5일 수정된 asset 사이 대응 검증 필요. Blindest release tag와 main이 동일 commit을 가리켜도 release ZIP이 그 소스로 빌드됐다는 보장 없음. DDX는 고정 소스와 미러 주장 배포본을 합치지 않는다.

## 3. 표본 후보 등록부

| ID | 후보 | 파일/표본 | 크기/상태 | 배포처 SHA-256(미실측) | 공식 출처/고정 소스 | 획득 조건 및 상태 |
| --- | --- | --- | --- | --- | --- | --- |
| S01 | DDX | 소스 commit 6417ea9c36d8e48ebe0a70b3e42236aa656d81a3 | 공개 소스 텍스트 조회; 전체 소스/배포 표본은 미확보 | SHA-256 미확보 | [소스 고정본](https://github.com/coderdifference/ddx/tree/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3) | 권리·Workshop 공식 item/revision·패키지-소스 대응 확인 필요 |
| S02 | Loader 0.26fix3 | DDModLoader_Setup.exe | 3,374,382 bytes | a59b8aab87ea3b0aaa511f32b8b72e88f66478dfe2c8beb0924361145a3e4ca0 | [공식 릴리스](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/releases/tag/0.26) | 2026-12-05 16:45:26 UTC asset updated; 바이너리 미다운로드 |
| S03 | Blindest v1.2.2 | BlindestDungeon-v1.2.2.zip | 1,833,904 bytes | aa37b803f4708eddf2f5d205774baaed389a1cb029710a11bfecae7d90b15a1a | [공식 릴리스](https://github.com/Vicorin/Blindest-Dungeon/releases/tag/v1.2.2) | ZIP 정적 목록 후보, 자동 설치보다 우선; 미다운로드 |
| S04 | Blindest v1.2.2 | BlindestDungeonInstaller.exe | 218,624 bytes | 656385ff617c0b26e4a81063e173394f406ed5529e389e45395e3e9e53f83f70 | [공식 릴리스](https://github.com/Vicorin/Blindest-Dungeon/releases/tag/v1.2.2) | 비교 메타만; 설치 프로그램 실행 미승인 |
| S05 | Loader 과거 tag 0.1 / title 0.12 | BeaconDLL.dll | 9,728 bytes | 6fc44e45388b401b61612ac3447ccee8d5d4e283e0ef172818a5ac5465a8cb6c | [공식 과거 릴리스](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/releases/tag/0.1) | 테스트 DLL 문서상 사례; 최신 로더·게임과 호환성 미확인; 취득 미승인 |

표본 메타 5건(DDX 소스 식별 1건, binary asset 메타 4건). GitHub digest는 배포자가 제공한 API 메타; 실제 다운로드/계산/서명 확인 0건. 바이너리 획득은 사용자의 별도 승인 및 권리·격리 보관 경로 확인 후, 공식 릴리스/작성자 배포 경로에 한해 실시. Steam Workshop 배포본은 공식 item ID/author/revision 확인 후 권한 있는 Steam 환경에서만 확보. 실제 게임 실행 파일·Save·계정 토큰·개인 경로를 GitHub/Notion에 업로드하지 않음. 미승인 바이너리 실행 또는 자동 설치 금지. 파일 타입/서명/패키지 목록/중복/의존성/기본 활성화 여부는 R02에서 정적 분석. 설치 프로그램보다 ZIP 및 허용 소스 문서를 우선 비교하되 채택은 미확정.

## 4. DD1 대상 빌드와 실제 환경 확인

| 구분 | 일자 | 식별자 | 의미 및 출처 |
| --- | --- | --- | --- |
| 공식 게임 버전 | 2026-09-14 | 27987 | [The Fire's Edge Hotfix](https://www.darkestdungeon.com/news/darkest-dungeon-the-fire-s-edge-hotfix/) |
| 공식 게임 버전 | 2026-11-04 | 28385 | [Ode to Mods](https://www.darkestdungeon.com/news/darkest-dungeon-ode-to-mods-update/) 및 [Steam 공식 공지](https://steamcommunity.com/app/262060/announcements/) |
| Steam 배포 BuildID | 2026-11-04 | 26437048 | [SteamDB 패치 기록](https://steamdb.info/patchnotes/26437048/) — 게임 버전과 다른 배포 식별자 |
| Steam 배포 BuildID | 2026-12-01 | 27064903 | [SteamDB Mod Manager Retail Release](https://steamdb.info/patchnotes/27064903/) 및 Steam 공식 공지 — 12월 배포 기록; 실행 파일 변경 여부/실제 사용자 설치 환경 미확인 |

사용자 확인 항목(공유 시 민감정보 제외): 게임 유통처(Steam/GOG/Epic 등), 실제 게임 빌드(svn_revision.txt 또는 게임 표시 버전), Steam이라면 appmanifest의 buildid 및 branch, OS/arch 및 실행 exe 유형, 실행 파일 SHA-256·파일 크기·파일 버전/서명 상태, DLC 설치/활성 및 모드 ID/순서/Revision, 테스트용 별도 복사본 존재, 권한·보관 범위. Steam AppID 262060과 게임 빌드 및 Steam BuildID는 서로 다름. 사용자 파일 자체나 게임 Save·전체 appmanifest 제출 불필요. 읽기 전용으로 메타만 취득. 실제 실행 파일 해시가 없으면 모드 호환성 결과를 특정할 수 없음. 현 사용자 OS/설치 build, 실제 모드 표본은 제공되지 않아 UNKNOWN/BLOCKED_INPUT.

## 5. 후보별 위험 및 R02 확인점

| 대상 | 자동 활성화/실행 | 통신/쓰기 위험 | 판정 |
| --- | --- | --- | --- |
| DDX | README Windows 발견 client 전체 활성화 제한; 캠페인 필터/격리 실제 검증 필요 | saved fields/UI/게임 action 지원 후보, 패치·게임 저장과 별도 상태. 통신·쓰기 전체 미검증 | 관측 전용 연구 우선순위 1(권리 확인 조건부), 실제 도입 BLOCKED |
| Loader | tag/main 포함 DLL 항상 활성화; main 일반 신규 DLL 기본 OFF, release 적용 미확인 | 설치·설정/로그 쓰기, 포함 DLL 게임 메모리 변경 가능, core의 네트워크 없음 주장만 확인 | 로더·플러그인 분리 비교 2; 기본 보호와 충돌 가능 |
| Blindest | 게임 시작 시 proxy 로딩, 자동 업데이트 알림 | 텍스트/음성·라이브 데이터 로그 및 게임 입력 제어, 실제 네트워크·쓰기·복구 미검증 | 접근성 관측 비교 3; ZIP 정적 조사 후보 |

세 후보 동시 설치/혼합 사용은 계획하지 않음. 기존 파일/Save 원본 RO 유지. R02는 권한 있는 공개 문서·정적 메타부터만 비교 가능. 실제 binary 취득·분석/실행은 승인 상태를 각각 분리. DDX가 가장 직접적인 구조화 이벤트 연구 대상이라는 추천은 도입 결정 아님. MIT 확인만으로 안전성·실행 허가·패키지 전체 권리 보장 안 됨.

## 6. R01 진척도와 후속 연구

| 작업 | 범위 | 상태 | 근거/잔여 조건 |
| --- | --- | --- | --- |
| R01-A | 세 프로젝트 저장소·릴리스·라이선스 메타 조회 | COMPLETE_DOCUMENTARY | 3/3 후보 비교, 실제 지원 아님 |
| R01-B | 버전·소스 식별자·공개 자산 메타 등록 | COMPLETE_DOCUMENTARY_WITH_GAPS | 4 source pins, 4 공개 binary asset digest; DDX 공식 배포 표본 버전/권리/해시 미확인 |
| R01-C | 현재 사용자 DD1 환경 및 권리 확인 | BLOCKED_INPUT | 게임 exe 자체 제출 불필요; svn_revision.txt 값, Steam BuildID, OS/arch, SHA-256, DLC/모드 순서, 연구 권리 확인 필요 |
| R01-D | 후보별 원본 표본 취득·로컬 해시 비교 | NOT_RUN / BLOCKED_APPROVAL | 자료 실제 취득·보관 승인 필요; GitHub 제공 digest만 기록, 로컬 검증 0 |
| R01-E | DDX 권리 및 패키지 출처·소스 대응 확인 | OPEN_RIGHTS / BLOCKED_INPUT | 공개 소스가 사용/복제/배포 권리 부여 아님; 공식 Workshop item·revision·권리·패키지 해시 확인 |
| R01-F | 실제 설치/관측/동작/호환성 | NOT_RUN / BLOCKED_APPROVAL | R04 이후 별도 승인, 격리·복구·실제 시험 근거 필요 |

R01 문헌/메타 조사 완료, R01 전체 PARTIAL. 제품 검증 NOT_RUN. DDX 권리 및 실제 배포 표본, Loader/Blindest 실제 자산, 사용자 설치 환경, 기존 사용자 보고 DLL과 BM01~12 미확보. 기존 G14/D06 및 기술·권리·역사 예외 OPEN 유지. 다음 R02 정적 기술 분석은 공개 문서/권한 있는 소스 읽기 범위에서만 병행 가능, 실제 바이너리 단계는 R01-C~E 해소/승인 후. R03 Mock Bridge fixture 설계는 독립 진행 가능. 모든 실제 시험은 R04 이후 별도 승인. V1 우선 및 A02~A06 독립.
