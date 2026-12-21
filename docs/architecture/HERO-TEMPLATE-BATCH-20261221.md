# 영웅 모드 일괄 검사 (2026-12-21)

영웅 제작 틀의 `check`를 사용자 PC에 정리된 모드 자료 전체에 돌린 결과. 읽기 전용, 파일 목록·해시와 글자 파일만 사용, 모드 내용은 저장소에 넣지 않음. 영웅별 표: `hero_template_batch_20261221.csv`.

## 입력
- 다른 모드 수집본 138종(`other_mods2_20261220`: Workshop 6, 노말 모드모음 115, 데오볼렌테 17), 다른 모드 9종 중 seidoreiseijyo
- 오버홀: LLE v1.8.7(03_File_Inventory source=lle + 텍스트), Black Reliquary(inventory_BR + 데이터)
- 원본 대조: DD1 설치본 파일 해시, 원본·공식 DLC 캠핑 스킬 id 80개
- 신규 영웅 74명(노말 52, 데오볼렌테 17, BR 2, LLE 1, Workshop 1, seidoreiseijyo 1). 공식 DLC 영웅(duelist·runaway)은 원본 id라 제외.

## 구성 요소 보유율 (74명)
info 100% · 현지화 100% · 버프 98% · 캠핑 95% · 효과 95% · art·애니메이션·스킨·아이콘·장신구 94% · 업그레이드 93% · fx·소리 90% · 마을 이벤트·보급품 77% · 성향 62% · 파티 이름 29% · 게임 모드별 업그레이드 17%.
필수 후보 7종을 모두 갖춘 영웅 69/74. 나머지 5명 중 4명(nm_047의 arsonist·bombard·salad, dv_013 deovolente)은 info만 있는 **다른 영웅 모드용 패치**로 보임, 1명(nm_109 ushiro)은 업그레이드 트리 없음.

## 검사 결과
| 코드 | 수준 | 건수 | 영웅 수 | 뜻 |
|---|---|---|---|---|
| camping_shared_skill | 정보 | 170 | 51 | 공용 캠핑 스킬(encourage 등)을 같은 id·`hero_classes:[새 영웅]`으로 다시 적음. **공식 Fire's Edge duelist와 같은 방식** → 정상 기법으로 재분류, 틀에도 반영 |
| mode_upgrades_missing | 정보 | 56 | 56 | 광휘·피의 달·NG+ 업그레이드 없음 |
| attached_field | 경고 | 51 | 22 | `"값".필드`처럼 띄어쓰기 누락. 게임은 읽을 수도 있으나 오타 후보 |
| shared_overwrite | 경고 | 48 | 37 | 원본 공용 목록 통째 덮어쓰기(대부분 `colours/base.colours.darkest`) |
| xml_syntax | 경고 | 29 | 6 | string_table.xml 문법 오류(깨진 주석 `<!-------` 등) → 번역 빌드 실패 가능 |
| syntax_warning | 경고 | 13 | 4 | 엄격한 문법으로 못 읽은 줄(`####` 주석, JSON 내용을 담은 `.buffs.darkest` 파일 등) |
| info_only_patch | 정보 | 4 | 4 | info만 있음(패치 추정) |
| unread_name | 경고 | 2 | 2 | `*.trait_library.override.json` — exe 탐색 규칙 `.*trait_library.json`에 안 맞아 읽히지 않을 가능성 |
| parse_error | 오류 | 2 | 2 | 같은 두 파일의 JSON 끝 쉼표(엄격 JSON 기준) |
| skill_without_art | 경고 | 1 | 1 | info 스킬이 art에 없음(nm_095 omenseeker `undercut`) |

## 이번에 고친 규칙
- 여러 줄로 나눈 레코드(`.enter_effects ...`로 시작하는 다음 줄)는 이어 붙여 읽음 → 거짓 오류 1,304건 제거.
- 대문자 영웅 id(예: Scourge)와 트리 id 비교는 대소문자 무시 → 거짓 경고 533건 제거. 새로 만들 때만 소문자 규칙.
- 문법 검사는 그 영웅의 파일만(영웅 폴더 또는 이름에 영웅 id) → 같은 모드의 몬스터 파일 제외.
- 공용 캠핑 스킬 재정의는 경고→정보(공식 DLC 근거). 기준 영웅에서 만들 때 공용 스킬도 같은 방식으로 복사.
- 새 규칙: info만 있는 패치, 읽히지 않는 성향 파일 이름.

## 한계
- 게임 안 동작 미확인: 공용 캠핑 스킬 직업 목록 합치기, `.override.json` 무시, 끝 쉼표 허용 여부.
- PBD·Nightmare·KCC·Sunward·Vermintide 오버홀은 이 입력에 영웅 원문이 없어 제외(분류 결과상 새 영웅 없음 또는 미확보).
