# DD1 분야별 제작 가이드 및 기술 도구 추가 탐색 v0.1

2026-12-09 KST / DOCUMENTARY_DISCOVERY / IMPLEMENTATION_NOT_RUN. 기존 MR-01~17 및 V4-2 인계 Rev.2 보완. 아래 MR-18~35는 참고자료 색인 ID로만 부여하며 신규 SDD 요구사항/AC/TV ID가 아니다. 웹 페이지는 캐시 시점의 본문 또는 검색 결과를 확인했으며 최신 설치 환경에서의 지원/실행은 미검증.

| ID | 우선순위 | 자료 | 확보 수준 및 활용 |
| --- | --- | --- | --- |
| MR-18 | P0 | [o'nite — List of all Effects, Buffs and Skills parameters](https://steamcommunity.com/sharedfiles/filedetails/?id=1095670238) | 본문 확인. 2017-07-30 게시, 2025-04-21 갱신. 수동 데이터 마이닝 목록. Effect/Combat Skill/Buff stat/rule/duration/source/Trinket trigger 등; 후반 미완성 명시. GR02/03/04/06/08/10 및 Ode87행 비교 후보, 엔진 완전 목록 아님 |
| MR-19 | P0 | [sasiji — Custom Tooltips Basics](https://steamcommunity.com/sharedfiles/filedetails/?id=2748453292) | 본문 확인. 2022-02-10 게시, 2026-03-02 갱신. Buff/Effect/XML 연결 및 장신구의 Buff/XML, upgrade_discount/quirk_tag_evolution_duration 우회, %% 포맷·127자 제한 제작자 주장. 최신 description_tooltip_id와 비교. 수치0 효과/문자열 제한 및 crash 주장은 현재 엔진 검증 필요 |
| MR-20 | P1 | [How to create your own character classes](https://steamcommunity.com/sharedfiles/filedetails/?id=660036889) | 본문 확인. 오래된 파일 구조 가이드, 저자도 필수 파일 불확실 명시. 원본 덮어쓰기를 권하는 절차는 채택 금지; Workspace/Export 사용 |
| MR-21 | P1 | [FMOD Resources](https://steamcommunity.com/app/262060/discussions/4/4031350196528941251/) | 토론 본문 확인. Red Hook 오디오 자료와 TheAwkwardHeady 상세 문서 연결, 외부 자료 자체 미확보 |
| MR-22 | P1 | [Implementing sounds to your skills](https://www.nexusmods.com/darkestdungeon/mods/593) | 본문 확인. skill ID/Bank/event 구성 및 복수 bank 등록 참고, 템플릿 미다운로드 |
| MR-23 | P0 | [Red Hook — Animating Sprites](https://steamcommunity.com/groups/dd-workshop/discussions/0/135514800409348324/) | redhookjohn 2017-04-18 게시 및 RedHookBrooks 2017-05-10 편집 답변 직접 확인. 당시 Spine C++ runtime + custom binary reader, editor2.1.27, atlas 4096x4096/POT OFF 권장, PNG명 일치. 역사적 개발자 설명; 모든 2026 skel/atlas에 필수 제한으로 확정 금지 |
| MR-24 | P1 | [Spine 공식 포럼](https://en.esotericsoftware.com/forum/d/8939-darkest-dungeon-modding) | 본문 확인. 2.1.27 롤백 안내 및 2015 버전, 업데이트 중단 설명. MR-23을 인용하므로 독립 엔진 검증 아님 |
| MR-25 | P1 | [MonteePoke — Creating animations without Spine](https://steamcommunity.com/sharedfiles/filedetails/?id=2200465472) | 본문 확인. DragonBones + 변환기, atlas/png/skel 연계, 슬롯/attachment 문제 및 scale 손실 보고. 기술 비교용, 도구 실행/배포 권리 미검증 |
| MR-26 | P1 | [KaoTheCow — Editing and Viewing SKEL Files](https://steamcommunity.com/sharedfiles/filedetails/?id=2129596601) | 본문 확인. SpineConverter2.1.27, SKEL↔JSON 및 SkeletonViewer2.1.25/Java/libGDX1.4.1 제작자 사례. round-trip 및 렌더 정확도 미입증; 외부 바이너리 실행 금지 |
| MR-27 | P0 | [Spine Runtime License](https://esotericsoftware.com/spine-runtimes-license) | 벤더 본문 확인(페이지 표시 2025-04-05). 현재 계약 및 실제 채택 버전의 라이선스 재검토 전 런타임 코드 도입/배포 금지. 법적 승인 아님 |
| MR-28 | P0 | [syrinka/darkest-parser](https://github.com/syrinka/darkest-parser) | README/API 예제 확인. parse/unparse, find/finditer, 비인용 target literal 및 배열 예제. 원문 주석/중복/공백/비정상 토큰 보존, 라이선스 및 실제 tests 미검증 |
| MR-29 | P1 | [LeoVen/darkest-stagecoach](https://github.com/LeoVen/darkest-stagecoach) | README 및 MIT 표시 확인. root_finder/mod_reader/parser/xml_parser/img_compr/mod_parser 구조 비교 후보, 구현·권리 전수 검토 미수행 |
| MR-30 | P1 | [awlsn/darkest-editor](https://github.com/awlsn/darkest-editor) | README 및 MIT 표시 확인, 장신구/Buff 편집기. client/server 구현 미검토 |
| MR-31 | P1 | [Koella1337/Class Creator](https://github.com/Koella1337/Darkest_Dungeon_Class_Creator) | 검색 결과에서 info 생성 기능 확인, 본문 접근 실패. 구현/라이선스 미확인 |
| MR-32 | P1 | [IlyaKhml/DDMT](https://github.com/IlyaKhml/DDMT/blob/main/docs/en/README.md) | README 확인. XML 번역, LOC2 생성/교체 설명. 외부 번역 API 및 원본 쓰기 위험, compiler 경로/권리/포맷 미검증. 단일 XML 권장은 프로젝트 규칙 아님 |
| MR-33 | P1 | [BzhChara Save Editor](https://github.com/BzhChara/darkest_dungeon_save_editor) / [content-save-rules](https://github.com/BzhChara/darkest_dungeon_save_editor/blob/master/docs/content-save-rules.md) | 검색 결과에서 DLC/모드/현지화/Save 연결 설명 확인. 본문 열람 실패. 커뮤니티 구현 주장, A06/A05 근거 후보로만 등록 |
| MR-34 | P0 | [Sherin's Modding Resources](https://drive.google.com/drive/folders/15B96KBVdcquUzBz_T89PmEPGYQmVUxFc) | Sherin's Modding Notes 본문에서 blank/template 폴더 링크 확인, 폴더 본문 접근 실패. 사용자 제공 시 파일 목록·구조·버전·권리 검토 후 신규 콘텐츠 생성 참고 |
| MR-35 | P1 | [TheAwkwardHeady FMOD 가이드](https://docs.google.com/document/d/14zyhOVXPQgXt8Ie9x0pNyyrcsTKIDeFjRD9Xo88CCnU/edit) | MR-21 토론에서 연결 확인, 문서 본문 접근 실패. FMOD event/Bank/GUID·오디오 등록 참고 후보 |

Steam 페이지 일부는 삭제/비호환 표시가 함께 반환된 캐시 본문이다. 자료의 현재 공개 상태나 모든 빌드 호환성은 확정하지 않는다. MR-18~35 18개 자료 중 본문/README/토론 확인 14개, 검색/연결만 4개(MR31/33/34/35). 원문 전체 저장·외부 소스/바이너리 다운로드 및 실행 없음. 외부 코드 도입은 별도 라이선스/보안/검증 전 금지.

## 공통 분석 연결
1. GR02/03/04/06/08: MR18 매개변수 표와 GR 관측 카탈로그 및 Ode87을 토큰/타입/대상별 대조. 기재만으로 필수/기본값/허용 범위/엔진 동작 단정 금지.
2. MTL/모드 생성/Localization: MR19의 기존 툴팁 우회와 2026 description_tooltip_id를 구분. KCC의 0 amount 표시 후보 및 LLE 진화 조건의 실제 효과와 설명 분리.
3. A03/스킨: MR23~27 및 기존 DDTools/SkinPacker와 실제 2.1.08/2.1.27 등 표본을 대조. Skeleton 구조 검증과 렌더·UV·mesh·round-trip·라이선스 검증 독립.
4. A04/A05/A06: MR28~33의 도구 설계 후보만 참조. source precedence/manifest/LOC2/DSON은 기존 위험과 실제 gate 유지. 기존 P05 공식 매니저 guide 본문 미확보.
5. V4-2: MR34 제작용 템플릿 및 MR35 오디오 문서를 가능한 경우 DOCX/PDF/ZIP 등으로 확보, 기존 설치본 누락 자료와 병행. 던전·골동품·기벽·장신구의 별도 최신 전문 가이드는 이번 범위에서 추가 확증되지 않음. MR01/03/07 및 실제 BM/Workshop 자료 재사용.

새 정식 요구사항, 제품 코드, 실제 실행/검증 승격 없음. Notion Master와 V4-2 인계에 참고자료만 추가, GitHub PR54 docs branch, main 미병합. 기존 GR/생성 규격/MTL/AMM/BM 공통 참조 유지.