# GR-01·03·04 — rules.json 및 INT-06~12 정적 통합 검증 v0.6

2026-12-07 KST / Draft / STATIC_RULE_AUDIT_COMPLETE_WITH_RUNTIME_GATES. 실제 DD1 엔진 실행 0건. 기존 SDD/REQ/AC/TV 및 제품 코드 변경 없음. A14 필수 게임 규칙 미확인 차단 유지. 본 문서는 v0.5까지의 결과를 보강하며 당시 기록은 보존한다.

## 1. 증거 및 감사 범위

- E12: 사용자 제공 shared/rules.json (17,409 bytes, 510줄, SHA256 8424a98e38dc414a69f01eedfbc089c98774da3efc818a0cead0835f69b97a03). Python으로 직접 원본 전체를 읽고 JSON 중복 키 검사: 0; 최상위 147항목; 334 terminal 값(빈 배열 1개 포함). 최상위 키 및 전체 JSON Pointer를 기록. 23개 분류는 연구용 분류이지 엔진 레코드 종류가 아니다.
- E11: 앞선 buffs.zip/effects.zip 직접 재열람. SHA256 ZIP 각각 385b3b25fe19e8906651d07e25dbf84864fc287d40d47613fecda1c7bce809fd, d642d3f03c9455f40f493cc80f5e2a0249eca98f02c1b62b0d0d61ac01655e87. E7 heroes.zip의 실제 transform, protect_me, deaths_door 레코드 재확인.
- O1: [Red Hook 공식 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757), Effects, Buffs, Heroes, Core Rules. 역사적 문헌이며 현행 빌드의 모든 내부 연산 보장 아님.
- O2: [2018-06-19 패치 기록 보존본](https://darkestdungeon.wiki.gg/wiki/19_June_2018_patch), 턴 종료 시 Buff 감소·기절 회복 +50%·스트레스 피해 하한 등 역사적 근거.
- W1: [Combat Mechanics](https://darkestdungeon.wiki.gg/wiki/ACC), [Status Effects](https://darkestdungeon.wiki.gg/wiki/Status_effects), 보조 설명. 파일 설정과 런타임 동작의 검증 상태는 별도.
- 사용자 설치의 활성 모드/난이도/DLC/빌드 식별 미확정. 게임 실행 환경 없음. 정적 감사 통과를 엔진 PASS로 승격하지 않음.

## 2. rules.json 주요 설정 사전

| 영역 | 원문 키 | 관측값 | 줄 |
| --- | --- | --- | --- |
| 명중 | cutoffAlwaysMiss, cutoffAlwaysHit | 0.00, 0.95 | 2–3 |
| 치명타 초과 | excessCritMult, excessCritMax | 0.0, 0.20; 사용 의미 미확정 | 4–5 |
| 치명 배율 | player_crit_multiplier_table, monster_crit_multiplier_table | 각 chance=1, value=1.5 | 6–17 |
| 치명 스트레스 | monster_crit / player_crit | 몬스터 피해 10/동료 5, 확률 1/.5; 영웅 완화 3/동료 3, 확률 1/.25 | 18–29 |
| 도주 | combat_retreat_chance, combat_retreat_bonus_chance_per_attempt, combat_retreat_stress | .70, .05, 20 | 31–33 |
| 스트레스 | stress_dmg_buff_min | .2 | 44 |
| 유효 난이도 | effectiveDifficultyMin/Max | 0,6; 관련 배열 7개 원소 | 53–72,89–97 |
| 붕괴 | affliction_base_onset_chance, affliction_critical_success_chance, affliction_min_chance, affliction_max_chance | .75,.25,.05,.99; 실제 합산 미확정 | 82–85 |
| 기벽 | quirks_max_positive/negative/diseases/locked_positive/locked_negative | 5/5/3/3/3 | 111–115 |
| 질병 | disease_after_quest_min_resolve_level, disease_after_quest_min_chance, disease_max_chance, disease_hero_disease_resist_weight | 2,.05,.32,.33 | 126–129 |
| 효과 치명 | effect_crit_roll_mod, effect_crit_disease_resist_roll_mod | -.2,+.2; 부호 및 적용 순서 원문 유지 | 130–131 |
| 횃불 | darkness | 5개 연속 구간, lowest_excluded=true, 12개 보정값씩 | 288–387 |
| 음식 | provision_hp_heal, hallway_hunger_HPrestore, hallway_hunger_starve_HPdmg | .05,.05,.20 | 389–391 |
| 야영 | max_number_of_camping_skills, camp_start_camping_points | 3,12; 학습/선택/사용 제한 의미 별도 | 423–424 |
| 정찰 | scouting_chance_base | .25 | 431 |
| 죽음 | deathblow_chance | 1.0; 저항 차감과 상한은 별도 | 434 |
| 기습 | surprise_max_party_surprised_chance, surprise_max_monsters_surprised_chance | .65,.65; 알려진 방/복도 party base=-1.0은 원문 특수값 유지 | 447–454 |
| 함정 | trap_scout_disarm_bonus, difficulty_trap_base | .40; [0,0,0,.20,.20,.40,.50] | 456,489–497 |
| 지연 | stall_round_stress_effect_threshold, stall_round_summon_effect_threshold | 3,4; 실제 발동 문맥 별도 | 460–461 |
| 연속 빗나감 | consecutive_miss_reduction_acc_buff | .04 | 468 |
| NG+ | new_game_plus_week_limit, new_game_plus_hero_death_limit | 91,13; 실제 활성 모드 override 별도 | 484–485 |
| 체력/회복 | health_damage_blocks_max, heal_buff_percent_min/max | 2,0.0,2.0 | 501–503 |
| 기절 | stun_onset_buffs, stun_onset_buff_consecutive_applies, stun_recovery_buffs, stun_recovery_buff_consecutive_applies, stun_ends_turn | [],false,[STUNRECOVERYBUFF],true,true | 504–508 |
| 행동 순서 | initiative_base | 8; W1 SPD+1~8 설명, 동률 처리 미확정 | 509 |

정확한 설정값은 OBSERVED_CONFIG. 0~1 비율, 포인트 단위, sentinel -1, 3.402823e38, 테이블의 chance/weight를 동일한 확률 값으로 자동 변환하지 않는다. 실제 PROT 80%/deathblow 87% 상한, Resolve별 저항 증가, HP·DMG 반올림, Buff 누적 공식은 이 파일에서 직접 확인되지 않는다. Wiki/공식 문헌 설명을 설정값으로 혼동 금지. 숨은 명중 +5pp 및 연속 실패 +4pp 적용 시점은 W1의 설명; 설정의 0.95 및 0.04 관측과 구분.

## 3. 횃불·유효 난이도 표

darkness.lowest_excluded=true에 따라 하한 제외/상한 포함을 후보 해석으로 사용. 0/1/25/26/50/51/75/76/100 정적 벡터 작성. 구간 구조 연속성만 통과했으며 게임 UI 경계는 NOT_RUN.

| 횃불 후보 | 영웅 회피 보정 | 영웅 치명 보정 | 몬스터 명중 보정 | 몬스터 피해 보정 | 스트레스 피해 보정 | 정찰 보정 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 76~100 | 4 | 0 | 0 | 0 | 0 | 15 |
| 51~75 | 2.5 | 0 | 0 | 0 | 10 | 7.5 |
| 26~50 | 0 | 1 | 5 | 10 | 20 | 0 |
| 1~25 | 0 | 2 | 10 | 15 | 30 | 0 |
| 0 | 0 | 3 | 12.5 | 25 | 40 | 0 |

숫자는 파일의 원시 value 그대로, 다른 Buff 조건과 중첩/평가 순서 미정. 부동소수 횃불도 허용 가능성 유지. 범위 테이블의 lowest_excluded 의미는 실행 확인 전 후보.

| 유효 난이도 배열 인덱스 | 시작 스트레스 | 스트레스 피해 수정값 | 붕괴 수정값 | 함정 기준값 |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 0 |
| 1 | 20 | .25 | .05 | 0 |
| 2 | 30 | .50 | .10 | 0 |
| 3 | 40 | .75 | .15 | .20 |
| 4 | 50 | 1.00 | .20 | .20 |
| 5 | 60 | 1.25 | .25 | .40 |
| 6 | 70 | 1.50 | .33 | .50 |

effectiveDifficulty 산출식 및 difficulty_trap_base 인덱스와 동일 의미인지 미확정; 같은 길이의 배열을 나란히 표시한 것이며 직접 합산 금지.

## 4. rules → Buff / Effect 참조 추가

- rules /stun_recovery_buffs/0 (L506) → STUNRECOVERYBUFF → base.buffs.json /buffs/46 유일 일치: resistance/stun amount=.5, duration=2, always. stun_ends_turn=true, recovery consecutive applies=true. 역사적 패치 및 Wiki의 기절 해제 후 +50%와 부합. 실제 duration 감소/연속 적용 방식은 NOT_RUN.
- rules /stall_stress_effect_name (L465) → stall_stress → base.effects.darkest L1918 유일 일치: target, chance 100%, stress 5, hit true, miss false, queue true. 지연 판정과 대상/타이밍 미확정.
- stun_onset_buffs 빈 배열: 참조 0개. E11 기존 1546개 발생에 새 2개 관계 추가 → 1548개, 유일 1543, 복수 3, 미발견 2. 99.68% 이름 일치; 소스 전체/로드 검증 아님. 이전 5개 예외 유지.

## 5. INT-06~12 검증 실행 결과

Python에서 실제 원시값/정의/배열/참조를 assert로 검사한 11개 모두 PASS_STATIC. 별도 30개 HYPOTHESIS_ONLY 벡터에 계산 후보/실제 관찰 질문을 기록. 41개 행 모두 runtime_status=NOT_RUN. 다음 표는 7개 연구 시험 그룹의 판정이며 제품 CI나 게임 실행 시험이 아님.

| ID | 정적 검사 결과 | 실제 게임에서 남은 시험 |
| --- | --- | --- |
| INT-06 복수 Buff | 1 PASS_STATIC: MAXHP10/.1, MAXHP15/.15, MAXHP-20/-.2 확인 | 4 후보; HP100의 +10%/+15% 합 125 vs 연속 곱 126.5, +10%/-20% 90 vs 88, HP33 29.7 vs 29.04, 동일 ID +10% 두 번 120 vs 121 또는 갱신/교체. 실제 정수 및 순서 미확정 |
| INT-07 조건 | 2 PASS_STATIC: lightabove/below 50, in_rank 반전 실제 정의, 4개 range table 연속 | 13 후보: 횃불 49/50/51 및 문맥 없음; darkness 9 경계. strictness/부정/재활성 검증 |
| INT-08 Effect | 1 PASS_STATIC: Stun 1/5, 100/140%, hit true miss false queue true | 4 후보: hit/miss 4조합, 0/100 chance, 실제 대상/저항/queue 순서. 일부 합성 조건은 원본 미관측 |
| INT-09 지속 | 2 PASS_STATIC: on_crit_prot 및 STUNRECOVERYBUFF duration 2; Wicked Surge duration 3/2 모두 보존 | 2 후보: 실제 턴 종료 tick 및 중복 필드 우선순위. O1 라이브러리 fallback, O2 턴 종료 감소 설명 역사적 근거 |
| INT-10 저항/반올림 | 2 PASS_STATIC: 치명 배율/회복 한도/7개 배열 길이; 기절 회복 원시 정의 | 5 후보: HP33×1.1=36.3, DMG6×1.15=6.9 및 12×1.15=13.8, 기절 100% vs 저항40% 후보60%, 회복 +50pp 후10%; 함정10+40=50, difficulty .20 차감 가정30%. 공식/경계/반올림 미확정 |
| INT-11 특수 | 2 PASS_STATIC: skill_transform (/buffs/672) in_mode beast, SPD -5, remove_if_not_active true; transform 6/3, protect_me 5, deaths_door 15 참조 발생 모두 유일 일치 | 1 후보: human→beast→human 실제 적용 및 해제; guard/crit/죽음의 문턱/회복 검증 추가 필요 |
| INT-12 로드 | 1 PASS_STATIC: QUIRK_in_camp_HPRECOVERY_D -.1/-.2, Egg Heal Hero base12/mode6 중복 비교 | 1 후보: 실제 활성 모드/난이도별 승자, A05/GR-12 연계 |

모든 그룹 STATIC_CHECKED_RUNTIME_PENDING. 실제 엔진을 실행할 수 없는 현재 환경에서 임의 계산 결과를 PASS_RUNTIME으로 승격하지 않는다. 후보 30개는 전체 런타임 시험의 초기 벡터이며 나머지 queue·duration 조합·특수 가드 등 추가 확대 필요.

## 6. 다음 실행 절차 및 종료 조건

사용자 Windows DD1의 별도 테스트 캠페인/프로필과 Workspace Copy에 시험용 설정 파일을 구성하고 원본/실제 세이브 수정 금지. 빌드, DLC, 모드 순서, 난이도, 테스트 입력, 게임 UI/로그(실제 값), 반복 수, 예상/실제 차이를 저장. 확률은 deterministic 비교와 반복 표본 실험 구분. 우선 INT-06 HP100 독립 조건, INT-07 횃불 49/50/51, INT-09 치명 Buff tick, INT-10 기절 회복. 나머지 특수/로드 조건은 이후. 실제 관찰 결과가 없는 모든 최종 계산값은 UNKNOWN. 기존 A14 계산 및 Export 차단 유지. DLC/모드 rules override, 현재 설치 기벽 파일, progression, 장신구 등 미확보. 검증 결과를 받은 후 공식 규칙과 코드/AC/TV 반영은 별도 승인/검토.

## 7. 산출물

로컬 GR-01_03_04_rules_v0.6.zip SHA256 e2b319e89bb85b395e8775563f43df8f7e8140ffdcc0f76b39c109256621207c, CRC 정상. rules_top_level.csv(147행), rules_terminal_values.csv(334행), rules_references.csv(2행), integration_tests.csv(41행: 11 PASS_STATIC/30 HYPOTHESIS_ONLY). 모든 행에 원문 키 또는 시험 ID, 출처 위치/해시 또는 실제 관측·기대/런타임 상태 기록. 원본/전체 파생 데이터는 GitHub에 커밋하지 않고 요약 문서만 등록.
