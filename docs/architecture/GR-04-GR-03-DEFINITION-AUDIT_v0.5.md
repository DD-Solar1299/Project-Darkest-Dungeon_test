# GR-04·GR-03 — 원본 정의 전수 감사 및 참조 검증 v0.5

2026-12-07 KST / DRAFT / SUPPLIED_STATIC_AUDIT_COMPLETE_WITH_EXCEPTIONS. INT-05: 제공 파일 범위의 전수 감사 완료, 영웅 참조 1140건 유일 일치; 전체 참조 검증은 예외 5건 및 추가 소스/실제 로더 검증 대기. INT-06~12 NOT_RUN. 기존 SDD, REQ/AC/TV, 제품 코드, 계산 및 Export 게이트 불변. 본 문서는 v0.4 당시 입력 부족 기록을 후속 관측으로 갱신한다.

## 1. 직접 원본 확인
E11: 사용자 업로드 buffs.zip, effects.zip의 4개 파일을 UTF-8(-BOM 허용) 읽기 전용으로 읽음. JSON 배열 전체 및 effect: 레코드 전체 추출, JSON 중복 키 0. SHA256:
| 파일 | 레코드 | SHA256 |
| --- | ---: | --- |
| base.buffs.json | 2020 | 63b34c54060cc66bd175b205ff74ec14d18c4f6019e5d6b3f44a861d0954aaf4 |
| non_exported.buffs.json | 2 | dc86ab1d7c185b8a41ac43e40c13b5321aaa88efb3c2f970abdd502dfc2509c1 |
| base.effects.darkest | 1189 | b1e91e56deb6fa8a7c679d4572e694efac55390c955098af2b35ab21b9f5d4e2 |
| mode.effects.darkest | 26 | 77b2e554d086ca1f96b4e1c51c5c02dadc81361a05a8204df91000b8460e9027 |

두 base 파일은 E1 보존 해시와 동일. 설치 빌드/순정/활성 모드 미확정. non_exported 이름을 실제 로드 금지 의미로 추정하지 않음. rules.json, DLC 및 전체 기타 출발 레코드(장신구·몬스터·골동품·야영 등) 미확보. E9 9월 기벽 파일은 다른 스냅샷. 4개 파일 전체 분석이지 DD1 전체 설치 전수 검증 아님.

## 2. GR-04 Buff 사전 — 실제 관측으로 보강

2022개 레코드, 2019 고유 ID, 12개 최상위 필드, 28 stat_type, 50 stat_type/sub_type 조합, 27 rule_type. amount는 int 148, float 1874, 범위 -15~10. 각 원시 수치의 단위는 유형별 해석 필요. 모든 레코드에 id, stat_type, stat_sub_type, amount, remove_if_not_active, rule_type, is_false_rule, rule_data 존재. duration 96, duration_type 68 (duration만 28), is_clear_debuff_valid 14, remove_on_battle_complete 12. duration_type 미기재 1954; 임의 기본값 부여 금지.

| stat_type | 레코드 | stat_type | 레코드 |
| --- | ---: | --- | ---: |
| combat_stat_add | 605 | combat_stat_multiply | 436 |
| resistance | 358 | stress_dmg_received_percent | 137 |
| hp_heal_received_percent | 54 | hp_heal_percent | 51 |
| debuff_chance | 50 | resolve_check_percent | 48 |
| scouting_chance | 43 | stress_heal_received_percent | 32 |
| poison_chance | 26 | resolve_xp_bonus_percent | 26 |
| stun_chance | 21 | food_consumption_percent | 20 |
| bleed_chance | 19 | monsters_surprise_chance | 19 |
| damage_received_percent | 15 | move_chance | 15 |
| starving_damage_percent | 11 | remove_negative_quirk_chance | 9 |
| party_surprise_chance | 9 | crit_received_chance | 5 |
| activity_side_effect_chance | 4 | stress_heal_percent | 3 |
| upgrade_discount | 2 | disable_combat_skill_attribute | 2 |
| ignore_stealth | 1 | stress_dmg_percent | 1 |

combat_stat_add의 실제 subtype: crit_chance 155, attack_rating 145, speed_rating 116, defense_rating 95, protection_rating 94. combat_stat_multiply: damage_low 198, damage_high 198, max_hp 39, defense_rating 1. resistance: poison 65, bleed 60, move 45, disease 42, debuff 40, stun 38, death_blow 35, trap 33. 이전 v0.3 attack_rating 후보는 이제 OBSERVED. upgrade_discount + weapon/armour가 실제 파일의 형태이며 v0.3 문헌의 upgrade_discount_weapon/armour와 구분. hp_heal_amount 등 문헌 후보가 이 파일에서 관측되지 않았다는 것은 엔진 미지원 근거 아님. disable_heal/disable_guard (non_exported.buffs.json /buffs/0,1) disable_combat_skill_attribute / heal,guard amount 1.0은 상태/기능 제한 유형이므로 단순 숫자 능력치에 합산 금지.

| rule_type | 레코드 | rule_type | 레코드 |
| --- | ---: | --- | ---: |
| always | 962 | in_rank | 144 |
| lightbelow | 127 | lightabove | 103 |
| monsterType | 97 | firstroundonly | 80 |
| rangedonly | 67 | hpbelow | 66 |
| meleeonly | 61 | at_deaths_door | 42 |
| in_camp | 37 | in_dungeon | 36 |
| hpabove | 29 | actorStatus | 28 |
| afflicted | 26 | skill | 25 |
| monster_type_count_min | 22 | in_activity | 18 |
| attacking_monster_type | 17 | is_guarded | 10 |
| virtued | 10 | is_actor_status | 5 |
| monsterSize | 4 | stress_above | 3 |
| walking_backwards | 1 | in_corridor | 1 |
| in_mode | 1 | | |

duration_type: combat_end 39, quest_end 15, activity_end 12, idle_start_town_visit 1, quest_complete 1. 조건 경계, 상태 판단 시점, 지속 갱신, 중첩/반올림 미확정.

## 3. GR-03 Effect 사전 — 실제 관측으로 보강
1215개 레코드, 1189 고유 ID, 92 필드 이름, 10955 필드 발생(동일 필드 재등장 포함). 따옴표 문자열, 순서, 빈 플래그, 다중 값, 반복 필드 보존. 아래는 필드별 대표 관측 건수(레코드 기준):
| 필드 | 레코드 | 필드 | 레코드 |
| --- | ---: | --- | ---: |
| name / target (각각) | 1215 | chance | 1203 |
| on_hit / on_miss (각각) | 1206 | curio_result_type | 949 |
| queue | 588 | duration | 489 |
| combat_stat_buff | 427 | apply_once | 211 |
| can_apply_on_death | 176 | damage_low_multiply / damage_high_multiply (각각) | 166 |
| buff_ids | 156 | riposte_effect | 1 |
| shuffletarget (값 없는 플래그) | 14 | shuffleparty (값 없는 플래그) | 6 |

chance 5~200%, 100% 초과 393레코드. 12개 chance, 9개 on_hit/on_miss 각각 미기재; 726개 duration 미기재. 임의 0/false/기본값·100% 상한 적용 금지. buff_ids 156행에서 207개 참조, riposte_effect 1행 1개 참조. 직접 인라인 능력치/행동과 라이브러리 연결 분리. 전체 92필드 및 빈 토큰·발생 수는 분석 CSV에 기록. summon_monsters, item, curio 등 다른 도메인 참조는 이번 연결률 분모에 포함하지 않음.

## 4. 참조 전수 감사 (기존 v0.4 참조 + E11 내부 연결)
| 출발 → 대상 | 발생 | 유일 일치 | 복수 후보 | 미발견 |
| --- | ---: | ---: | ---: | ---: |
| 영웅 → Effect | 915 | 915 | 0 | 0 |
| 영웅 → Buff | 225 | 225 | 0 | 0 |
| E9 기벽/질병 → Buff | 198 | 194 | 3 | 1 |
| Effect → Buff | 207 | 206 | 0 | 1 |
| Effect → Effect | 1 | 1 | 0 | 0 |
| 합계 | 1546 | 1541 | 3 | 2 |

유일 일치율 99.68%; 정확한 이름 일치 기준이며 활성 로드 결과는 아님. 고유 대상 962개, 정의 존재 고유 대상 960(Effect 594/Buff 366). 관측 참조가 없는 정의 ID Buff 1653/Effect 595는 현재 표본에서 참조 미관측이지 미사용 아님. E9 기벽 상호배제 135관계는 별도 포함(CSV 총 1681행)이며 이전 상태 유지.

미발견 2: E9 quick_reflexes /quirks/2 → QUIRK_SPD_B1(다른 스냅샷), base.effects.darkest L2153 StealthedCrit → stealthed_crit_chance_buff. 제공 파일 내 미발견이지 게임 전체 미존재 아님.
복수 후보 3: E9 slow_healer /quirks/1, stomach_cramp /quirks/81, bulimic /quirks/82 → QUIRK_in_camp_HPRECOVERY_D.

## 5. 중복 및 구문 이상
| 분류 | 발견 | 상세 |
| --- | --- | --- |
| Buff 동일 내용 중복 | 2 ID | TB_DMG_B_2_H /buffs/1934,1936; TB_DMG_B_2_L /buffs/1935,1937; 각각 amount 0.05 |
| Buff 내용 상이 | 1 ID | QUIRK_in_camp_HPRECOVERY_D /buffs/518,531; hp_heal_percent, in_camp, amount -0.1 / -0.2 |
| Effect cross-file 동일 파싱 내용 | 15 ID | base와 mode 정의 비교 |
| Effect cross-file 내용 상이 | 11 ID | 아래 값 비교; 전체 26 ID가 중복 |
| 비정상 레코드 외 줄 | 1 | base.effects.darkest L561 단일 슬래시 구분선; 별도 경고, 임의 수정 안 함 |
| 한 Effect 내 반복 필드 | 1 | base.effects.darkest L2110 Wicked Surge: duration 3 및 duration 2 동시 존재; 양쪽 유지 |

| Effect | 필드 | base | mode |
| --- | --- | ---: | ---: |
| Ancestor Perfect Stress | stress | 18 | 20 |
| Ancestor Flawed Stress | stress | 8 | 10 |
| Ancestor Small Stress | stress | 8 | 10 |
| Ancestor Big Rider Stress | stress | 7 | 9 |
| Ancestor Big Contemplate Stress | stress | 18 | 20 |
| Egg Heal Hero | heal | 12 | 6 |
| Egg Blight Hero | dotPoison | 2 | 4 |
| Pod AOE Blight | dotPoison | 2 | 3 |
| Ancestor Fuse Two | dotBleed | 5 | 6 |
| Heart Bleed | dotBleed | 5 | 6 |
| Heart Blight | dotPoison | 5 | 6 |

mode 파일명과 값 차이는 모드별 변형 후보이며 실제 난이도/로드 우선권 미확정. 동일 내용 중복도 원시 레코드 제거하지 않음. 서로 다른 ID 유형 namespace 유지(예: on_crit_prot Effect와 Buff). JSON 중복 키 0과 ID 중복은 서로 다른 검사.

## 6. 통합 연결 확인
- crusader crit.effects → on_crit_prot Effect(base L2162) → Buff on_crit_prot(/buffs/57): combat_stat_add, protection_rating, amount 0.15, always. 발동 시점·중첩·지속·최종 PROT는 별도 런타임 검증.
- E9 tough → MAXHP10(/buffs/187) amount 0.1, E9 bad_humours → MAXHP-20(/buffs/193) amount -0.2, combat_stat_multiply/max_hp. HP33 예: 각각 단독 배율 수학 후보 36.3 / 26.4; 동시 적용 가설 29.7(합연산) / 29.04(곱연산), 반올림 전. 공식 엔진 결과 아님.
- 이전 E1 Unholy Killer 1(base L260)은 직접 damage_low/high_multiply 15%이며 Buff ID를 요구하지 않음.
- INT-05: SUPPLIED_STATIC_AUDIT_COMPLETE_WITH_EXCEPTIONS. 영웅 1140건 PASS_STATIC_LINK; 나머지 예외 5건 unresolved/ambiguous; source coverage 및 runtime gate 유지.
- INT-06~12 NOT_RUN. 계산·Export 차단 불변. 실제 게임 실행 검증 0건, 제품 테스트 변경 없음.

## 7. 산출물 및 다음 단계
로컬 GR-03_04_audit_v0.5.zip (SHA256 c6167790f82fd8a9974ae0e9ea35f078a66acc604a9a31460227887487cc3964, 10 CSV, ZIP CRC 검사 정상): manifest, buff_definitions, effect_definitions, effect_fields, reference_audit, anomalies, buff_field_catalog, effect_field_catalog, duplicate_ids, reverse_reference_counts. 사용자가 제공한 원본 및 파생 전체 데이터는 GitHub 미커밋; 요약/해시/검증 결과만 등록. 데이터 읽기 전용.
다음 입력: shared/rules.json, 현재 설치 quirk_library.json, DLC/활성 모드 대응 정의, 빌드·활성 프로필. 장신구/몬스터/골동품/야영 등 참조 확장. INT-06~12 실제 격리 게임 환경 검증; 특히 mode 우선순위, duration 반복, 같은 ID 충돌, 여러 Buff 계산/반올림. 파일명에 따른 임의 수정 및 엔진 규칙 확정 금지.
