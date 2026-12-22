# 영웅 제작 틀 (요구사항 2 · V2 모드 제작) — 2026-12-21

새 영웅 모드의 **파일 묶음 틀 + 항목 설명**. 영웅 제작 마법사 화면의 바탕이다.

## 근거
- 모딩 기법 정리 4절 "새 영웅 구성 요소"(새 영웅 83명, 모드 161종): Viewer `claude/project-thread-jujzxx` `docs/architecture/Modding-Techniques-20261221/`.
- 공식 DLC 영웅 경로(musketeer·flagellant·shieldbreaker·duelist·runaway): `DD1_in_frame_support_catalog_20261219.json`의 경로·필드 집계.
- 출력 규칙(모딩 기법 5절): 새 항목은 새 ID 폴더·접미사 추가형 파일, 원본 공용 목록 덮어쓰기 금지, 원본과 같은 사본 제외.

## 구성
| 파일 | 역할 |
|---|---|
| `src/dd_viewer/shared/models/hero_template.py` | 구성 요소 17종 목록(필수 후보 7종, 비율, 설명, 출력 경로, 감지 규칙), 원본·DLC 영웅 id 20개, 모드 영웅 id 68개 |
| `src/dd_viewer/backend/services/modding/hero_template.py` | `plan`(파일 묶음 만들기) · `check`(기존 영웅 모드 검사) · `write`(빈 새 폴더에만 쓰기) · `COMMANDS` |
| `scripts/hero_template.py` | 같은 명령의 명령줄 실행기 |
| `tests/unit/test_hero_template.py` | 합성 데이터 시험 18개 |

## 명령 (공통 주소/명령 계층에 그대로 등록할 이름)
| 명령 | 접근 | 내용 |
|---|---|---|
| `mod.hero_template.catalog` | 읽기 | 구성 요소 목록·설명·기본 선택 |
| `mod.hero_template.plan` | 읽기 | 영웅 id·제목·선택 요소·기준 영웅 → 파일 목록과 내용, 알림 |
| `mod.hero_template.check` | 읽기 | 폴더 목록·내용 → 요소별 있음/없음, 경고, 출력에서 뺄 원본 사본 |
| `mod.hero_template.write` | 승인 쓰기 | 계획을 빈 새 폴더에 씀(앱 화면 승인 필요) |

화면 주소: `dd1://hero.settings?new=hero` (2026-12-22 이동, 아래 절).

## 만드는 방식
1. **기준 영웅에서 만들기(권장)**: 원본 영웅(예: crusader)의 info·art·업그레이드(+모드별)·전용 캠핑 스킬을 읽기 전용으로 받아 id만 바꾼다. `crusader` → 새 id, 단어 경계 기준(`fcrusader` 같은 다른 id는 안 바꿈). 캠핑 스킬은 그 영웅 전용(`hero_classes == [기준]`)만 새 파일로 옮긴다.
2. **기본 틀**: 기준 영웅 자료가 없을 때 관측 필드로 만든 시작 파일. 형식 후보이며 게임 실행 미확인. 죽음의 문턱·id_index·태그는 넣지 않는다.
3. 그림·애니메이션·아이콘·소리는 만들지 않고 넣을 경로만 체크리스트에 적는다.

## 검사 항목 (`check`)
- 필수 후보 누락(info·art·anim·icons·upgrades·camping·loc), 게임 모드별 업그레이드 누락(정보)
- 원본 공용 목록 통째 덮어쓰기(trait_library·default.camping_skills·base.buffs·base.effects·base.colours)
- id 규칙 위반·원본/DLC id 사용(오류), 다른 영웅 모드 id 재사용(경고)
- info 스킬 id ↔ art 스킬 id 불일치, 업그레이드 트리 id 접두사 불일치
- .darkest·JSON·XML 문법 오류, 원본과 같은 사본(출력 제외 목록)

## 실데이터 대조 (2026-12-21, 사용자 PC 읽기 전용)
표본: 영웅 모드 "Eos_Fantasi 1.31"(영웅 id `fantasi`). 파일 목록 전체와 글자 파일 12개만 읽음(내용은 저장소에 넣지 않음).
- 검사 결과: 17개 요소 중 15개 있음. 없음 = 게임 모드별 업그레이드, 파티 이름. 문법 오류 0, info↔art 스킬 불일치 0.
- 경고: `colours/base.colours.darkest` 통째 덮어쓰기(공용 목록). 캠핑 스킬 파일에 원본 공용 스킬 id(encourage·first_aid·pep_talk)를 `hero_classes: [fantasi]`로 다시 정의 → 엔진이 합치는지 바꾸는지 미확인, 검사 규칙 `camping_id_redefined`/`camping_id_unprefixed`로 표시.
- 틀 보정(이 표본 근거): 스킨 폴더 대문자 `_A~_D`, 그림 png는 스킨 폴더 `anim/`에·skel/atlas는 `heroes/<id>/anim/`에, 동작 `idle`·`sk1~sk7`, art의 무기·방어구 `.icon "eqp_weapon_N.png"`, 업그레이드 트리 `is_instanced`·`tags`·이전 단계 연쇄 조건, 캠핑 `configuration`, 죽음의 문턱 표준 버프 id, id_index 4000 이상, 소리 `audio/secondary_banks/`, 캠핑 아이콘 `raid/camping/skill_icons/`, project.xml `Tags`·버전 필드.

## 상태
- 구현 완료: 목록·plan·check·write·명령줄. 합성 시험 통과.
- 실데이터: fantasi 1종 check 완료(위 절). 미검증: 기본 틀의 게임 실행, 여러 영웅 모드 일괄 check.
- 다음: 모드 생성 화면(마법사) 연결, 공통 명령 계층 등록, .loc2 빌드를 번역 기능과 연결.

## 일괄 검사
신규 영웅 74명 결과와 규칙 보정: `HERO-TEMPLATE-BATCH-20261221.md`.

## 시험 영웅 (2026-12-22, 2단계)
- 개인 시험용 그림 빌리기: `plan ... --base crusader --game <게임 폴더> --borrow-art`. 기준 영웅 폴더(`heroes/<기준>/`)의 그림·skel·atlas·fx와 전용 캠핑 아이콘(`camp_skill_<id>.png`)을 새 id 이름으로 복사하고, .atlas 첫 줄 png 이름도 바꾼다. 원본 그림이 들어가므로 저장소·공유 금지(묶음은 사용자 개인 시험용).
- 보정: 기준 영웅에서 만들면 anim·fx 경로를 art.darkest의 `.anim`·`.fx`·`.targfx`·`.targheadfx` 값에서 뽑는다(sk1~7 대신 attack_sword 등). 피의 달 비용은 `dlc/580100_crimson_court/features/crimson_court/modes/bloodmoon/`에서도 찾는다. 소리 구성 요소를 고르지 않으면 `/char/<종류>/<기준>_...` 소리 이벤트는 기준 영웅 것을 그대로 쓴다(새 bank가 없으므로). 캠핑 아이콘 경로는 실제 캠핑 스킬 id로 적는다.
- 시험 묶음 `testknight`(성기사 기준, 구성 요소 10종): 글자 파일 10 + 빌린 그림 137, 직접 준비할 파일 0, 자체 check 오류·경고 0(정보 3 = 공용 캠핑 스킬). 게임 안 실행은 사용자 확인 대기(미검증). 알려진 한계: 이름은 .loc2가 없어 키로 보일 수 있음.

## 영웅 제작 마법사 화면 (2026-12-22, 3단계)
- (2026-12-22 정정: 영웅 설정으로 이동 — 아래 절)
- 화면 순서: 1 기본 정보(id 즉시 검사) → 2 기준 영웅·게임 폴더·그림 빌리기 → 3 구성 요소(★ 필수 후보) → 4 미리보기(파일·출처·검사 결과) → 5 만들기(새 빈 폴더, 덮어쓰기 없음) → 만든 폴더 검사.
- 명령 계층: `hero_template_io.HeroTemplateService` + `COMMANDS` 5개(`mod.hero_template.catalog/check_id/plan/check` = read, `write` = approved_write). 인자는 JSON 값(경로는 문자열). 화면·명령줄이 같은 객체를 쓰고, API/MCP 노출은 API 작업에서 이 표를 등록한다.
- 보호: 게임 폴더(mods 포함)와 그 Steam 라이브러리(Workshop 포함), 앱이 넘긴 보호 폴더 안에는 만들지 않는다.
- 가정: 공통 명령 레지스트리가 아직 코드에 없어 COMMANDS 표로 이름·접근 등급을 정의했다. 검사 결과 문구는 한국어(서비스 문구)만 있다. Alpha 언어 묶음의 다른 언어(중·프 등)는 영어 문구로 채웠다.

## 위치 정정 (2026-12-22)
- 근거: REQ-HERO-SETTING-001(Confirmed) SET-01/02 — 신규 영웅 제작(마법사·ID 검사·참조 복사·검증)은 **영웅 > 영웅 설정** 책임, 영웅 설정은 직접 패키징하지 않음. **도구 > 모드 생성**은 여러 모드·영웅 통합, 의존성·충돌, 최종 메타데이터(사용자 2026-12-22: 각 대분류 설정에서 만든 모드들을 합치고 필요한 기능을 넣는 곳). 모드 출력은 **데이터 파일 > 모드 내보내기**(data.export), 도구 > 문서 내보내기(tools.document_export)는 문서용.
- 변경: 마법사를 영웅 설정의 마지막 탭 "새 영웅 만들기"로 이동(기존 탭 순서 유지; 영웅 설정 화면이 없는 구성에서는 단독 표시). 주소 `dd1://hero.settings?new=hero[&id=..&base=..]`. `tools.mod_builder`는 다시 구현 예정 상태(통합 기능 자리, 병합 패치 연결 예정). 명령 5개는 그대로.
- 가정: 작업공간 전달(SET-08)이 연결되기 전까지 "만들기"의 새 빈 폴더 출력을 기본 내보내기 경로로 본다.

## 번역 파일 (2026-12-22)
- 키 정정(게임 heroes.string_table.xml 성기사 관측): 무기·방어구 `<id>_weapon_N`/`<id>_armour_N`(이전 `str_inventory_title_...`는 틀림), `upgrade_tree_name_<트리 id>`, 이동 스킬 `combat_skill_name_<id>_move` 추가.
- 기준 영웅을 고르면 게임 `localization/heroes.string_table.xml`에서 그 영웅 문자열(모든 언어, 클래스별 대사 `+` 키 제외)을 id만 바꿔 복사, 영웅 이름은 표시 이름으로.
- 만들기(write)가 string_table.xml 옆에 언어별 `<id>_<언어>.loc2`를 만든다(backend/localization/loc2.py, PR 14). 실데이터: 성기사 기준 12개 언어 .loc2, verify IDENTICAL 12.
