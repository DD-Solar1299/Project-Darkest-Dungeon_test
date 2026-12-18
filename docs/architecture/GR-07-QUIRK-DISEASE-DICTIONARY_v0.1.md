# GR-07 — 기벽·질병 데이터 사전 v0.1

2026-12-09 KST / 통합 사전 v0.7 / DRAFT / SUPPLIED_STATIC_AUDIT_COMPLETE_WITH_EXCEPTIONS. 연구용 기록이며 SDD/REQ/AC/TV, 제품 코드 및 필수 계산·Export 게이트 변경 없음. GR-07 엔진 검증 미실행. GR-LAB v0.1의 기존 사용자 실측 범위는 그대로 유지.

## 1. 근거와 범위

- E9: 2026-09-04 등록 Library quirk_library.json (121855 bytes, SHA256 3de89f4b8d3d6095e4e6643cf3ec99ffde57a3af0f9b89fdd7f4ebe6eaa67933). 이번 작업에서 원본 바이트 재열람. JSON 중복 키 검사 통과. 12-05 보존 파일(해시 1057eb8e3f3961d65fe1e1e6396b7a5a0fb608247765258d210d360205141240)과 다른 스냅샷이며 현재 설치·순정·활성 로드 환경 불명.
- E11: buffs.zip의 두 JSON 파일(2022 정의), effects.zip의 두 .darkest 파일(1215 정의) 직접 재열람. E12: rules.json 147개 최상위 키 직접 재열람. 원본 SHA256 및 분석 범위는 manifest.csv에 기록.
- O1: [Red Hook 공식 모딩 가이드 — Quirks](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757). 2017 역사 문헌, 원시 필드의 설명 근거. [DD1 Quirks](https://darkestdungeon.wiki.gg/wiki/Quirks_%28Darkest_Dungeon%29), [Disease](https://darkestdungeon.wiki.gg/wiki/Disease_%28Darkest_Dungeon%29), [Sanitarium](https://darkestdungeon.wiki.gg/wiki/Sanitarium)은 보조 문헌. 현재 게임 런타임 확인을 대신하지 않는다.
- 현재 설치의 전체 shared/quirk, DLC/모드, localization, curio, camping, sanitarium 원본 미확보. 해당 파일의 정적 전수 분석이지 DD1 설치 전체 전수 분석 아님.

## 2. 레코드 분류

| 분류 | 레코드 | 고유 ID | mental | physical | 빈 classification |
| --- | ---: | ---: | ---: | ---: | ---: |
| 긍정 기벽 | 70 | 68 | 44 | 23 | 3 |
| 부정 기벽 | 82 | 80 | 60 | 19 | 3 |
| 질병 | 23 | 23 | 6 | 17 | 0 |
| 합계 | 175 | 171 | 110 | 59 | 6 |

질병은 is_disease=true 우선 분류하고, 그 외 is_positive 값으로 구분. classification과 유익/유해 판정은 독립. 23개 질병은 모두 is_positive=false지만 일부 Buff는 이로운 수치도 포함. 빈 문자열/누락 구분.

## 3. 데이터 필드 사전

15개 공통 필드(175/175), 6개 선택 필드(각 5/175), 합계 21개 관측 키. 허용 키 전체로 제한하지 않음.

| 필드 | 유형 | 관측 및 설명 |
| --- | --- | --- |
| id | string | 레코드 참조 ID, 원문 대소문자 보존 |
| is_positive | boolean | 긍정/부정 |
| is_disease | boolean | 질병 여부 |
| classification | string | mental/physical/빈 문자열 |
| random_chance | number | 0 또는 1 관측; O1 상대 선택 가중치, 단일 획득 확률 아님 |
| incompatible_quirks | string[] | 획득 제한 관계, 선언 방향 보존 |
| buffs | string[] | GR-04 Buff 참조, 빈 배열 허용 |
| curio_tag | string | 골동품 강제 상호작용 태그 |
| curio_tag_chance | number | 태그에 대한 발동 설정 확률 |
| keep_loot | boolean | 강제 상호작용에서 전리품 보유 관련 |
| show_explicit_buff_description | boolean | true 138 / false 37 |
| show_flavor_description | boolean | true 38 / false 137 |
| show_explicit_curio_tag_description | boolean | 모두 false |
| can_modify_in_activity | boolean | 모두 true 관측; 실제 치료 허용 세부 검증 필요 |
| can_be_replaced_by_new_quirk | boolean | 모두 true 관측; 대체와 잠금 우선순위 미검증 |
| analytics_enabled | optional boolean | 5개 true |
| is_explicit_buff_description_valid_in_character_sheet | optional boolean | 5개 false |
| is_flavor_description_valid_in_tray_icon | optional boolean | 5개 false |
| tags | optional array | 5개 빈 배열 |
| slot_size | optional integer | 5개 1 |
| has_fx | optional boolean | 5개 false |

0 가중치 6개: corvids_curiosity, corvids_appetite, corvids_blindness, corvids_grace, corvids_eye, corvids_resilience. 일반 무작위 선택 가중치 0 관측이지 모든 획득 경로 차단 아님. 선택 필드 누락 시 엔진 기본값을 임의로 확정하지 않음.

## 4. Buff 및 능력치 연결

| 출발 유형 | 발생 | 유일 일치 | 복수 후보 | 미발견 |
| --- | ---: | ---: | ---: | ---: |
| 긍정 기벽 | 95 | 94 | 0 | 1 |
| 부정 기벽 | 61 | 60 | 1 | 0 |
| 질병 | 42 | 40 | 2 | 0 |
| 합계 | 198 | 194 | 3 | 1 |

유일 참조 97.98%; 유일 일치 중 always 76, 조건부 118(15 rule_type 전체, always 포함). 183개 고유 Buff 참조 ID. 0/1/2/3/4개 Buff를 가진 레코드 각각 34/97/34/7/3. 빈 Buff 배열 34개 중 curio_tag 있음 19개, 없음 15개. Fated는 rules.json의 quirks_fated_miss2hitconvertchance=.10 및 Wiki의 빗나감 변환 설명과 연결되는 별도 동작 사례; Buff 없음=효과 없음이 아님. 명칭만으로 다른 특수 기벽 동작 추론 금지.

| 레코드 | 실제 Buff | 의미 후보 |
| --- | --- | --- |
| tough /quirks/5 | MAXHP10 | max_hp 배율 +.1 |
| fragile /quirks/6 | MAXHP-10 | max_hp 배율 -.1 |
| bad_humours /quirks/73 | MAXHP-20 | max_hp 배율 -.2 |
| rabies /quirks/79 | ACC-10, DMGL15, DMGH15 | ACC 가산 -.1, 피해 양 끝 배율 +.15 |
| tapeworm /quirks/93 | TRINKET_EATSASTWO | food_consumption_percent=1 및 curio Food .6, keep_loot=true |
| fast_healer /quirks/0,140 | QUIRK_in_camp_HPRECOVERY_B | hp_heal_percent .1, in_camp |
| slow_healer /quirks/1, stomach_cramp /81, bulimic /82 | QUIRK_in_camp_HPRECOVERY_D | -.1/-.2 두 후보, 선택 금지 |

위 수치 원시 관측 및 GR-04 분류; 최종 계산/중첩/반올림 미검증. quick_reflexes /quirks/2 → QUIRK_SPD_B1 미발견. 제공 파일 범위에서만 판단. 고유 참조 수치는 v0.5와 일치하며 누적 참조 수에 198을 중복 더하지 않는다.

## 5. 상호배제와 중복 감사

4개 중복 ID: fast_healer(0,140), quick_reflexes(2,9), gambler(3,121), god_fearing(4,124). 모두 다른 데이터; 레코드 인덱스는 0 기반. 서로 다른 출처나 같은 파일 내 후보 보존, 임의 first/last-wins 금지.
135개 방향성 선언 관계 중 119 유일 대상, 15 복수 후보, 1 미발견(off_reflexes). 유일 대상 119 중 역방향 ID 선언 있음 118, 없음 1(gambler /quirks/3 → known_cheat /quirks/127); 중복 출발 ID가 있어 역방향 선언 존재 자체가 유일한 실제 대상의 입증은 아님. 자동 대칭 생성/게임 오류 단정 금지. tough ↔ fragile 명시적으로 양방향. 상호배제는 획득 제한 설명과 가상 조합의 검증 경고 후보로 구분. 강제 대체/기존 동시 보유의 엔진 처리 미확정.

## 6. 골동품 및 질병 Effect 연결

21개 레코드에서 curio_tag 비어 있지 않음(고유 비어 있지 않은 태그 11종: Worship, Treasure, All, Food, Unholy, Torture, Body, Fountain, Reflective, Drink, Haunted). curio_tag_chance .2~.6 범위, keep_loot true 3(tapeworm, kleptomaniac, egomania). 예: kleptomaniac Treasure .35/keep_loot true, curious All .2. 태그 대조 및 복수 강제 상호작용의 우선순위는 GR-09 원본 확보 후 검증.
Effect 두 파일의 .disease 필드 전수 추출 12건: any 선택자 10건(기벽 ID로 조회 금지), 이름 지정 2건(Worry → the_worries, Rabies → rabies), 모두 질병 ID 유일 일치. Worry chance 5% (base.effects.darkest L1604), Rabies 10% (L1686), .crit_doesnt_apply_to_roll true 관측. chance와 최종 질병 성공률 구분, 실제 저항 판정 및 any 선택 풀 미검증. 기존 GR-03/04 참조 집계와 다른 대상 유형이므로 별도 집계.

## 7. 공통 규칙 및 생명주기

rules.json 관련 24개 키 추출(quirk/disease/curioTriggerChance/negStress/posStress 이름 기준).
| 규칙 | 실제 설정 |
| --- | --- |
| 긍정/부정/질병 최대 | 5/5/3 |
| 긍정/부정 잠금 최대 | 3/3 |
| 부정 잠금 turn_count / chance | 2 / .25 |
| 퀘스트 성공 스트레스0/100 부정, 긍정 | .30/.50, .50/.40 |
| 퀘스트 실패 스트레스0/100 부정, 긍정 | .40/.70, .40/.25 |
| 퀘스트 후 질병 최소 Resolve | 2 |
| 질병 min/max/저항 가중 | .05/.32/.33 |
| 일반 curioTriggerChance low/med/high | .15/.25/.50 |
| Fated | .10 |
| effect_crit_disease_resist_roll_mod | .2 |

외부 Wiki의 퀘스트 후 질병 확률 설명과 설정은 부합: max(.05,.32-.33×DiseaseResist) 후보 (저항은 0~1 비율). Resolve 조건, 모드 및 선택 경로, 정확한 경계·절삭은 실측 없음. 스트레스 중간값을 임의 선형 보간하거나 잠금 시점을 주/턴으로 단정하지 않음. O1 및 Wiki: 퀘스트/골동품 등 획득, Sanitarium에서 제거 및 잠금, 질병 치료, 야영 치료 가능. 치료 비용/확률/스킬 정의 및 상태 저장 형식은 원본 미확보. DLC 특수 질병과 사용자 모드는 별도 분석.

## 8. 프로그램 연결 및 종료 상태

- V1 영웅 구성: 선택 기벽·질병 ID 및 후보 정의, 상시/조건부 Buff 분리, 상호배제/개수 경고 후보. 실제 계산은 기존 의무 검증 게이트 유지. 잠금은 획득 가능성/교체 규칙과 별도 상태; 데이터 정의와 개별 영웅 보유 상태 분리.
- V2 Viewer: 필드, 관계, 원문, Buff/Effect/골동품/치료 출처 및 불확실성 표시. V3 모드 변경 비교: 중복/버전/출처/원시값 보존. 설계 제안이며 요구사항 승인/변경 아님.
- 실제 정적 분석: 175레코드, 21필드, 198 Buff 참조, 135 방향성 상호배제, 12 질병 Effect, 24 rules 키. JSON 및 일치 수 검증 assert 통과, ZIP CRC 정상. 신규 엔진 시험 0. 실측을 유예한 기존 결정 유지.
- 로컬 GR-07_dictionary_v0.1.zip, 7 CSV(manifest, quirk_records, field_catalog, buff_references, incompatibility_references, disease_effect_references, rules), SHA256 128eb4fbaa26f21c2999cd2d22d996cd5ba5be2619bf212f13de8791c4d8d0a2. 원본/파생 전체 CSV는 GitHub 미커밋, 요약만 등록.
- 다음 증거: 현재 설치 shared/quirk 전체, DLC 및 활성 모드 대응 파일, 현지화 XML, curio, camping, sanitarium 설정. 실제 GR-07 획득·치료·잠금·중복/상호배제·특수 질병 시험은 DEFERRED_NOT_VERIFIED. 다음 연구 권장 GR-06 장신구 및 스킬 장착(원본 trinkets 정의 필요).
