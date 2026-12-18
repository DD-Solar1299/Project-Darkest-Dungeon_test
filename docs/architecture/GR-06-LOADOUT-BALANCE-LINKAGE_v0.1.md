# GR-06 — 장신구·스킬 장착 데이터 사전 및 모드 밸런스 연계 v0.1

2026-12-09 KST / 통합 사전 v0.8 / DRAFT. 제공 영웅 스킬 정의 전수 정적 감사 완료, 장신구 정의는 보존 표본만 확보(PARTIAL_INPUT), 실제 장착/세트/선택 및 난이도 실측 DEFERRED_NOT_VERIFIED. 본 작업은 기존 승인 기능의 연구 근거 연결이며 SDD·Plan·Tasks·REQ/AC/TV·제품 코드·필수 계산 및 Export 게이트는 변경하지 않는다.

## 1. 증거

- E7: heroes.zip 15개 *.info.darkest 직접 읽기. 15개 생성/선택 설정, 105개 (class,skill ID), 525개 (class,skill ID,level) 유일 레코드, 2개 괴인 mode 정의. 각 원본 경로/줄/SHA 보존. 모든 영웅에 7스킬×5등급 관측, 모든 class/rank 조합 유일.
- E1: [근거 — 직접 검증과 실데이터](https://app.notion.com/p/42dc68f5db4c81519d73ff710fac274e), base.entries.trinkets.json 보존 발췌 L1–30, 당시 SHA256 c6224ed73393e0c01f4ab0c2df429c2f33f1f5aa9914ad72fcf2811eb0c9b007. crow_wingfeather 전체 레코드 1개 및 crow_tailfeather 부분 레코드 1개. 이번 턴 전체 원본 확보 아님; Library 제목 검색 및 heroes.zip 목록에 장신구 원본 미발견.
- E11: buffs.zip 전체 2022 정의 재열람, E1의 8개 참조 모두 유일 일치(6개 고유 Buff ID). E12 rules.json 4개 관련 키 직접 확인. E9/GR-07 기존 기벽 감사 참고. 서로 다른 스냅샷을 같은 활성 설치로 가정하지 않음.
- [공식 Red Hook 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757) Heroes/Trinkets 절(2017 역사 문헌); [Wiki — Getting Started](https://darkestdungeon.wiki.gg/wiki/Getting_Started), [Trinkets](https://darkestdungeon.wiki.gg/wiki/Trinkets). 2슬롯, 동일 장신구 중복 장착 금지 및 세트 보너스는 문헌 확인; 실제 파일 기반 전체 검증 아님.
- [UX-REFERENCE-001 v0.4](https://app.notion.com/p/42fc68f5db4c81238b3ec9848a6fbfff) Part III §25–33, 특히 §27/29/31/33 원문 확인; 가상 사용자 참고, BAL-P01~09 미승인 원칙 후보. [V3 현행 기준선](https://app.notion.com/p/42ec68f5db4c81608d32f62b200981b0), [SDD-V3-MA-001](https://app.notion.com/p/42ec68f5db4c813a917dea035fba49a6), [SDD-V3-BA-001](https://app.notion.com/p/42ec68f5db4c81c6abfdf2f2a98b0580), [SDD-V3-CS-001](https://app.notion.com/p/42ec68f5db4c819882f8fa338fd9202c) 직접 재조회. 확정 기능의 기존 ID를 연결하는 것이며 신규 요구사항/Revision 생성 아님.

## 2. 스킬 장착 데이터 사전

| 필드 | 관측/설명 |
| --- | --- |
| skill_selection.can_select_combat_skills | 일반 14 true / 괴인 false |
| skill_selection.number_of_selected_combat_skills_max | 일반 14=4 / 괴인=7 |
| generation.number_of_random_combat_skills | 일반 14=4 / 괴인=7; 초기 생성 설정, 실제 해금/선택/고정 시작 영웅과 구분 |
| generation.number_of_class_specific_camping_skills / number_of_shared_camping_skills | 15개 모두 2/1 |
| combat_skill.id + level | class/skill/level(0~4) 복합키, 525개 유일 |
| combat_skill.generation_guaranteed | 14개 레코드 관측, 초기 생성 보장 설정 |
| combat_skill.launch / target | 525개, target 빈 값 55개. 원문 기호(~,@,?)와 빈 값 보존; GR-02 상세 의미 별도 |
| combat_skill.valid_modes | 35개(괴인 전체), human 15/beast 15/공통 5 |
| combat_skill.per_battle_limit | 65개/13종 스킬: 1=35, 2=15, 3=15 |
| combat_skill.per_turn_limit | 5개(괴인 transform의 각 등급), 1 |
| combat_skill.refresh_after_each_wave | 5개, wave 경계 갱신 의미 런타임 미검증 |
| combat_skill.effect / human_effects / beast_effects | 455/5/5 레코드, 기존 GR-03 연계 |
| rules.max_number_of_camping_skills / camp_start_camping_points | 3/12 관측; 초기 생성/배치/학습/사용 제한 동일시 금지 |

괴인 human 모드 manacles/vomit/absolution, beast 모드 rake/rage/slam, transform 양쪽. mode human is_raid_default=true; beast stress_damage_per_turn=6, affliction_combat_skill_id/battle_complete_combat_skill_id=transform. 실제 전투에서 상태에 따라 사용 가능한 스킬은 선택 수와 별개. transform 전투당 2/턴당 1. 별도 이동 스킬은 7개 combat_skill에 포함하지 않음. 모든 등급·선택 제약을 원본 스키마에 따라 처리하며 DLC/모드 특수 클래스의 4/7 고정 제한 금지. 기존 스킬 해금 GR-LAB v0.2는 런타임 미확인.

## 3. 장신구 사전 및 표본 연결

| 필드 | 출처 및 의미 |
| --- | --- |
| id | E1 관측; 장신구 ID, localization 연결 |
| buffs | E1 관측; Buff ID 목록 |
| hero_class_requirements | E1 wingfeather 빈 배열; O1 클래스 제한, 복수/빈 배열 세부 검증 필요 |
| rarity | E1 crow; 희귀도 분류 |
| price | E1 1; O1 구매/판매 가격 기준, 판매 37.5% 역사 문헌; 실제 판매 가능 여부, 반올림, 모드 보정 별도 |
| limit | E1 1; O1 소유/추가 획득 제한(0 무제한 설명), 영웅 장착 슬롯/동일 장신구 중복 금지와 분리 |
| origin_dungeon | E1 빈 문자열; O1 드랍 던전 제한, 실제 Loot/이벤트 보상 규칙 별도 |
| 세트 구성 및 추가 효과 | Wiki 두 구성품 장착 시 보너스 설명, 실제 세트 정의 키/경로/특수 처리 미확보 |

rules.json trinkets_equipped_warning_min_percent=.5, trinkets_equipped_warning_dungeon_min_difficulty=3은 경고 관련 설정값이지 장착 제한이나 획득 상한 아님. 문헌 일반 슬롯 2, 동일 ID 동시 장착 금지, 전용 및 세트 적용은 별도 검증. class restriction·slot·ownership limit·set·acquisition·condition·sellability 분리, 임의 세트 추론 금지.

| 대상 | Buff 원문 유형 | 원시 수치 | 조건 |
| --- | --- | --- | --- |
| crow_wingfeather | combat_stat_add/defense_rating | .10 | always |
| crow_wingfeather | resistance/move | .33 | lightbelow 50 |
| crow_tailfeather | combat_stat_add/speed_rating | 4 | always |
| crow_tailfeather | resistance/stun | .33 | lightbelow 50 |
| 두 장신구 공통(각각 참조) | resistance/disease | .33 | lightbelow 75 |
| 두 장신구 공통(각각 참조) | stress_dmg_received_percent | .15 | always |

8/8 이름 일치, 동일한 공통 Buff가 2개 장신구에 모두 존재하지만 실제 동시 장착 시 합산/갱신/중첩 미확정. 상시/조건부와 이득/부담을 동시에 분석, 장신구에 종합 유불리 점수 자동 부여 금지. 장신구 전체 정의 및 세트·전용·드랍 분석은 원본 trinkets 폴더 및 DLC/모드 대응 파일 확보 대기.

## 4. 기존 사용자 시나리오와 V3 요구사항 연결

UX-REFERENCE-001 Part III에서 사용자가 강조한 개별 변경의 연쇄 영향(신규 영웅→고용/전용 보상 기회, 가방/스택→자원 선택·경제, 강화 비용→성장, 골동품→탐험)을 반영하여 모든 GR의 데이터 사전을 공통 분석 근거로 사용한다. 원본 전략성과 제한 가치를 존중; 모든 난이도 완화가 목표가 아님. §29 전투/탐험/경제/성장 난이도와 정보/시간/인지/심리 부담은 구분. 정보 제공만으로 실제 게임 수치가 바뀌었다고 표시 금지. BAL-P01~09는 참고 원칙이고 기존 REQ 확장 승인 아님.

| GR 근거 | 변경점 및 직접/간접 영향 경로 후보 | 기존 V3-BA 연결 |
| --- | --- | --- |
| GR-01 기본 능력치 | HP/DMG/저항 변화 → 생존/행동 수 → 소모/회복 | BA-003/004 |
| GR-02 스킬 위치 | launch/target 변화 → 공격 가능 범위·파티 조합 | BA-005/010 |
| GR-03 Effect | chance/대상/행동/지속 → 상태이상·회복·행동경제 | BA-006/014 |
| GR-04 Buff | 수치/조건/기간/중첩 → 적용 범위 및 최종 능력치 후보 | BA-006/014 |
| GR-05 성장 | 강화 가격·레벨 → 육성 속도 및 난이도 곡선 | BA-013 |
| GR-06 장신구/스킬 | 슬롯/전용/세트/가격/사용 제한 → 선택·조합·효율 | BA-005/007/010 |
| GR-07 기벽/질병 | 획득/상호배제/잠금/조건/강제 골동품 → 전투·탐험·치료 경제 | BA-008/012 |
| GR-08 전투 규칙 | 명중/저항/스트레스/기절/치명타 → 전투 결과 | BA-003/006/014 + CS |
| GR-09 골동품/아이템 | 스택/보급/강제 상호작용/보상 → 탐험·경제·성장 | BA-012/013 |
| GR-10 몬스터/던전 | 몬스터/Encounter/출현/보상 → 위협도·원정 | BA-009/011 |
| GR-11 마을/경제 | 치료/건물/강화/자원 비용 → 성장·자원 순환 | BA-012/013 |
| GR-12 소스/로드 | 비교 스냅샷/실제 우선권 → 유효 정의 판단 | MA-002/003, BA-015/020/021 |

각 행의 BA 연결은 관련 연구 근거이지 승인된 신규 의존 관계가 아님. 모든 GR에 V3-MA-002 원본/모드 snapshot·Revision별 Added/Modified/Removed/Replaced/Referenced/Unchanged/Unknown, MA-003 사용 시스템 분석, BA-015 동일 조건 전후 비교, BA-021 신뢰성, BA-022 기록 전달 적용 후보. MA-002의 Removed/Replaced는 확인 근거 필요; 파일 부재만으로 삭제 판단 금지. CS-005~009/015/016/021 등 전투 계산·조건·실측 담당; Mod Analyzer는 변경 발견, Balance Analyzer는 기여/효율, Combat Simulation은 전투 결과, GSE는 규칙 탐색. 각 기존 책임 유지.

## 5. 공통 영향 자료 계약 제안 (연구용)

비교 입력: Base Game 스냅샷, 개별 모드 스냅샷 또는 실제 활성 프로필, 동일 빌드/DLC/난이도/로드·Revision/해시/RecordRef/필드 경로. 원본/모드 raw값과 단위, 실제 로드 상태, 변경 분류, 이전→이후 값 및 정적 차이, 직접 영향, 간접 영향 경로, 적용 조건, 다른 시스템 및 역참조, 대응 GR/MA/BA/CS, 문헌/실측 상태, 비교 가능 여부, 미확인 값/예외를 별도로 기록. 단순 수치 차이는 확인 가능하지만 효과 합산·발동 순서·실제 유효 정의·전체 체감 난이도는 검증 전에 UNKNOWN. 동일 조건/프로필에서 비교하고 여러 요인의 동시 변경 표시. 가상 변경은 실제 모드 차이와 구분. 원본/Save 수정, 자동 Workspace 편집/Export 금지.

실제 사례: 제공 heroes.zip의 crusader skill_selection 최대 4 및 초기 random 4와 생성된 GR-LAB v0.2 A의 7/7을 직접 재조회하여 원시 설정 차이 확인. 단 해당 모드는 HP·DMG·스킬 내용도 다수 변경하므로 독립 난이도 효과 확정 불가. v0.2 스킬 해금 실측 미실행. GR-07 tough의 실제 MAXHP10과 기벽 상한 5 등은 원본 비교 근거. 예를 들어 상한 5→8 또는 강제 상호작용 .35→.70은 가상 예시이며 실제 변경된 모드가 아님. 가방·스택·강화 비용·보상 증가도 간접 경제/성장 경로 후보; 전체 점수·승률·확률을 임의 계산하지 않는다.

## 6. 검증 및 산출물

- 15 영웅 설정 / 525 스킬 행 / 105 class-skill / 2 mode / 8 장신구 Buff 표본 연결 / 4 rules 키 확인. 복합키·스킬 수·모드 수·참조 유일성 assert 통과. 7 CSV: hero_loadout, skill_records, hero_modes, trinket_sample_references, rules, manifest, balance_impact_examples(11 가상 예시). GR-06_loadout_balance_v0.1.zip SHA256 431ef5b313503a48b73be148b666799933b6c114548a89dc8e4536edb6c6e7ef, CRC 정상. 원본 및 전체 파생 자료 GitHub 미커밋. 문서만 기록.
- 상태: 영웅 스킬 제공 범위 정적 완료, 장신구 표본 감사 완료/전체 미확보, 기존 V3 및 UX 문서 연결 확인 완료. 실제 모드 분석 제품 및 GR-06 런타임 미검증, INT 기존 보류/계산 게이트 유지.
- 추가 요청: trinkets/ 전체 설정(JSON 및 세트 관련 파일), DLC/활성 모드 대응 trinkets, loot/ 및 upgrades/heroes/·shared/camping/의 관련 설정(실제 폴더 경로 확인 후), 빌드/활성 프로필. 현재 설치 기벽 원본은 여전히 미확보. 다음은 장신구 전수 정의 및 세트·전용·보상 연결 분석. 이후 GR-05/02/08~12에서도 동일 변경 영향 매핑 유지.
