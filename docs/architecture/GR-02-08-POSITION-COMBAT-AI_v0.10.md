# GR-02·08 — 스킬 위치·전투 시스템·AI 통합 감사 v0.10

2026-12-09 KST / Draft / SUPPLIED_STATIC_AUDIT_COMPLETE_WITH_EXCEPTIONS. 이전 사용자 범위 제한 철회 후 요청한 GR-02/08 연구 및 문서화. 기존 SDD/Plan/Tasks/REQ/AC/TV/제품 코드와 필수 계산·Export 게이트 변경 없음. 이번 신규 실제 게임 실행 0건. GR-LAB 사용자 부분 실측 및 INT 잔여 실측 보류 유지.

## 1. 자료 및 방법

heroes.zip, monsters.zip, raid.zip, shared.zip, effects.zip, modes.zip의 578개 멤버 직접 읽기 및 SHA256, 원본 상대경로·줄/JSON Pointer 기록. 15 영웅과 269 몬스터 개체 info/art 각 파일, AI base.monster_brains.json SHA256 ca26a6f4ff19f7f4c9eb782c511e2028ae50e23b1a21d53070b1d2d5cb9ea5fa. 3개 난이도 rules 441 최상위 키 발생, base 및 3종 mode Effect 스냅샷, shared Buff 2파일. 압축 내 모든 이미지/그래픽/기타 자료 분석 아님. 공백 구분 필드 표지와 따옴표 토큰을 보존한 어휘 분석; 반복 필드는 순서 그대로 fields 배열에 보존. 실제 엔진 parser와 동일하다고 주장하지 않음. [Red Hook 공식 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757) Heroes, Monsters, Effects, Buffs, Monster Brains 절(2017 역사 문헌)을 의미 설명 근거로 대조. 미제공 DLC/활성 모드/설치 빌드의 전체 범위 확정 금지.

## 2. GR-02 스킬 위치/대상

525 영웅 combat_skill (15클래스, 105 class-skill, 5등급) +603 몬스터 skill(269 개체), 복합키 유일. 별도 영웅 이동 15, 영웅 riposte 3, 몬스터 riposte 1. 총1147 스킬 레코드. 1128 전투 스킬의 actor+skill_id → art 단일 정의 일치(영웅 art combat_skill 105개를 등급별 5개 참조, 몬스터 art skill 603개). 아트 작동/스킨 리소스 검증 아님.

| 표기 | 문헌 및 관측 해석 |
| --- | --- |
| launch 21 | 사용 가능 위치 1,2; 원문 21과 12 보존, 집합 조회용 정렬 별도 |
| target 12 | 적 1,2 중 단일 후보 |
| target ~12 | 적 1,2 범위 전체 |
| target @1234 | 아군 단일 후보 |
| target ~@1234 / @~1234 | 아군 범위 후보; 표기 순서 보존 |
| target ?1234 | 무작위 적 후보; arbalest blindfire 5등급 |
| target 빈 값 | 직접 선택 대상 없음/자기 효과 후보; Effect target 별도 확인 |
| move 0 1 / 2 0 | 전방1 / 후방2; O1 순서 후방,전방 |
| self_target_valid false | 자신 제외 조건; 생략값은 원시 상태 유지 |
| extra_targets_count/chance | 몬스터 50개 레코드 관측, 실제 추가 대상 선정 및 중복 배제 미검증 |

| 대상 유형 | 영웅 | 몬스터 |
| --- | ---: | ---: |
| 적 단일 |285|391|
| 적 범위|90|136|
| 적 무작위|5|0|
| 아군 단일|60|43|
| 아군 범위|30|1|
| 빈 대상|55|31|
| 구문 예외|0|1|
| 합계|525|603|

사용 가능 열 수 1/2/3/4: 영웅25/215/140/145; 몬스터31/114/63/395. 스킬 자체 이동 필드 영웅60, 몬스터131(별도 이동/반격 제외). valid_modes 영웅35/몬스터42, ignore_stealth 영웅25/몬스터59, self_target_valid 명시 영웅15/몬스터29. 126개 (actor_type,launch,target,side,selection) 원시 조합. 사용 가능 범위와 실제 성공 여부 분리. 몬스터 size 1~4, 열 중복 점유/시체/가드/은신/상태/스킬 제한/대상 존재/extra target/모드/행동 순서 미확인 처리 유지. skill의 rank1~4 및 Buff in_rank 0~3 표기를 혼동 금지.

성전사 rank0 smite 21→12, zealous_accusation 21→~12, stunning_blow21→12, bulwark_of_faith21→빈 값, battle_heal1234→@1234, holy_lance34→234(move0 1), inspiring_cry1234→@1234. 스킬의 target 위치와 Effect의 performer/target/group/global 등 적용 대상은 별개. 빈 target을 항상 자기 전용으로 단정하지 않는다.

구문 예외 ancestor_heart_D.info.darkest L4 kill_pill의 target 원시 토큰 '1234.is_user_selected_targets true'는 필드 경계가 붙어 있어 현재 어휘 검사에서 UNPARSED_TOKEN. 임의 수정/게임 오류 단정 금지. 기존 Wicked Surge L2110 duration3/2 중복 필드도 유지.

## 3. GR-08 전투 Effect/Buff 및 규칙

| 출발 | 명시 effect/effects/*_effects 발생 | Base 유일 일치 | Base 미발견 |
| --- | ---: | ---: | ---: |
| 영웅 |915|915|0|
| 몬스터 |940|832|108|
| 합계 |1855|1747|108|

몬스터 skill effect915, spawn15, capture3, release3, skill_reaction3, death_class change_class_effects1. 108건은 46개 고유 Effect 이름 및 15 몬스터 개체, 예: Crimson Curse Weak, CC Steal Blight, Statue Stab Bleed, Steward Human Guard. 제공된 다른 3개 mode Effect 스냅샷에서도 미발견. DLC 정의 등 추가 소스 필요, 전체 설치 오류로 단정 금지. 기존 hero 915 참조 재검증이며 과거 총계에 중복 합산하지 않음. 참조된 정의의 buff_ids 171 발생 전부 shared Buff 유일 연결; 정의 단위 집계이며 스킬별 확장 중복 합산 아님. GR-04/07/06의 장신구·기벽·죽음의 문턱 Buff 및 미확인 중첩 규칙 별도. 효과 전부가 buff_ids를 갖는 것은 아니며 inline 동작 보존. 다른 참조 도메인(summon, class, loot 등)은 GR-10/09에서 확대.

Base, Radiant, NG+ rules.json 441 최상위 키 발생 전체 보존. Base 핵심 설정: cutoffAlwaysMiss=0/cutoffAlwaysHit=.95, player/monster crit value1.5, consecutive_miss_reduction_acc_buff=.04, initiative_base8, stun_recovery_buffs=[STUNRECOVERYBUFF], stun_ends_turn=true, heal_buff_percent_min/max=0/2, stress_dmg_buff_min=.2, deathblow_chance=1, passed_turn_stress_dmg=5, retreat .7/+ .05 per attempt, stall_party_size_threshold3/enemy_size_threshold2/invalidating_skills_threshold2/stress_threshold3/summon_threshold4. 기존 v0.6~0.9와 연결. 실제 명중 계산, 피해/회복 반올림, 저항력·상한, 스킬/Effect/AI 평가 순서 및 예외 상태 실측 미확정. 공식 가이드의 영웅 dmg는 무기 기준 비율, 몬스터 dmg는 원본 2값의 범위. 영웅/몬스터 원시 단위 혼합 금지.

몬스터 display.size 1:204, 2:55, 3:8, 4:2; initiative.number_of_turns_per_round 0:37, 1:212, 2:16, 3:4. 0은 정규 턴 설정이며 보너스 행동/반응까지 불가능하다는 의미 아님. battle_modifier disable_stall_penalty true125, accelerate true56, can_surprise true170, can_be_surprised true162; 나머지 각 false. 특수 레코드 발생 death_class134, life_link113, wave_spawning98, shape_shifter12, shared_health12, captor_empty6/captor_full6, controller3, skill_reaction2. 레코드 수와 고유 몬스터 수 구분; 상태 전이 실제 작동은 미검증.

## 4. AI — 165 Brain / 950 조건

| 그룹 | 발생 | 종류 |
| --- | ---: | ---: |
| skill_cooldowns |44| 단일 구조 |
| skill_selection_desires |467|10|
| target_selection_desires |414|10|
| bonus_initiative_desires |25|6|

skill selection: specific_skill331, performing_turn_skill53, stun_skill29, ally_alive_skill17, heal_skill10, random_skill7, ally_dead_skill7, effect_key_status_skill6, preferred_skill4, fill_ally_captor_empty_skill3.
target selection: random_target183, marked_target91, resistance_target51, stunned_target28, stress_target24, health_target16, ally_class_target13, rank_target4, fill_ally_captor_empty_target3, next_initiative_target1.
bonus: guaranteed10, ally_actor_class_count7, last_skill3, death2, hp_ratio_threshold2, ally_last_damaged1.
공식 가이드의 performing_turn은 몬스터의 수행 행동 기준으로 라운드 번호와 다름. 나머지 이름만으로 엔진 순서/가중치 결합 공식 추정 금지. raw data와 타입별 필드 카탈로그 196개 (group,type,field,value_type) 조합 보존.

skill base_chance 범위 -100000000~100000000000, 음수1/100초과13; target -100000~10000, 음수32/100초과1. 확률 0~100으로 clamp 금지. 실제 조건 제외/우선권/가중치 합산·정규화 미검증. default brain의 preferred_skill1/random_skill1/heal_skill100(hp_ratio_threshold .5), random_target2/marked_target2/health_target100(아군, is_greater_comparison=false)은 설정값 사례. 해당 값의 단순 비율을 실제 AI 선택 확률로 확정하지 않음.

| AI 참조 감사 | 결과 |
| --- | --- |
| 몬스터→Brain | 269 중257 유일,12 미발견(7 고유 ID) |
| Brain 정의 중 현재 출발점 미관측 | 2(test,drummer_A) |
| 명시 스킬 ID 참조 |718|
| 해당 Brain을 쓰는 몬스터 모두에서 스킬 일치 |712|
| 미할당 Brain의 참조 |3|
| 교차 개체 후보 |3|

미발견 Brain: statue_shield A/B/C(동일 statue_shield_A), steward A/B/C, sycophant A/B/C, tick_zombie A/B/C. DLC 등 별도 정의 확보 필요. cannon_A/B/C bonus last_skill의 last_combat_skill_id light_fuse는 cannon에 없지만 brigand_fuseman_A/B/C의 실제 스킬로 존재하며 life_link base_class brigand_cannon. 교차 개체 후보로 분류, 실제 이벤트 처리 미검증. 대포 일반 턴0, guaranteed round-start cannon_summon, post-turn last_skill 조건; cannon_boom .65/misfire .35 설정, 실제 확률·시점은 미확정. 빈 specific_combat_skill_id 등은 참조 없음/일반 선택자와 구분. ai_skill_refs는 4개 명시 ID 필드에 한정, ally class/status 등은 이후 확장.

## 5. 모드·밸런스 연결

기존 [UX-REFERENCE-001](https://app.notion.com/p/42fc68f5db4c81238b3ec9848a6fbfff)과 GR v0.8~0.9의 원본 대비 변경/영향 추적 유지. MA-002/003, BA-005/006/009/010/014/015/021, CS-005~016/021에 연구 근거로 연결. launch/target 변경→사용 가능 역할/위치/공격 범위, AI desire/쿨다운/턴 수 변경→행동 빈도·위협도 후보, Effect/Buff 참조 변경→상태/회복/피해 후보. 실제 조건·상태·로드·가중치·연쇄효과 미확인 상태에서는 종합 난이도 점수 및 승률 확정 금지. 신규 요구사항/개발 계약 아님.

## 6. 검증과 산출물

10개 정적 assert 통과(개수/복합키, Brain ID, 위치 전수 및 구문 예외 보존, 영웅 Effect 수, AI 설정 수/Brain 참조, 아트 연결, 원본 경로 중복 검사). 18 CSV, 12,291행 + README, 총19파일 ZIP CRC 정상. GR-02_08_v0.10.zip SHA256 141bab7e245d7bade4b7c1b747c48ce81f09040f02260d45f705ecfbd173f53f. 원본 및 파생 전체 데이터 GitHub 미커밋, 요약만 등록. GR-02 제공 범위 정적 감사 완료(예외1), GR-08 전투/AI 정적 감사 완료(미발견 Effect108/Brain12, 교차 참조 및 엔진 실행 보류). DLC/활성 모드/app.log 미확보. 다음 GR-09 골동품·아이템·전리품, GR-10 몬스터·던전·Encounter, GR-11 마을·경제 자료 연계. 실제 엔진 계산, 특수 전투/AI 실행과 실제 모드 적용 검증 보류. 기존 기준선 및 코드 변경·PR 병합 없음.
