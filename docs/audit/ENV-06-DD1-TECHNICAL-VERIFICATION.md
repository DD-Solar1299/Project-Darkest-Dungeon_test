# ENV-06 실파일 기술 검증 및 설계 인계

2026-12-03 · 부분 검증 · SDD-BASELINE-001 Confirmed

## 1. 실제 파일 분석 보고서

Steam의 `steamapps/appmanifest_262060.acf`에서 `installdir=DarkestDungeon`, `buildid=27064903`을 읽었다. 아래 게임 경로는 `steamapps/common/DarkestDungeon`, Workshop 경로는 `steamapps/workshop/content/262060`을 기준으로 한다. 경로 열거는 읽기 전용이며 로컬 설치 트리에 혼재한 도구와 로그도 개수에 포함된다.

| 입력 | 방법과 결과 |
| --- | --- |
| 게임 및 DLC | `rg --files --hidden --no-ignore` 18,604개. PNG 9,656, Atlas·Skel 각 2,843, Darkest 1,715, JSON 589, LOC2 364, XML 33, LOC 19. `dlc/` 직하위 8개 항목과 `dlc/dlc/735730_color_of_madness/trinkets/special_com.entries.trinkets.json`의 중첩 관측. 디렉터리 존재만으로 DLC 활성화 판정 불가. |
| Local Mods | 게임 `mods/`에 `preview_icon.png`만 확인. 등록된 디렉터리형 Local Mod 검증 대기. |
| Workshop | 직하위 90개 항목, 재귀 26,562개 파일. PNG 15,227, Skel 3,453, Atlas 3,452, Darkest 1,832, JSON 834, LOC2 420, XML 327. 숫자 이외 폴더명과 중첩 프로젝트 존재. |
| User Custom | 별도 드라이브에서 `다키스트 모드/1.개별모드`, `3. 모드수정` 및 아카이브 확인. 지정된 User Custom 등록 루트인지 미확인. |
| DDTools 0.2.0 | ZIP 내부 읽기. `DD_Skin_Tester/assets.py`의 `darkest`, `parse_atlas`, `roots_for_game`; `spine21.py::inspect`; `DD_효과검색기/indexer.py`의 `fields_of`, `clean_json`, `buff_objects` 확인. `save_reader.py::decode`는 후속 DSON 근거. 참조용. |
| SkinPacker | ZIP 내부 읽기. `skinpacker/core/scanner.py::WorkshopScanner/sha256_file`, `builder.py::SkinPackBuilder`, `slots.py::SlotAllocator`, `safety.py::safe_relative_path/is_linklike` 확인. `THIRD_PARTY_NOTICES.md` 및 라이선스 파일 존재. 영웅 스킨은 행동 참고 및 독립 구현. |
| 번역 도구 | 확인한 두 참조 ZIP으로 독립 번역 도구 소스를 특정하지 못함. 소스 경로와 버전 필요. |
| Viewer | `main` c41a9ad, `feature/backend-scaffold` 84ee914, 감사 브랜치 149d075 확인. `backend/parser/darkest_parser.py::DarkestParser`, `backend/index/store.py::IndexStore`와 `backend/services/workspace_service.py::WorkspaceService`는 스텁. `backend/parser/loader.py::FileLoader`는 UTF-8 replacement 정책. `tests/test_phase1_not_implemented.py`는 미구현을 확인. ENV-04 Viewer 9/9는 과거 기록이며 이번에는 pytest 미설치로 재실행하지 않았다. |
| Save | `profile_0/persist.roster.json`, `persist.game.json`, `persist.estate.json` 등 이름만 확인. 본문 디코딩 및 프로필 조작 미수행. |

기준선의 최종 승인 기록이 이전 감사 문서의 Review 표기보다 최신이다. ENV-04 전수 ID/AC 대조는 미완료다. ENV-05의 Windows x64, Python 3.14.10, PySide6 6.11.3, pytest 9.2.0 선정은 기록상 기준이다. 이번 프로브는 Python 3.14.7과 SQLite 3.50.4에서 실행했다.

## 2. 등록·파싱 규칙

| 유형 | 관측과 Plan 입력 |
| --- | --- |
| 출처 등록 | 게임·DLC, Local, Workshop, User Custom을 명시적 SourceRef로 등록한다는 기준선을 따른다. Steam 레지스트리와 `libraryfolders.vdf`는 후보 탐색 근거. 등록 전에 canonical root 및 중복·교차 경로 검사, 출처별 오류 기록. Workshop 폴더명·XML 게시 ID·상대 경로·객체 ID를 독립 보존한다. |
| project.xml | `_windows/sample_project.xml`, Workshop `3458989167/project.xml` 비교. XML 파서로 인코딩 선언을 적용. `ModDataPath`, `Title`, `Language`, `TargetBuild`, `VersionMajor/Minor`, 중첩 `Tags`, 선택적 `PublishedFileId` 보존. 설치 위치는 실제 스캔 루트로 산정하고 제작자 원본 경로는 메타데이터로 취급. |
| modfiles.txt | Workshop `3458989167/modfiles.txt`에서 경로 뒤 마지막 공백과 정수로 분리. 예제 `heroes/flagellant/flagellant_A/anim/flagellant.sprite.afflicted.png`의 882,898바이트 일치. 상대 경로가 루트에 머무는지 검사하고 행 원문, 누락, 크기 불일치를 기록. |
| Darkest | `heroes/crusader/crusader.info.darkest`의 반복 `weapon:`, `armour:`, `combat_skill:` 레코드. 점 접두 필드, 인용 문자열, 복수 값, %와 부호, `True/true`, `~12` 같은 자리 패턴을 원문과 함께 보존. 토큰화 및 형 변환은 분리하며 섹션·필드별 해석. 줄 번호·진단·미지원 토큰도 기록. |
| JSON | `campaign/estate/estate.json` 표준 파싱으로 `currencies[0].id=gold`, `is_heirloom=false` 확인. 도메인별 등록 스키마 후보를 분리. DDTools `clean_json`은 방언 후보 점검 근거이며 전역 보정은 미결. |
| XML·LOC·LOC2 | `localization/heroes.string_table.xml`은 UTF-8, `root/language[@id]/entry[@id]`, CDATA. `english`와 `koreana` 각 577개. `localization/pc/japanese.loc`와 `localization/{,pc/}english.loc2`는 바이트 조사만 완료. 영어 LOC2 두 파일이 859,787/22,179바이트이고 헤더도 다르므로 상대 경로·변종 유지. 키 해시 및 충돌·역매핑은 검증 대기. 파일 무결성 SHA-256은 별도 용도. |
| 참조·리소스 | `smite`를 info/art의 명시적 ID로 연결하고 효과 이름은 `effects/base.effects.darkest`의 `.name`으로 대조. 역참조는 같은 정방향 관계의 역방향 조회로 계산한다. Atlas 페이지/Skel/PNG/FX는 각각 존재 및 참조 해결 상태를 유지한다. |

## 3. DD-V 검증 결과표

| ID | 실제 근거와 검증 방법 | 결과와 남은 확인 |
| --- | --- | --- |
| DD-V01 | 게임, Workshop 재귀 열거 및 DLC/Local 루트 조회 | 정적 확인. User Custom 등록 루트 검증 대기. |
| DD-V02 | Workshop 프로젝트 93개를 XML 파싱, 매니페스트 45개와 파일 크기 대조 | 파싱 92개, 오류 1개. 유효 XML 중 게시 ID 유효 후보 68개, 누락/0 24개. 직하위 XML은 이름·ID 일치 35개, 차이 53개. 매니페스트 15,869행 일치, 61행 크기 차이, 5행 누락. 게임 처리 미검증. |
| DD-V03 | Steam ACF/VDF, `mods/`, Workshop 비정형 경로, 중첩 DLC, DDTools `installation.py` | 탐색 후보 확인. 접근 실패·중복 루트·junction 샘플 테스트 대기. |
| DD-V04 | Crusader info/art와 estate JSON, Viewer parser/loader | 실제 토큰과 JSON 1종 파싱 확인. Viewer 파싱·잘못된 입력 처리 미구현. |
| DD-V05 | XML 파싱, LOC/LOC2 바이트 및 크기 대조 | XML 언어/키 확인. 바이너리 레이아웃, hash·컴파일/역변환 미검증. |
| DD-V06 | `3458989167/project.xml::PublishedFileId`, 비교 집계, Crusader `.id/.level` | 게시 ID·폴더명·도메인 ID 분리 근거 확보. ID 형성·스코프는 유형별 검증 대기. |
| DD-V07 | `crusader.info.darkest`의 smite level 0 `.effect="Unholy Killer 1"`, `base.effects.darkest:260`, `crusader.art.darkest:15` | 정적 직접 조인 확인. 동일 행을 역조회할 수 있도록 설계. 역참조 인덱스 실행 미검증. |
| DD-V08 | `heroes/antiquarian/antiquarian.art.darkest`는 Workshop 3곳에도 존재. 표본 `25A_Antiquarian ZIMIK skin/heroes/antiquarian/antiquarian.art.darkest`의 SHA-256이 Base와 다름. `heroes.string_table.xml:21/600`의 동일 키는 언어별 값이 다름 | 물리 경로 충돌 관측. 동일 ID·동일 언어 키의 유효 winner 및 파일 단위/레코드 단위 승계는 미검증. |
| DD-V09 | DLC 중첩과 비정형 Workshop 설치 트리 확인, DDTools `roots_for_game` 정적 참조 | 게임 및 프로필별 로드 순서·활성 DLC 미검증. |
| DD-V10 | Crusader `weapon` 레벨 0 `.dmg 6 12 .crit 3% .spd 1`, `armour` `.hp 33 .def 5%`, smite level 0 `.atk 85% .launch 21 .target 12`, 효과 `.damage_low_multiply/.damage_high_multiply 15%` | 데이터 입력 확인. 판정·반올림·cap·저항·버프 적용 순서 및 자리 비트 의미는 미검증. |
| DD-V11 | `heroes/crusader/anim/crusader.sprite.combat.skel` 헤더에 2.1.27, Atlas의 `crusader.sprite.combat.png`, 645×548, RGBA8888. `heroes/crusader/fx/crusader.sprite.smite.{skel,atlas,png}`, `crusader_A`~`D` 확인 | 정적 연관 확인. 2.1.25, 실제 재생·스킨 슬롯 잠금·FX 동순위 및 모드 영웅 미검증. |
| DD-V12 | SkinPacker `SkinPackBuilder`, `SlotAllocator` 정적 참고, 위 경로 충돌 표본 | 후보 설계만. 별도 Workspace에서 동일 콘텐츠/상충 콘텐츠/누락 의존성/왕복 분리 검증 대기. |
| DD-V13 | `_windows/sample_project.xml`, 설치된 Workshop XML/매니페스트 표본 | 패키지 형식 후보. 게임 인식·활성화는 격리 설치 및 신규 테스트 프로필에서 실행 대기. 현재 Steam 설치와 프로필은 건드리지 않았다. |

## 4. 요구사항 ID와 검증 근거 연결표

| 요구사항 | 근거 및 상태 |
| --- | --- |
| P-01~32, SRC-001~004, SDD-CORE-001, SDD-DS-001 | DD-V01~03/06. 출처 식별·자동 탐색 입력 확보. 개별 AC 및 네 종류 등록 미완료. |
| DATA-001, API-COM-001, COM-AC01~12 | DD-V04/06~09. 복수 출처 및 직접 조인 근거 확보. 관계·검색·탐색 인덱스와 서비스 통합 미실행. |
| SDD-LOC-001, REQ-LOC-001 | DD-V05/08. 언어별 XML 조회 확인. LOC2·번역 도구·Override 미완료. |
| SDD-HERO-LIST-001, SDD-HERO-001, SDD-HERO-BUILD-001, SDD-HERO-CODEX-001, REQ-HERO-SKIN-001 | DD-V07/10/11. 영웅 입력 근거 확보. 전투 및 런타임 게이트 유지. |
| W-01~26, IMP-001~007, REQ-EDIT-001, SDD-WORK-001 | 아래 SQLite 프로브와 원본 단일 파일 해시. 실제 Workspace 저장·가져오기·자동저장 복구 미실행. |
| REQ-MOD-001, MB-01~20, SDD-MOD-BUILDER-001 | DD-V02/08/09/12/13. 형식과 충돌 근거 확보. 게임 인식 미실행. |
| CFG-01~09, MCP-001~015, SDD-DOC-004 및 공통 UI·검색·즐겨찾기 | v1 범위 유지. 본 파일 프로브로 해당 기능 수락을 판정하지 않는다. |

매핑은 검증 근거 연결이며 ENV-04의 개별 ID·AC 대조를 완료 처리하지 않는다.

## 5. 미확인 사항 및 위험

- 동일 경로/ID/언어 키 충돌은 각각 추적한다. 격리 설치에서 한 변수씩 변경하고 상반된 표식 값, 활성 DLC, 모드 순서, 게임 표시·로그를 함께 수집해야 유효 출처를 판정할 수 있다.
- 매니페스트 누락·크기 차이의 원인과 로더 동작은 미확인이다. 실제 파일을 스캔한 결과와 배포 메타데이터를 함께 보존한다.
- 번역 도구 정확한 소스와 승인된 User Custom 루트가 필요하다. 세이브 본문은 로드 순서 검증에 필요한 경우에만 복제본으로 분석한다.
- 참조 프로그램 현재 버전의 테스트 재현, 제3자 라이선스, Spine 런타임, ENV-05 정확한 버전 조합·배포는 후속 게이트다. ENV-04의 테스트 수를 이번 결과로 합산하지 않는다.
- 실제 게임 실행, 패키지 로드, 모드 변경과 장애 시나리오 전수 검증은 미수행이다. 파일 재검증 때마다 Steam build ID와 샘플 지문을 기록한다.

## 6. ENV-06 설계 인계

`docs/architecture/ENV-06-LAYOUT.md`의 책임 경계를 유지한다. Discovery에서 SourceRef 및 경로 진단, Parser에서 원문 근거, Normalization에서 도메인 ID와 출처, Index/Relations에서 직접 관계 및 revision, Resources/Runtime에서 경로와 재생 결과를 관리한다. 같은 ID의 여러 출처를 유지하고 유효 출처 결정은 검증된 정책 버전 및 프로필 컨텍스트에 결부한다. 인덱스는 출처와 revision을 표시하며 잠정 결과가 게임의 동작으로 보이지 않게 한다.

### Workspace 후보

SQLite 관리 DB의 active revision, 불변 Snapshot과 파일 저장소, 같은 볼륨의 Staging, 단계별 Transaction Journal, SHA-256, Recovery를 후보로 유지한다. 후보 계약은 `expected_revision` 확인 → staging 쓰기·길이/해시 검증·flush → 불변 파일 승격 → DB 단일 트랜잭션으로 활성 포인터와 인덱스 갱신 대기 기록 → Index 재계산이다. 저널은 작업 ID, 기준/대상 revision, 파일 manifest 및 마지막 내구 단계 기록. 커밋 전 중단은 기존 정상본 사용, 커밋 후 인덱스 실패는 새 정상본 기준으로 갱신 재시도. 자동저장 초안과 명시 저장 revision은 별도 포인터 관리.

| 시나리오 | 후보 처리와 확인 기준 | 이번 결과 |
| --- | --- | --- |
| 저장 실패 | staging 쓰기·flush·rename 및 DB commit 각각 실패 주입. 정상본과 active revision이 일치하며 재시도 시 중복 생성 없음 | 미실행 |
| 강제 종료 | staging 전후, 파일 승격 직후, DB 커밋 전후에서 자식 종료. 재시작 후 DB와 파일 해시가 일치하고 고아 staging 판정 재현 | SQLite 미커밋 종료만 검증 |
| 용량 부족 | 제한량 임시 볼륨에서 파일 쓰기와 WAL 커밋 실패 각각 재현. 정상본 유지 및 공간 확보 후 재시도 가능 | 미실행 |
| 권한 오류 | 읽기 전용 대상 또는 파일 잠금으로 staging/승격 실패 주입. 작업 경로·단계 진단 및 정리 가능 | 미실행 |
| 동시 수정 | 두 프로세스가 같은 기대 revision으로 저장. 한 작업만 커밋되고 오래된 revision으로 덮어쓰기 차단 | SQLite writer 잠금만 검증 |
| Index 갱신 실패 | commit 후 인덱스 갱신 중단. 새 정상 revision 유지, 인덱스 지연 표시, 재시도 뒤 동일 revision 조회 | 미실행 |
| 무결성·복구 | 해시 불일치·누락·저널 재실행 검증. 같은 작업을 반복 재생해도 활성 revision과 staging 상태 일관 | 원본 Crusader 단일 해시 전후 일치. 복구 엔진 미실행 |

실행 기록은 임시 Workspace에서 SQLite WAL 활성화, revision 1 커밋, writer A의 미커밋 revision 2 동안 reader는 1, writer B는 `SQLITE_BUSY`, rollback 뒤 revision 3을 쓰던 자식이 `os._exit(17)`로 종료되어도 revision 1, `integrity_check=ok`다. 조회한 원본 `heroes/crusader/crusader.info.darkest`의 SHA-256은 전후 `6a0be6287e6933c94686846c5058f6f82b961e435cf474ca9d5b252e2ea00010`이었다. 이 결과는 SQLite 프로브 범위에 해당한다.

## 변경 이력

- v1.0 · 2026-12-03 · 실파일 정적 증거 및 SQLite 프로브 최초 기록. ENV-06 설계안 검토 및 후속 실게임 검증에 연결.
