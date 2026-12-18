# GR-05·06·07·12 — 통합 원본 감사 v0.9

2026-12-09 KST / Draft / SUPPLIED_STATIC_AUDIT_COMPLETE_WITH_EXCEPTIONS. 사용자 요청에 따라 네 영역을 독립 감사하고 GR-06/07/05/12를 V3 모드·밸런스 분석 근거로 연결. 원본/Save 읽기 전용, 기존 SDD·Plan·Tasks·REQ/AC/TV·제품 코드 및 필수 계산/Export 게이트 불변. 기존 사용자 실측은 유지하며 이번 신규 게임 실행 0건.

## 1. 자료와 검증 방식

trinkets, shared, upgrades, campaign, raid, modes, heroes, effects, loot, dungeons, monsters, maps ZIP의 140개 멤버 바이트를 직접 읽어 SHA256·상대경로·JSON Pointer/줄 위치를 기록. 이전 Library 기벽 파일은 별도 해시로 비교. 장신구 entries SHA256 c6224ed73393e0c01f4ab0c2df429c2f33f1f5aa9914ad72fcf2811eb0c9b007, 신규 기벽 SHA256 1057eb8e3f3961d65fe1e1e6396b7a5a0fb608247765258d210d360205141240, 기존 기벽 SHA256 3de89f4b8d3d6095e4e6643cf3ec99ffde57a3af0f9b89fdd7f4ebe6eaa67933, shared/rules.json SHA256 8424a98e38dc414a69f01eedfbc089c98774da3efc818a0cead0835f69b97a03. 신규 장신구/기벽/rules 해시는 보존 12-05 표본과 일치. 이전 스냅샷과 구분하며 순정·설치 빌드·활성 프로필 미확정. 동일 ID 후보를 보존하고 실제 적용 우선권을 추정하지 않는다.

## 2. GR-06 장신구 및 야영

3개 trinkets JSON 전체 파싱. entries 490/490 고유, rarities 14/14 고유, starting 빈 배열. 전수 공통 키 7개: id, buffs, hero_class_requirements, rarity, price, limit, origin_dungeon. 희귀도별: kickstarter294, uncommon44, common44, rare33, very_rare24, very_common16, ancestral9, trophy9, ancestral_shambler5, crow4, madman3, collector3, darkest_dungeon1, courtier1. 전체 정의 수와 일반 획득 가능 수는 다르다. class 제한79(15개 제공 영웅 모두 일치), dungeon 제한28(weald8/warrens10/crypts10 모두 제공 던전과 연결), 나머지462 빈 문자열. limit 0:159, 1:330, 3:1. price 원시값 0:11,1:298,5000:16,7500:44,10000:44,15000:39,25000:24,50000:14; 실제 판매/구매/획득 및 중복 장착 규칙과 분리.

Buff 참조 1964/고유 ID943, 유일1932, 동일 내용 중복32(TB_DMG_B_2_L/H 각16), 대상 미발견0. always975/기타 조건989; 17 rule_type 포함. 동일 Buff 참조 반복은 실제 중첩 증거가 아님. loot 4개 JSON에서 trinket selector 58개, 모두 rarity 연결(직접 장신구 ID 참조 없음); chances 원시 가중치 보존, 최종 개별 드랍 확률 미확정. 세트 정의/추가 DLC 전체/실제 슬롯·장착·획득 규칙 미검증. GR-06 v0.8의 15 영웅·525 전투 스킬 정적 결과 유지.

raid/camping/default.camping_skills.json: 64개 (id,level) 고유, 161 효과, 89 type=buff 효과의 sub_type 모두 Buff 이름과 유일 일치(실제 엔진 lookup 방식은 미확정). 클래스 참조112 중105 제공 영웅 일치, musketeer 7건은 클래스 원본 미확보. 64개 학습 비용 각각 gold1750; 포인트 cost1~5; use_limit 1 또는3. hero_classes/selection/requirements/chance.code·amount/type/sub_type/amount 및 배열 원본 보존. 예: encourage cost2, use_limit1, stress_heal_amount15, chance.amount1; first_aid 회복 .15 및 출혈·중독 제거. 캠핑 포인트12와 선택 설정3은 rules.json의 별개 필드. 3개 공유/전용 초기 생성과 실제 학습·선택·사용을 분리한다.

## 3. GR-07 신규 스냅샷

170 레코드/170 고유, positive68/negative79/disease23. 15개 공통 필드, 이전 파일의 6개 선택 키는 이번에 미관측. Buff195개 발생/182 고유 참조: 유일193, 상이한 중복2, 미발견0. stomach_cramp와 bulimic → QUIRK_in_camp_HPRECOVERY_D의 hp_heal_percent in_camp amount -.1/-.2 두 후보 유지. 상호배제 130건 전부 유일 대상, 130건 역방향 선언 존재. curio_tag 비어 있지 않은 레코드21. Effect .disease 선택자12: any10, 명시 질병2 유일 일치. 기존 GR-07에서의 175/198/135 수치는 역사 스냅샷이며 누적 중복 합산 금지.

이전/신규 ID 비교: 166개 동일, fast_healer·gambler·god_fearing·quick_reflexes 4개 내용/후보 집합 상이, slow_healer 1개 이전에만 존재. 신규 quick_reflexes → SPD2 및 slow_reflexes; 기존 QUIRK_SPD_B1/off_reflexes 후보 없음. fast_healer 신규 상호배제 stomach_cramp. 이것은 스냅샷 비교이며 실제 모드의 삭제/대체나 순정 복구를 입증하지 않는다. 기존 기벽 획득/잠금 및 치료 규칙 보류 유지.

## 4. GR-05 성장·강화

upgrades JSON 23개 전수 파싱: tree 155(영웅135, 건물20), requirement744(영웅645, 건물99). 모든 tree ID, (tree_id, code) 고유. prerequisite_requirements 1138건 모두 유일 연결, 의존 그래프 순환0; currency_cost 항목928 모두 estate.json의 gold/bust/portrait/deed/crest와 일치. 캠페인 25개 관련 JSON의 말단 값4311 및 건물 upgrade_tree_id/upgrade_requirement_code 61건 전부 연결. 원본 quest.generation.json의 comment 중복 키 1개는 양쪽 값 예외 기록, 정적 projection은 마지막 comment만 사용; 비-comment 중복 키는 거부. 실제 로더의 중복 키 처리 규칙을 확정하지 않음.

tree 필드 id/is_instanced/tags/requirements; requirement 공통 code/currency_cost/prerequisite_requirements, 영웅 추가 prerequisite_resolve_level. building code와 hero code는 문자열 보존. hero tree 135개: weapon15, armour15, combat_skill105. 영웅 node645개 전부 제공 hero 정의와 정적 연결(장비120: 직접 upgradeRequirementCode 및 이름 등급, first_level_not_upgrade 태그; 스킬525: class+skill ID+level). 장비 기본 rank0에는 code 없음, rank1~4에 code0~3. 장비 code와 rank를 동일시하지 않음. 예: 성전사 무기 rank0 dmg6–12, 이후 7–14/8–16/9–17/10–19. Base 구매 비용 750/1750/3000/6000, 요구 Resolve 1/2/3/5 및 blacksmith.weapon a/b/c/d, 이전 영웅 단계 참조. 스킬 smite code0~4, 비용1000/250/750/1250/2500, 요구 Resolve0/1/2/3/5; 초기 해금 code0과 이후 강화 구분. 실제 할인 합산/반올림 미검증.

campaign/roster/roster.variables.json resolve_level_thresholds [0,2,8,14,24,36,48]; progression/progression.json dungeon.level_threshold_table [0,2,6,10,16,22,32,42], quest_completion_xp_table [0,2,3,4,5,6]; 서로 다른 대상 성장값. stage_coach base 신규 모집 수 2→7 및 roster 9→28; 별도 고레벨 모집 설정. blacksmith/guild 해금 number_of_quests_finished=3, camping_trainer highest_dungeon_level=2. 세 건물 각각 5개 .10 할인 설정, 할인 합산 방식 미검증. 캠페인 전체 보상/고용/경제 엔진은 GR-09/11 이후 별도 분석.

## 5. GR-12 난이도 정적 비교

modes.zip 내부 58개 파일 전수 인벤토리. base 3, radiant30, new_game_plus25. mode_settings: menu_priority Base1/Radiant0/NG+2, folder_override false/true/true; NG+ is_new_game_plus=true/unlocks_all_statue=true. 동명 파일의 실제 로더 우선권은 미검증. base counterpart 기준 JSON 변경41파일, Effect ID 비교2파일, 바이트 상이3파일(이미지2 및 몬스터1), 동일1파일(map), 상대경로 대응 파일 미확보10(모드 자체 settings3, UI 아이콘6, radiant 옵션1), 구조 미파싱1(NG+ scripts/starting_save/persist.map.json 비 UTF8; DSON 후보, 단정 금지). JSON 차이는 배열 위치 및 원시 키 기준, 추가 배열 원소 전체도 1건으로 집계; 고유 gameplay 변경 건수 아님. Radiant147/NG+146 총293 구조 차이.

| 설정 | Base | Radiant | NG+ |
| --- | --- | --- | --- |
| 밝은 횃불 player_def_increase | 4 | 7.5 | 2.5 |
| 전투 도주 스트레스 | 20 | 20 | 25 |
| 턴 건너뛰기 스트레스 | 5 | 5 | 7 |
| 영웅 최대 레벨 임계 XP | 48 | 40 | 해당 상대경로 override 미관측 |
| 유휴 영웅 스트레스 회복 | 5 | 10 | 해당 override 미관측 |
| 원정 실패 보급품/공급품 keep rate | .25 | .50 | .25 |
| 최대 roster 설정 | 28 | 30 | 해당 override 미관측 |
| 긍정 기벽 성공 stress0/100 | .50/.40 | .55/.45 | .50/.40 |
| 부정 기벽 성공 stress0/100 | .30/.50 | .35/.55 | .30/.50 |
| 무기/방어구 각각 강화 비용 합 | 11500 | 8750 | 14750 |
| 성전사 smite 학습+강화 합 | 5750 | 5750 | 5750 |
| NG+ 주차/사망 한도 설정 | 91/13 | 91/13 | 86/12 |

위 값은 제공 파일의 설정이며 NG+ 한도 활성화와 전체 실제 난이도는 별도. Radiant 긍정/부정 기벽 성공·실패, stress0/100 모든 8 설정이 +.05. rules.json 차이: Radiant12(키 철자 2건 포함), NG+52(키 철자 2건 포함). excessCritMult → exessCritMult 양쪽 변형에 관측; 정규화/자동 수정 금지. Radiant 15개 영웅 upgrade 파일 중 90 node 변경, stage_coach 기존 3 node 변경 및 upgraded_recruits d 신규1, 나머지 같은 node565. NG+ 15개 영웅 node645 중90 변경/555 동일. 제공 모드별 상대경로 overlay 후보 구성에서 Radiant 강화 선행조건1142/건물62, NG+1138/61 모두 유일 연결, 순환0. 이 그래프는 정적 overlay 가정 시험으로 실제 로드 결과 아님.

Effect 26개씩 ID 일치: Radiant26개 base와 동일 토큰, NG+ 12 동일/14 변경(스킬 원문 토큰 비교). 예: Ancestor Perfect Stress18→22, Egg Heal Hero12→4, Egg Blight Hero2→6, Heart Stress22→24, Heart Bleed5→6. 기존 effects.zip의 mode.effects.darkest는 어느 variant와도 바이트 일치하지 않으며, 토큰 일치도 Radiant15/26, NG+18/26으로 별도 스냅샷 보존. NG+ brigand_sapper_D stats HP160→200, def20%→25%, 기타 줄/필드 배치 변경 존재; 두 수치만 의미 대조, 모든 필드 순서의 엔진 영향 미검증. scripts 및 UI 원본, DLC/Workshop 활성 프로필/app.log 필요. 로그는 보조 증거.

## 6. 모드·밸런스 분석 연계 (기존 승인 기능의 근거)

[UX-REFERENCE-001 v0.4](https://app.notion.com/p/42fc68f5db4c81238b3ec9848a6fbfff), [V3 MA](https://app.notion.com/p/42ec68f5db4c813a917dea035fba49a6), [V3 BA](https://app.notion.com/p/42ec68f5db4c81c6abfdf2f2a98b0580), [V3 CS](https://app.notion.com/p/42ec68f5db4c819882f8fa338fd9202c), 앞선 v0.8 연결 유지. MA-002/003 데이터/시스템 변경 추적, BA-007 장신구, BA-008 기벽·질병, BA-005/010 스킬·조합, BA-013 성장, BA-014 조건, BA-015 비교, BA-021 신뢰성, BA-022 결과 연계. 직접 관측과 간접 효과 후보 구분: Radiant 장비 비용 하락→자원 부담 완화/성장 속도 후보; 기벽 긍정·부정 확률 모두 증가→치료 및 조합 변화 후보, 쉬워진다고 일괄 분류 금지; NG+ 회피 보정 하락·스트레스 증가→전투·탐험 압박 후보; 장신구 희귀도/제한→획득·조합의 변화. 조건·출처·원시 단위·Revision 및 실측 상태 보존. 전체 체감 난이도 점수 또는 인과·승률 추정은 승인 및 검증 전 금지. 기존 요구사항/기술게이트 변경 없음.

## 7. 증거 산출물 및 종료 범위

24개 정적 assert 통과, 신규 실제 엔진 시험 0. GR-05_06_07_12_v0.9.zip: CSV30종, 총15892 행, summary.json 및 README.md, 총32파일, CRC 정상, SHA256 3def6f1d9ecf2d8a229b23d6fadda17035201a37c8e58ebd7336698b1b1b7d87. 직접 정의·참조 후보·원본 상대경로·해시·검증결과·스냅샷 비교·난이도 파일별/JSON 차이/Effect 토큰/강화 node 관계 및 예외. 전체 파생 자료 및 원본 GitHub 미커밋. 제공 범위 정적 감사 완료, 세트 및 DLC/총사, 앱 로그/활성 모드, 실제 계산/로드·세이브 구조는 미확인. 기존 INT-06~12 유예 및 필수 검증 게이트 유지. 다음 권장: GR-02 스킬 위치·범위와 GR-08 전투/AI, GR-09/10/11 제공 파일 분석, 이후 DLC·실제 모드 추가 검증. 기존 기준선/제품 코드 변경 및 PR 병합 없음.
