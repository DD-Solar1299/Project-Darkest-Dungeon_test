# GR-01~12 기반 모드 생성 데이터 규격 및 유효성 검증 v0.1

2026-12-09 KST / Draft / STATIC_AUTHORING_REFERENCE_WITH_OPEN_RUNTIME_GATES

## 1. 목적 정정

원본 게임 데이터 전수 분석이 최종 목적이 아니라, 모드 생성에 필요한 데이터 규격·필드·참조·파일 구성·유효성 및 실제 게임 적용을 확인하는 것이 목적이다. LIB-DD1-RULES-001 v1.0은 원본 근거판으로 보존하고 이 문서에서 생성용 규격을 관리한다. 기존 SDD/Plan/Tasks/REQ/AC/TV/제품 코드/필수 계산·Export 게이트는 변경하지 않는다. 원본 및 실제 Save는 읽기 전용. MC/R/ST는 연구용 식별자이다.

## 2. 재검수 및 새 근거

- 제공 ZIP 15개에서 .json/.darkest/.csv/.xml 839개 멤버 바이트 직접 확인, 해시 기록. UTF8 텍스트837, DSON2. 그중 생성 관점 JSON121 및 .darkest632파일을 398개 파일군·레코드 범위로 정리한 필드 관측표 1,911행. 원시 타입·배열 원소·숫자 관측 범위·존재율·토큰 수·반복·출처 기록. 관측 공통 필드는 엔진 필수와 다르며 범위는 허용 상하한 아님.
- v1.0 참조 예외366 재분류: 정의 미확보162, Prop22, 상이한 중복2, 동일 중복32, 문맥126, 가중치0 미발견2, 역사20. 신규 미발견 대상(가중치0 포함) 68개 이름에 대해 837 텍스트 전체 검색, 909개 행 기록. 7개 동명 Brain 후보는 몬스터 파일의 참조로서 Brain 정의 아님. 문자열 검색은 의미/타입별 완전 파서를 대체하지 않는다. 기존 구조 예외49행은 원시 근거 보존 및 생성 대응 기록.
- DSON: maps 7개, modes NG+ 맵 및 starting_save/persist.map.json 2개, shared/hero/backer_heroes.json 1개. 10/10 구조 통과, 물리 파일 10,646 필드 발생(동일 town_invasion_0.dm 포함). 헤더, 블록 경계, Meta1 부모·직접/전체 자식수, Meta2 offset·name hash 검증. primitive 타입, embedded binary, 좌표/배치 의미, round-trip, 실제 적용 미검증. Backer 영웅의 통제된 모집 시험은 문헌 사례이며 아직 실행하지 않음.
- Localization XML10개 parse 성공, EN 고유9,273/KO9,274. EN-only0, KO-only str_achievement_description_COM12. 언어+키 반복4,314(같은 파일, dialogue4,264/miscellaneous50) 대사 등 다중 후보 유지, 단순 중복 오류 아님. hero_class_name_crusader, combat_skill_name_crusader_smite, str_quirk_name_tough, str_inventory_title_trinketcrow_wingfeather 확인. musketeer 및 8개 quest curio 현지화는 게임 정의 대체 불가. LOC2 컴파일/표시 미검증.
- 기존 미발견 Effect108(46 이름), Brain12(7 ID), encounter8/loot18/quest curio8, 총사7, StealthedCrit Buff1 합162. Prop22 별도. DLC/실제 모드/props 원본 확보 전 미해결. QUIRK_in_camp_HPRECOVERY_D -.1/-.2 참조2, TB_DMG_B_2_H/L 동일 중복 참조32는 실제 winner 미확정. 원본 자동수리 또는 dummy 정의 생성 금지. J weight0, BLUEPRINT zero sum, target 필드 붙음, Wicked Surge duration 반복, duplicate comment, excessCritMult/exessCritMult 등도 보존.

## 3. 생성 규격 근거 구분

USER_REPORTED: 기존 GR-LAB v0.1 5개 기본 HP/DMG와 A 단일 HP+10% 사용자 보고. DOCUMENTED: [공식 2016/2017 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757) 및 명시 문헌. OBSERVED: 실제 제공 파일 구조/타입/수치. TOOL_CONSERVATIVE: 연구용 생성 안전 규칙(엔진 강제 제한 아님). UNKNOWN/REVIEW: 생략·기본값·범위·실제 동작·병합·특수 상태. 신규 지원 프로필은 원본 donor 필드를 보존한다. 필수·선택/최소·최대는 실제 omission 및 경계 시험 없이는 확정하지 않는다. 공식 문헌의 스킬 Effect 최대4와 제공 원본 5개 사례가 다르므로 5개는 REVIEW. Effect Base 1189 중 name/target1189, chance1177, duration480. 생략 시 기본값 미확인. Buff 공통8/2022, duration96. 장신구7/490, 기벽15/170 공통 관측. 클래스 id_index 제공15개 0~14(전체 활성 모드 고유성 별도).

## 4. GR별 생성 파일 및 검증

| GR | 주요 생성 파일/레코드 | 검사 및 조건 |
| --- | --- | --- |
| 01 | heroes/{class}/{class}.info.darkest | 무기/방어구·HP/DMG·저항 단위, 기존 rank 보존; 신규 클래스 고유 ID 및 id_index, art/리소스/스킬/강화/모집/현지화 |
| 02 | hero/monster skill | class+skill+level, launch/target, signed hero % vs monster pair, move/mode/limit, art/effect refs |
| 03 | effects/{prefix}.effects.darkest | effect: 태그, name,target, explicit chance/action/hit/miss/queue/duration, Buff와 소비자 |
| 04 | shared/buffs/{prefix}.buffs.json | buffs[] id/stat_type/stat_sub_type/amount/remove_if_not_active/rule_type/is_false_rule/rule_data. duration/duration_type/clear/remove flags 조건부 보존. signed amount, 타입 및 조건 조합 |
| 05 | upgrades/heroes/{class}.upgrades.json 및 upgrades/building/{building}.upgrades.json | tree+code, currency, predecessor closure/cycle, rank vs code |
| 06 | trinkets/{prefix}.entries.trinkets.json 및 raid/camping/{prefix}.camping_skills.json 후보 | 장신구 id/buffs/hero_class_requirements/rarity/price/limit/origin_dungeon. icon/LOC2/acquisition, 세트 DLC 필요. 야영 id/level/cost/use_limit/effects/hero_classes/upgrade_requirements |
| 07 | shared/quirk/{prefix}.quirk_library.json 후보 | 현재 15 공통 필드 보존, bool/weight/분류/Buff/상호배제/태그, 획득 경로 및 현지화 |
| 08 | raid/ai/base.monster_brains.json 또는 prefix 후보; shared/rules.json | id와 4개 그룹, type-specific data, signed AI weight, actor skill/cooldown, mode context |
| 09 | inventory/*.darkest, loot/loot.json 또는 prefix 후보, curios/curio_type_library.csv·curio_props.csv | type+ID, loot ID+difficulty+dungeon, entry type/chances/data, nested refs, 19열 CSV, weight vs 표시 확률, 도구/Prop/아이콘 |
| 10 | monsters/{family}/{actor}/{actor}.info.darkest 및 art; dungeons/{region}/{region}.{difficulty}.mash.darkest 또는 prefix 후보; quest/map | monster size/id/brain/skill/Effect/Loot, order/repetition, condition vs weight, 일반 4-slot 안전 기준. .dm 생성은 typed/official compiler 검증 필요 |
| 11 | campaign/town/buildings/{building}/{building}.building.json, town_events/*.town_events.events.json, quest/provision | 비용/화폐/강화·이벤트 action refs·조건, 요구조건 및 실제 발생·효과 |
| 12 | project.xml, modfiles.txt 후보, 상대경로 payload, localization/{prefix}.string_table.xml→LOC2 | path/manifest/중복, 실제 등록/우선권/병합, compiler, DLC/mode/활성 profile. DSON 편집 차단 |

23개 생성 유형 레시피, 14개 레코드 계열 안전 유지 프로필, 25개 검증 기준을 로컬 CSV로 작성. 같은 상대경로 변경과 새 prefix 등록을 분리. [커뮤니티 prefix/Backer 사례](https://steamcommunity.com/sharedfiles/filedetails/?id=2918752848), [DSON 구조 문헌](https://github.com/robojumper/DarkestDungeonSaveEditor/blob/master/docs/dson.md), [트링켓 prefix 사례](https://steamsolo.com/guide/darkest-dungeon-36/)는 참고이며 로더 동작 전체를 검증하지 않는다. 클래스/스킬/퀘스트/신규 데이터/특수 모드는 실제 소비자와 의존성까지 확인. 원시 숫자나 ID 문자열만 맞는 것으로 완료 금지.

## 5. 유효성 검사 실행

25개 규칙의 예시 predicate를 73 입력 사례에 독립 실행, 기대 PASS31/BLOCK38/REVIEW4와 실제 결과 모두 일치. 73/73 PASS_STATIC_CASES는 연구 검사 예제 결과이지 엔진 시험, 25개 계약의 전체 제품 구현 또는 모든 입력 검증 아님. 예시: 음수 HP 및 damage min>max 차단, target 잘못된 위치/붙은 필드 차단, 140% Effect chance 허용, 상이/동일 중복 신규 ID 차단, tree+code 검증 및 순환 차단, 신규 trinket 필드/rarity/class/효과 참조, quirk bool/weight, AI signed weight 허용 및 교차 actor REVIEW, curio CSV/weight, zero-weight J REVIEW, 4-slot 일반 encounter, DSON header bounds, currency/event, 상대경로/manifest/strict JSON. 기존 GR-LAB 0.1/0.2 10개 후보 패키지 payload manifest 경로·크기 일치, project.xml parse 및 dont_submit 일치. v0.1 사용자 보고 부분 스모크 5/단일 HP+10% 1 외에는 엔진 통과 아님. v0.2 및 신규 생성 유형 실제 실행 0. ModDataPath 불일치 로컬 작동 사용자 보고만, 업로더 검증 아님.

## 6. 잔여 실행 및 소스

14개 독립 런타임 시험계획(R01~14): 기존 hero 단일 HP, 위치, 새 Buff/Effect chain·omission·boundary, 중첩/기간, 강화, 신규 장신구(획득/장착/해제/효과), 신규 기벽, AI, 아이템/loot/curio, Encounter/compiled map, 마을 비용/이벤트, D/E 로드 순서 및 타입별 추가/대체, metadata/현지화, DSON/Backer. 이전 INT 잔여 유예 유지; 새 실제 시험 미실행. 전체 모드 생성 인증 미완료. 최우선 신규 자료: DLC 설정(Effect/Buff/Brain/loot/hero/세트), props 정의, scripts/starting_save 및 map generator, 패널 아이콘 일부, 실제 설치 도구 sample_project.xml/버전/도움말, app.log, 실제 모드 유형별 파일 및 활성 순서. 개인정보/실제 Save 쓰기/Workshop 업로드 금지. 자료 확보 전 가짜 정의·누락 자동수정 금지. 다음 실제 우선 시험은 신규 장신구 및 기벽의 최소 구성·소비자/생략 조건(격리 캠페인, 필요한 현지화 및 아이콘 포함), 이후 유형별 파일 등록/우선순위. 

## 7. 산출물 및 보존

DD1_Mod_Creation_Spec_v0.1.zip (17파일, 16 CSV+README, CRC PASS, SHA256 b55b18277dac5a8d2e49877f53baddf7dcd03a23da1f8cc60432af58a67d0a8c): source_scan, observed_field_catalog, catalog_parse_notes, reference_recheck, missing_target_search, structural_recheck, binary_map_structure, binary_map_field_index, localization_keys, localization_parse_notes, mod_creation_recipes, record_generation_profiles, field_validation_rules, static_validation_cases, existing_package_checks, runtime_creation_plan. 원본·전체 파생 데이터는 GitHub 미커밋. 기존 [GR 통합 v1.0](https://app.notion.com/p/42fc68f5db4c81ec9a5fc73288685fb1) 및 [PR #54](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/pull/54) 유지. 문서 연구/정적 검사 완료, 런타임/생성 인증 미완료.