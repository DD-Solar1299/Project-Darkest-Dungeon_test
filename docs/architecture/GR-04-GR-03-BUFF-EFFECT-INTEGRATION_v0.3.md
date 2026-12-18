# GR-04 / GR-03 — Buff·Effect 데이터 사전 및 GR-01 통합 검증 v0.3

2026-12-07 KST / DRAFT / 정적 표본 검증 및 공식 문헌 대조 완료, 전체 정의 인벤토리 및 게임 런타임 BLOCKED. 기존 SDD·REQ·AC·TV·제품 코드 및 A14 Export 차단 불변. 연구용 키만 추가.

## 1. 증거 범위

- E7: 제공 heroes.zip의 .info.darkest 15개 직접 읽기(게임 원본 미수정). 일반 스킬 525행, .effect 필드 455행, 855개 참조. 일반 .effect 수별 분포 0:70, 1:180, 2:180, 3:70, 4:20, 5:5.
- E8: 같은 ZIP에서 .effect/.effects/.human_effects/.beast_effects/.buffs/.recovery_buffs/.recovery_heart_attack_buffs 7개 필드의 참조 1,140개 추출. CSV GR-03_04_hero_reference_evidence.csv SHA256 03435ff5bb7a9d13c55e06dee90e42ac0ac641d9fadcff769615b4364d252b74. 상대 경로·줄·SHA256·참조 순서·원시 토큰 보존. 로컬 생성 CSV이며 게임 원문 및 CSV는 GitHub에 커밋하지 않음.
- E1: [12-05 보존 실파일 근거](https://app.notion.com/p/42dc68f5db4c81519d73ff710fac274e). base.effects.darkest SHA256 b1e91e56deb6fa8a7c679d4572e694efac55390c955098af2b35ab21b9f5d4e2 L13/16/19/29/260–264; base.buffs.json SHA256 63b34c54060cc66bd175b205ff74ec14d18c4f6019e5d6b3f44a861d0954aaf4 L5–17,20–30,2500–2510. 이번 턴 원본 전체 재열람 아님. 설치 빌드·순정성 미확정.
- O1: [Red Hook 공식 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757), 2017-07-10 갱신, Effects / Buffs / Heroes 절. 역사적 문서로 최신 엔진 허용값 전수 보증 아님.
- C1: [커뮤니티 매개변수 목록](https://steamcommunity.com/sharedfiles/filedetails/?id=1095670238), 추가 후보 확인용. 공식 규칙으로 승격하지 않음.
- T1: 제공 DDTools_분석_다른AI용.md §2.4: effect 마커·필드 파서, buff id/stat_type JSON 객체, 원문 오프셋, 검색 인덱싱. 검색 도구 구현 설명이며 엔진 의미 검증 근거 아님.
- ZIP에는 Buff/Effect 정의 파일이 없음. DLC 폴더 이름/스킨 자산 존재와 .info.darkest 존재 구별. DD_FolderTree.txt는 경로 목록일 뿐 정의 내용 아님. 이번 실제 실행 게임 테스트 0건.

## 2. GR-04 Buff / Debuff 사전

### 2.1 필드 계약 (관측 및 문헌)
| 필드 | 의미 | 상태/주의 |
| --- | --- | --- |
| id | Buff 정의 식별자 | E1 OBSERVED; 대소문자/원문 유지 |
| stat_type | 변경 종류 | E1/O1; unknown 보존 |
| stat_sub_type | 변경할 세부 능력치 | E1/O1; 빈 문자열과 누락 구별 |
| amount | 수치 | E1 숫자; 타입별 단위·양음 해석, 모든 수치를 %로 변환 금지 |
| rule_type | 활성 조건 | E1/O1; always 확인 |
| is_false_rule | 조건 부정 | E1 false; O1 부정 개념 |
| rule_data.float | 조건 숫자 | E1 0; 비율/포인트/인덱스 구별 |
| rule_data.string | 조건 문자열 | E1 빈 값; 참조 스코프 확인 |
| remove_if_not_active | 비활성 시 제거 관련 플래그 | E1 false; true 동작/재활성 시험 필요 |
| duration_type | 지속 단위 | E1 quest_end; 허용값 전체 미확정 |
| duration | 지속 수치 | E1 1; 종료 시점 및 갱신 미확정 |

### 2.2 유형 사전 (O1 문헌 확인 범위)
| 분류 | stat_type / stat_sub_type | 처리 계약 |
| --- | --- | --- |
| 직접 가산 | combat_stat_add / crit_chance, defense_rating, protection_rating, speed_rating | 해당 스탯 가산; SPD와 확률 단위 분리 |
| 명중 가산 후보 | combat_stat_add / attack_rating | O1 표 누락; E1 Effect attack_rating_add 및 hero death-door ACC 참조 확인; Buff 전체 원문 필요 |
| 배율 | combat_stat_multiply / max_hp, damage_low, damage_high | 기초값 대비 배율, 양 끝 독립 |
| 저항력 | resistance / stun, move, poison, bleed, disease, debuff, death_blow, trap | 공격 성공률 계열과 분리 |
| 상태 적용 확률 | poison_chance, bleed_chance, stun_chance, debuff_chance, move_chance | 가해자 측 보정; 수신자 저항과 구분 |
| 회복 | hp_heal_amount, hp_heal_percent, hp_heal_received_percent | 절대 회복량·회복 배율·받는 회복 구분 |
| 스트레스 | stress_dmg_percent, stress_heal_percent, stress_dmg_received_percent, stress_heal_received_percent | 발생/수신/회복 분리 |
| 미덕·탐색 | resolve_check_percent, scouting_chance, remove_negative_quirk_chance | O1 당시 미사용으로 기재된 유형도 유지 |
| 보급·성장 | food_consumption_percent, starving_damage_percent, resolve_xp_bonus_percent, upgrade_discount_weapon, upgrade_discount_armour | 전투 외 문맥 |
| 전투 진입·피해 | party_surprise_chance, monsters_surprise_chance, damage_received_percent | party/actor 구분, 지속 피해 포함 여부 O1 역사 문헌 |

O1의 단일 회복 보정 예시는 고정량 +4 또는 +50% 배율. 여러 Buff 동시 적용 순서, 같은 ID 중첩, 소수점 처리, 최소 최대값은 미검증. stat_type의 부호만으로 유익/유해를 판정하지 않는다.

### 2.3 조건 사전
| 조건 데이터 | rule_type (O1) | 주의 |
| --- | --- | --- |
| 없음 | always, afflicted, virtued, meleeonly, rangedonly, firstroundonly, at_deaths_door, in_camp, in_room, in_corridor, walking_backwards, riposte | 상태/공격/시간 문맥 필요 |
| 숫자 | monsterSize, lightbelow, lightabove, hpbelow, hpabove, stress_below, stress_above, in_rank | in_rank 문헌 0~3; HP 단위 및 경계 실험 |
| 문자열 | actorStatus, monsterType, in_dungeon, in_activity, skill, in_mode | 상대/행동자 문맥, 정확한 ID |
| 부정 | is_false_rule | true/false/unknown 분리; 문맥 누락을 false로 바꾸지 않음 |

조건은 TRUE/FALSE/UNKNOWN 세 상태로 평가하는 설계 제안. UNKNOWN은 미적용 확정이 아님. 시간·종족·위치·스킬·변신 조건은 전투 밖 정적 영웅 능력치에 무조건 합산하지 않음.

### 2.4 실제 보존 표본
| ID | 관측 | 근거 |
| --- | --- | --- |
| MAXHP10 | combat_stat_multiply/max_hp, 0.1, always, remove_if_not_active=false | E1 L2500–2510 |
| mortal_weakness_hp | combat_stat_multiply/max_hp, -0.05, always | E1 L20–30 |
| never_again_affliction | resolve_check_percent, -0.25, quest_end, duration 1 | E1 L5–17 |
| MAXHP15 | ID 및 stat_type/subtype만 발췌됨, amount 확인 불가 | E1 L2513–2515 |
| tough → MAXHP10 | 기벽의 buff 참조와 대상 정의 일치 | E1 quirk L5–23, buff L2500–2510 |
| bad_humours → MAXHP-20 | 질병 참조 관측; 대상 정의 부재 | E1 quirk L1570–1586 |
| crow_wingfeather → 4개 Buff | 참조만 확인, 대상 수치 부재 | E1 trinket L5–12 |

## 3. GR-03 Effect 사전

### 3.1 필드 및 처리
| 그룹 | 필드 | 설명/근거 |
| --- | --- | --- |
| 식별 | effect:, .name | 호출 ID, O1/E1 |
| 대상 | .target | performer, target, performer_group, target_group, performer_group_other, target_group_other, global (빛 관련), O1 |
| 발동 | .chance, .on_hit, .on_miss | 발동 수치와 명중 분기, E1/O1; 상태 저항/질병 체크 분리 |
| 순서 | .queue, .apply_once | O1 queue 설명 및 E1 apply_once 관측; 전체 실행 순서/중복 범위 미검증 |
| 수명 | .duration, .buff_duration_type | .duration E1; .buff_duration_type C1/추가 원문 필요 |
| 직접 능력치 | .combat_stat_buff, .protection_rating_add, .damage_low_multiply, .damage_high_multiply | E1 L16,260–264 |
| 간접 Buff | .buff_ids | 라이브러리 ID 연결 O1의 라이브러리 참조 설명 및 C1; 실제 표본 전체 정의 미확보 |
| 조건 | .monsterType | E1 unholy; 대상 판정 시점 미검증 |
| 행동 효과 | .pull, .kill, .riposte, .riposte_effect, .can_apply_on_death | E1 L13/19/29; 수치 의미 및 대상 확인 필요 |
| 회복 | .healstress | O1 기본량 설명; 실제 회복 보정 및 순서 미검증 |
| 기타 후보 | 상태이상·가드·표식·빛·이동·회복·소환·변신·제거 등 | 이름만으로 의미 추론 금지. 실제 필드 전수 추출 필요 |

Effect를 모두 Buff로 변환하지 않는다. 직접 행동, 인라인 능력치 보정, 라이브러리 Buff 참조, 상태이상, 복합 효과를 별도 보존. 명중 분기 → 확률/저항/대상 평가 → 실행·지속이라는 분석 단계는 후보이며 엔진 내부 순서를 확정한 것이 아님. O1의 역사적 지속 규칙: Effect에 지속값 없을 때 라이브러리 정의를 먼저 살펴보고 부재 시 3라운드 기본값; 현재 빌드 검증 필요. 질병 chance는 질병 체크 발동과 실제 부여 판정 구분.

### 3.2 실제 참조 인벤토리 (E7/E8)
| 출발 레코드/필드 | 발생 건수 | 대상 |
| --- | ---: | --- |
| combat_skill.effect | 855 | Effect |
| crit.effects | 15 | Effect |
| combat_skill.human_effects | 30 | Effect |
| combat_skill.beast_effects | 15 | Effect |
| deaths_door.buffs | 75 | Buff |
| deaths_door.recovery_buffs | 75 | Buff |
| deaths_door.recovery_heart_attack_buffs | 75 | Buff |
| 합계 | 1140 | Effect 915, Buff 225 |

고유 참조 ID: Effect 594, Buff 15 (타입별 분리 합 609). 일반 스킬 525행 중 455행 .effect, 70행 .effect 없음(다른 효과 필드 가능). 정의 대상 확인: 보존 E1 Unholy Killer 1~5(5개 고유 ID)와 참조 20건 일치: crusader smite/holy_lance, vestal mace_bash/gods_hand 각 5단계. 나머지 1120건은 대상 정의 미확보(TARGET_NOT_AVAILABLE_IN_SAMPLE), 누락/잘못된 참조로 판정 금지. 모든 Buff 225건의 목적지 정의는 현 표본 없음.

### 3.3 공식 문서와 실제 설정 충돌
- O1 Heroes의 등급당 Effect 최대 4개 설명과 E7 antiquarian protect_me L44–48 각 5개 참조 충돌. 현재 엔진 한도 미확정. 고정 4개 제한 적용 금지, 원문 참조 배열 전부 보존.
- abomination transform L13 및 후속 4개 등급: human_effects 6개, beast_effects 3개. .effect 없는 스킬을 무효 처리하지 않는다.
- crusader bulwark_of_faith L28: target 빈 값, 일반 Effect 3개. 빈 대상 문법과 Effect 대상은 독립. 순서 보존.
- crit와 deaths_door 회복 계열은 combat_skill과 다른 출발점. 스킬 전용 파서로 누락 방지.
- 2017 공식 guide 이후 필드 추가/제한 변경 가능; 표본의 설치 빌드 확인 전 어느 쪽도 전역 엔진 규칙 확정 금지.

## 4. GR-01·04·03 통합 검증

| ID | 시험 | 근거/관측 결과 | 판정 |
| --- | --- | --- | --- |
| INT-01 | crusader 기본 HP/DMG | E7 L3/L8, 33 및 6–12; E1 crusader SHA 동일 | PASS_STATIC |
| INT-02 | smite~Unholy Killer 등급 참조 | E7/E1, 4스킬×5레벨=20 참조 확인 | PASS_STATIC |
| INT-03 | tough~MAXHP10 | E1 기벽/버프 참조 일치; amount=0.1, HP33 기준 36.3(반올림 전 가정) | PASS_STATIC_LINK; FINAL_HP_UNKNOWN |
| INT-04 | 특수 스킬 분기 | E7 transform 두 분기, protect_me 5개, deaths_door 별도 | PASS_STATIC_EXTRACTION |
| INT-05 | 정의 전수 연결 | 1120건 대상 미확보, 중복/충돌/로드 순서 검증 불가 | BLOCKED_INPUT |
| INT-06 | 같은 ID 및 복수 Buff | HP100에 +10%,+20% 가설 A=130 / B=132; 실제 비교, 정수 기준으로 분리 | NOT_RUN |
| INT-07 | 조건 및 경계 | lightabove=50 후보 49/50/51 및 문맥 미제공; is_false_rule 반전·remove_if_not_active 확인 | NOT_RUN |
| INT-08 | Effect 명중·실패·순서 | on_hit/on_miss 4조합, chance 0/100, queue true/false와 다른 상태 효과 순서 | NOT_RUN |
| INT-09 | 지속 | 라이브러리만, Effect만, 양쪽, 둘 다 누락; 턴/라운드/전투/퀘스트 종료 | NOT_RUN |
| INT-10 | 저항·반올림·상한 | HP33×1.1, DMG6–12×1.15, 상태 저항/성공률, Resolve 성장과 Buff, PROT/Deathblow 상한 | NOT_RUN |
| INT-11 | 변신·가드·특수 효과 | mode 전환, 대상 변경, 다중 참조, 치명타, 죽음의 문턱 및 회복 | NOT_RUN |
| INT-12 | 소스별 충돌 | 동일 ID를 다른 소스에서 로드; A05/GR-12 연계, 확정 전 해석 보류 | NOT_RUN |

정적 대조 및 추출 시험 4건 PASS_STATIC 계열, 1건 입력 부족, 7건 런타임 미실행. 제품 코드 CI/게임 엔진 시험을 수행한 것이 아니다. 원래 자료의 사용자 모드 포함 가능성 유지. INT ID는 연구 시험 키. 통합 계산기 출력: base / unconditional_candidate / conditional / unresolved / runtime_status 분리 제안, 기존 계약 승인 없음. 실행·Export 차단 유지.

## 5. 다음 증거 확보
최소 제출: shared/buffs/ 전체 *.buffs.json, effects/ 전체 *.effects.darkest, shared/rules.json, shared/quirk/quirk_library.json, trinkets/*.entries.trinkets.json 및 DLC/모드의 대응 파일. 파일 경로 유지, 이미지·음성·실행 파일 불필요. 실제 활성 프로필/빌드와 소스 식별. 게임 원본 수정 금지. 정의 전수 인덱스 후 누락·중복·조건·단위 표를 업데이트하고 별도 복제 테스트 캠페인에서 INT-06~12 실행. 최종 능력치 및 게임 판정 정확성은 검증 전 완료로 표시하지 않음.
