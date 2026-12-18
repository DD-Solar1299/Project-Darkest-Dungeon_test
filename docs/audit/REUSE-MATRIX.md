# ENV-04 재사용 후보

Viewer 기준 `c41a9adb7faf9d1c6921ed5b86ad15f25725bb28`, 참조 Source-code 기준 `ab7b2553bb513b2f93c8451bd10dc541cc3262fb`. 경로의 `DDTools/`는 Source-code의 `스킨테스터, 효과검색기 소스코드 DDTools_Source_0.2.0/`를 뜻한다. `SP/`는 `SkinPacker-main/skinpacker/`를 뜻한다.

[REF-HERO-REUSE-001](https://app.notion.com/p/424c68f5db4c81e3bc95c3b2a887bd77)은 9개 파일 후보와 REUSE/ADAPT/REWRITE/REFERENCE/EXCLUDE/PENDING 판정 기준을 제공한다. Notion 기준선·연결 원문과 이 재사용 문서에서 REF-01~18의 공식 번호별 정의를 확인하지 못했다. **REF-01, REF-02, REF-03, REF-04, REF-05, REF-06, REF-07, REF-08, REF-09, REF-10, REF-11, REF-12, REF-13, REF-14, REF-15, REF-16, REF-17, REF-18은 공식 매핑 미검증**으로 남긴다. 아래 18개 행은 실제 코드 위치로 식별한 이번 감사의 후보이며 공식 번호를 부여하지 않았다.

| 파일·함수 또는 클래스 | 입력 → 출력 및 Viewer 접점 | 판정과 전제 | 테스트 증거 |
| --- | --- | --- | --- |
| DDTools 양쪽 `installation.py::game_root/discover_games` | 설치 힌트·환경·Registry·VDF → 설치 후보, `SourceDiscovery.find_game_root` | ADAPT. 중복본 통합, canonical path 및 SourceID, 다중 설치 처리 | Skin Tester 설치 15/15. 실제 플랫폼 설치 미검증 |
| `SP/core/paths.py::parse_library_folders/detect_paths` | Steam VDF·appmanifest → 게임 및 Workshop 후보 | ADAPT. DDTools와 필수 폴더 및 라이브러리 우선순위 조정 | SkinPacker `test_paths.py`, 실제 Workshop 미검증 |
| DDTools Skin Tester `assets.py::Catalog.scan/discover` | provider 경로 → actor 목록·원본 경로 | ADAPT. 여러 출처·동일 ID 보존 및 파일 경계 검사 | 설치 테스트 범위 외 |
| DDTools Skin Tester `assets.py::darkest` | info/art 텍스트 → 종류·필드·행·경로 | REWRITE. escape·여러 행·오류 보존을 공통 파서와 맞춤 | 전용 스위트 미확인 |
| DDTools Skin Tester `assets.py::Catalog.load_actor/make_resource` | actor·변형·skin → 스킬 및 skel/atlas/PNG/FX 리소스 | ADAPT. 원문 art 키와 증거만 사용하고 휴리스틱 분리. `PathResolver`에 대응 | 실물 영웅/모드 미검증 |
| DDTools Skin Tester `spine21.py::Reader/inspect` | skel 바이트 → bones·attachments·animation | ADAPT. `SpineMetaParser.inspect`에 범위 제한, 버전과 fixture 확인 | 실제 Spine 및 손상 입력 미검증 |
| DDTools Skin Tester `assets.py::parse_atlas` | Atlas 텍스트 → pages·regions | ADAPT. 멀티페이지, 회전·trim, 누락 페이지 및 경로 정책 필요 | Atlas 재생 미검증 |
| DDTools Skin Tester `web/renderer.js::Pose/geometry/atlasUV/GLRenderer` | skeleton·atlas·texture → WebGL 포즈 | PENDING. RuntimeAdapter 경계, 렌더러 출처 및 재생 충실도 확인 | JS 모듈 구문 통과 |
| DDTools Skin Tester `web/app.js::resolve/playSkill/advance` | UI·애니 이름 → 트랙 및 FX 재생 | REFERENCE. 시간 기반 재생 참고, 별칭 판단과 UI를 서비스에서 분리 | JS 모듈 구문 통과 |
| DDTools Skin Tester `save_reader.py::decode` | Save bytes → 근사 구조의 dict | PENDING. 손상 데이터·타입·프로필·포맷 권리 확인 | DSON 전용 테스트 미확인 |
| DDTools 효과검색기 `indexer.py::fields_of/buff_objects` | 텍스트 → 효과 필드·JSON buff 및 오프셋 | ADAPT. 공통 파서·진단·원문 보존 검토 | `test_indexer.py` 포함 Windows 백엔드 26/26 |
| DDTools 효과검색기 `indexer.py::Index.add/search/detail/references` | 파일·라인의 행 → 검색·복수 정의·참조 후보 | ADAPT. revision과 안정 RecordRef 도입, 문자열 일치를 관계 후보로 제한 | 같은 백엔드 증거 |
| DDTools 효과검색기 `desktop_app.py::SearchPane/ResponsiveSearchArea`, `file_opener.py::open_data_file` | 검색 이벤트 및 파일 선택 → Tk 화면·외부 편집기 | REFERENCE. 탐색 흐름 참고. 원본 편집기 직접 실행 경로는 제외 | Windows GUI 3/4, Linux 표시 환경 미검증 |
| `SP/core/scanner.py::WorkshopScanner/_EffectiveFilePolicy/_VanillaFileIndex` | Workshop·바닐라·modfiles → 분류·후보·이슈 | ADAPT. 동일 ID 출처 보존, 공식 로드 순서와 후보 비교 구분 | `test_scanner.py` 포함 77/77 |
| `SP/core/slots.py::SlotAllocator.assign/conflicts` | 후보·슬롯 예약 → 할당·충돌 | ADAPT. 패키징 슬롯과 영웅 기본 스킨 규칙을 별도 유지 | `test_slots.py` 포함 77/77 |
| `SP/core/safety.py::is_linklike/is_within/safe_relative_path` | 경로 → linklike·포함·상대 경로 판정 | ADAPT. 공통 경계 검사에 맞추고 복사 도중 경로 변경과 Windows junction 실제 환경 확인 | scanner/builder/paths 스위트에 간접 포함 |
| `SP/core/cache.py::ScanCache.save/load` | source path와 ScanResult → 캐시 JSON | REFERENCE. 캐시는 폐기 가능. Workspace revision·복구 계약과 구분 | Linux 및 최신 Windows 77/77. 초기 Windows 경로 표기 실패 |
| `SP/core/builder.py::SkinPackBuilder.build/recover_incomplete/_write_project_xml/_write_modfiles` | 패키징 계획 및 소스 파일 → staging·manifest·설치/복구 | REFERENCE. game/mods 쓰기 진입점 배제. Workspace 기준으로 트랜잭션 재설계, 게임 인식 확인 | `test_builder.py` 포함 77/77. 실제 게임 인식 미검증 |

## 라이선스 증거

사용자가 밝힌 제작자 재사용 허가는 후보 평가의 전제다. 배포물별 제3자 권리 확인은 별도다. SkinPacker의 `THIRD_PARTY_NOTICES.md`는 Windows 배포본의 CPython PSF, PySide6·Shiboken·Qt LGPL-3.0-only, PyInstaller GPLv2+ bootloader 예외를 명시한다. DDTools의 각 `licenses/`는 Python, Tcl/Tk, PyInstaller 문서를 포함한다. `save_reader.py`가 인용하는 robojumper DSON 문서와 Spine/Atlas 구현의 출처, 실제 재배포 구성, 게임·Workshop 에셋 권리는 이 감사에서 확정되지 않았다. 저장소에 포함된 EXE·pyc는 재사용 후보에서 제외했다.

재현·정확한 실패 사례는 [ENV-04 테스트 증거](ENV-04.md#실행-증거)를 참조한다.
