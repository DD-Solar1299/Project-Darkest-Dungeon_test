# DD1 게임 규칙 및 데이터 사전 — v0.1

Notion working reference: https://app.notion.com/p/42fc68f5db4c81ec9a5fc73288685fb1

## 목적 및 상태

2026-12-07 KST / v0.1 / DRAFT — 정적 표본 기반. 게임 실행 검증 0건. SDD V1 동결, 기존 REQ/AC/TV 및 모듈 계약 변경 없음. 아래 GR/DD 식별자는 연구용 임시 식별자이며 정식 요구사항 ID가 아니다.
게임 규칙(엔진 동작, 계산, 조건)과 데이터 사전(원문 필드, 자료형, 단위, 참조)을 구분한다. 각 항목은 데이터 관측 상태와 엔진 검증 상태를 독립적으로 기록한다.

## 1. 근거 및 검증 상태

- E1: [근거 — 직접 검증과 실데이터](https://app.notion.com/p/42dc68f5db4c81519d73ff710fac274e) (2026-12-05 보존 표본의 원본 줄·해시).
- E2: [05 데이터 참조 관계](https://app.notion.com/p/42dc68f5db4c812c97e4c2ffc10623f8).
- E3: [04 데이터 형식과 파서](https://app.notion.com/p/42dc68f5db4c812eb442d831e52db621).
- E4: [13 제약 및 미확인 사항](https://app.notion.com/p/42dc68f5db4c81e499cfda843fd8f543).
- E5: [T05 영웅 구성 능력치](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/ca17c79939e55b1bae0e490392130c6ca37a6637/docs/architecture/T05-HERO-BUILD-STATS-LOADOUT.md), [A14 Validation](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/ca17c79939e55b1bae0e490392130c6ca37a6637/src/dd_viewer/backend/services/common/validation.py).
이번에는 보존 증거를 읽어 정리했으며 원본 설치 및 ZIP을 재검사하지 못했다. 설치에는 사용자 추가 자료가 혼재한다. 순정/빌드/활성 DLC/난이도는 별도 증명한다.
상태: OBSERVED(보존 자료의 원문 확인), DERIVED(명시적 참조에서 도출), UNKNOWN(미검증), PROPOSED(후속 검증 후보). 엔진 VERIFIED는 재현 증거·적용 범위·검토를 갖춘 경우에만 사용한다.

## 2. 데이터 사전 초기 등록 — 20개 그룹

| ID | 원문 필드/범위 | 관측 값·자료형 | 근거 | 엔진 상태 |
| --- | --- | --- | --- | --- |
| DD-01 | resistances.stun/poison/bleed/disease/move/debuff/death_blow/trap | % 토큰 8종 | E1 `crusader.info` L1 | UNKNOWN 성장·상한 |
| DD-02 | `weapon.name` | 문자열, 등급별 이름 | E1 info L3–7 | UNKNOWN 등급 선택 |
| DD-03 | weapon.atk/dmg/crit/spd | 0%, 6 12, 3%, 1 | E1 info L3 | UNKNOWN 합산·단위 |
| DD-04 | `armour.name/def/prot/hp/spd` | 문자열, 5%, 0, 33, 0 | E1 info L8–12 | UNKNOWN 합산 |
| DD-05 | upgradeRequirementCode | 정수 0–3 표본, 초기 행 생략 | E1 info L3–12 | UNKNOWN 해금 |
| DD-06 | combat_`skill.id/level/type` | smite, 0–4, melee | E1 info L13–17 | UNKNOWN 허용범위 |
| DD-07 | combat_skill.atk/dmg/crit | 85%, 0%, 0% | E1 info L13 | UNKNOWN 공식 |
| DD-08 | combat_skill.launch/target | 21, 12, ~12, 빈 값 | E1 info L13,18,28 | UNKNOWN 위치문법 |
| DD-09 | combat_skill.effect | 문자열 목록, 복수 가능 | E1 info L13,28 | UNKNOWN 실행순서 |
| DD-10 | combat_skill.per_battle_limit/is_crit_valid | 1, True | E1 info L13,28 | UNKNOWN 기본값·초기화 |
| DD-11 | combat_`skill.art` id/icon/anim/fx | smite/one/attack_sword/smite | E1 art L15 | 정적 연결 관측, 재생 UNKNOWN |
| DD-12 | `effect.name/target/chance/on_hit/on_miss` | Unholy Killer 1/performer/100%/true/false | E1 effects L260 | UNKNOWN 적용순서 |
| DD-13 | effect.monsterType/damage_low_multiply/damage_high_multiply | unholy/15%/15% | E1 effects L260 | UNKNOWN 계산순서 |
| DD-14 | effect.buff_ids | blight_debuff_1 | E2 effects L125 | 목적지 미확인 |
| DD-15 | `buff.id/stat_type/stat_sub_type/amount` | MAXHP10/combat_stat_multiply/max_hp/0.1 | E1 buffs L2500–2503 | UNKNOWN stacking |
| DD-16 | buff.rule_type/is_false_rule/rule_data/duration_type/duration | always, false, 객체, quest_end, 1 (기간은 별도 표본) | E1 buffs L4–17,2504–2510 | UNKNOWN 조건·만료 |
| DD-17 | `quirk.id/is_positive/is_disease/incompatible_quirks/buffs` | tough/true/false/fragile/MAXHP10 | E1 quirk L4–28 | UNKNOWN 획득·배제 강제 |
| DD-18 | disease 분류 | bad_humours, is_disease=true | E1 quirk L1570–1586 | UNKNOWN 질병 규칙 |
| DD-19 | `trinket.id/buffs/hero_class_requirements/rarity/price/limit/origin_dungeon` | crow_wingfeather, 배열, crow, 1, 1, 빈 문자열 | E1 trinkets L4–19 | UNKNOWN 제한 의미 |
| DD-20 | localization key | hero_class_name_crusader, combat_skill_name_crusader_smite | E2 heroes.string_table.xml L4,21 | 표본 대응만, 전체 규칙 UNKNOWN |

모든 행의 정적 상태는 OBSERVED(원문 또는 기존 근거에서 확인); DD-11/17/20 참조는 E2의 직접 대조 범위만 인정. 실제 게임 수치/필수 필드/허용 값/기본값을 일반화하지 않는다. 빈 값, 미기재, 0, 파싱 실패를 구별한다.

## 3. 정적 관계 예시

- crusader + smite + level 0 → 같은 클래스 art smite → anim attack_sword, fx smite, icon one. E1 info L13 / art L15. 스킬 등급과 art 행의 1:N 관계.
- smite level 0 → Unholy Killer 1 (정확한 `effect.name`). E1 effects L260.
- tough → MAXHP10 및 incompatible_quirks fragile. E1 quirk L13–23, buffs L2500–2510. MAXHP10 amount=0.1은 관측값이며 최종 HP 공식과 반올림은 미확인.
- curio_props.csv의 unlocked_strongbox → curio_type_library.csv 타입 문자열(E2). 가중치 해석 별도.
중복 ID는 source_id/relative_path/record_kind/ordinal과 클래스/등급 스코프로 보존한다. 이름 유사도 및 검색 결과는 의미 관계로 승격하지 않는다.

## 4. 게임 규칙 검증 대기열

| ID | 영역 | 필요한 검증 | 우선순위 | 상태 |
| --- | --- | --- | --- | --- |
| GR-01 | 영웅 능력치 | HP, DMG, ACC, CRIT, DODGE, PROT, SPD, 저항력 기초·합산·반올림 | P0 | UNKNOWN |
| GR-02 | 스킬 위치 | launch/target, ~, 빈 값, 아군/자신/이동/특수 조건 | P0 | UNKNOWN |
| GR-03 | Effect | 발동 조건, 확률, 명중·실패, 대상, 실행 순서 | P0 | UNKNOWN |
| GR-04 | Buff/Debuff | stat_type/sub_type/amount, 조건·지속·중첩·제거 | P0 | UNKNOWN |
| GR-05 | 영웅 성장 | 레벨·장비/스킬 단계·건물 해금·강화 비용 | P0 | UNKNOWN |
| GR-06 | Loadout | 스킬/야영 선택, 장신구 수·전용·세트·중복·특수 영웅 | P0 | UNKNOWN |
| GR-07 | 기벽/질병 | 상호배제, 획득/치료, 강제 골동품 상호작용 | P0 | UNKNOWN |
| GR-08 | 전투 | 명중/회피/치명/피해/저항/턴/스트레스·죽음 | P1 | UNKNOWN |
| GR-09 | 골동품/아이템 | 조건·가중치·소모·보상/루팅 | P1 | UNKNOWN |
| GR-10 | 몬스터/던전 | AI·출현·Encounter·난이도·퀘스트 | P1 | UNKNOWN |
| GR-11 | 마을/경제 | 건물·이벤트·구역·자원·활동 | P1 | UNKNOWN |
| GR-12 | 로더/모드 | DLC/난이도/활성 모드 순서·덮어쓰기·병합 | P0 | A05 연계, UNKNOWN |

## 5. 검증 절차 및 결과 등록 계약 (PROPOSED)

1. 원본 출처·빌드·DLC·난이도·모드/프로필 문맥을 식별하고 읽기 전용 표본의 상대 경로/라인/해시를 기록.
2. 필드별 원시값, 관측 자료형, 단위, 참조 대상, 누락/중복/빈 값, 허용값 후보를 기록. 의미와 엔진 필수 여부는 별도.
3. 하나의 변수만 바꾸는 격리된 복제 환경/모드에서 대조 실험. 원본·실제 세이브 변경 금지. 기준값, 변경값, 기대와 실제, 반복 수/오차, 화면 또는 로그, 실패 사례를 기록.
4. 계산의 순서, 조건, 상하한, 반올림, 예외와 지원 빌드를 독립적으로 증명. 확률 실험은 표본수·불확실성 명시. 상반 증거는 CONFLICT로 보류.
5. 코드에는 검증된 범위만 반영하고 기존 요구사항과 테스트 연결은 별도 검토. UNKNOWN을 0/false/정상/PASS로 변환하지 않는다. 의무 게임 규칙 미확인은 Export 차단 유지; 영웅 최종 능력치·실행 가능 판정도 미확인 유지.

### 항목 표준

rule_id/field_id, domain, record_kind, raw_field, raw_value, observed_type, unit, required/default/allowed (UNKNOWN 가능), meaning, source_ref/line/hash, build/DLC/mode/context, static_status, runtime_status, formula/conditions/exceptions, test_case/expected/observed, revision, approval_status, related requirement/AC/TV(기존 ID 대조 후).

## 6. 다음 검증

GR-01부터 rank 0 원문 관측 → 무기/방어구 선택 → 단일 Buff → 복수 Buff 순으로 증거를 확보한다. 특히 SPD/ACC 기여값, HP 반올림, DMG 양 끝값 처리, 저항력 성장 규칙을 분리한다. 이어 GR-02~07. GR-12는 기존 A05 기술 검증과 중복 실행하지 않는다. 실게임 입력 확보 전 공식 확정이나 코드 변경 금지.

## 변경 이력

2026-12-07 v0.1 — 보존 근거 기반 20개 필드 그룹, 12개 게임 규칙 후보, 검증 절차 등록. 현재 실제 런타임 검증 0건.
