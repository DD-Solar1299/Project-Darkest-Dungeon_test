# GR-01 — Hero stats and resistances

Notion: https://app.notion.com/p/42fc68f5db4c81ec9a5fc73288685fb1

## GR-01 — 영웅 능력치 및 저항력 데이터 사전 v0.2 (2026-12-07)

상태: STATIC_EVIDENCE_COMPLETE_FOR_15_HERO_SAMPLE / DOCUMENTED_RULES / RUNTIME_NOT_RUN. 기존 GR-01 UNKNOWN을 정적 자료 확인과 실제 엔진 검증으로 세분화한다. 제품 계산 게이트는 유지.

### 1. 출처 및 범위
- E6: 사용자 제공 heroes.zip 직접 읽기. ZIP 항목 2,510개, 클래스 .info.darkest 15개, resistances 15행(120개 값), weapon 75행, armour 75행, 총 165개 대상 레코드와 990개 필드 추출(이름 및 upgradeRequirementCode 포함). 원본 미수정. DLC 5직업 및 모드 미포함, 빌드/순정성 미확정. crusader 파일 SHA-256 앞 12자리 6a0be6287e69는 기존 E1과 일치. 모든 표본에서 저항력 L1, 무기 L3–7, 방어구 L8–12.
- O1: [Red Hook 공식 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757), Heroes / Buffs / Core Rules and Progression. 2017년 개정의 역사적 공식 자료로 현행 빌드 전수 보증 아님.
- O2: [2018-06-19 Red Hook 패치 공지](https://store.steampowered.com/news/posts/?appids=262060&enddate=1529514419&feed=steam_community_announcements), [패치 노트 보존본](https://darkestdungeon.wiki.gg/wiki/19_June_2018_patch). 명중 보정·버전 차이 참고.
- W1: [Resolve Level](https://darkestdungeon.wiki.gg/wiki/Resolve_Level), [Disease](https://darkestdungeon.wiki.gg/wiki/Disease_%28Darkest_Dungeon%29), [Trap](https://darkestdungeon.wiki.gg/wiki/Trap), [Status Effects](https://darkestdungeon.wiki.gg/wiki/Status_effects). 커뮤니티 Wiki의 설명으로 공식 엔진 소스 아님.
- W2: [Combat Mechanics](https://darkestdungeon.wiki.gg/wiki/ACC), [Heroes](https://darkestdungeon.wiki.gg/wiki/Heroes_%28Darkest_Dungeon%29), [Weapons](https://darkestdungeon.wiki.gg/wiki/Weapons). 보조 자료.
- E1/E2: 기존 12-05 Notion 실데이터 감사 보존 기록. MAXHP10 및 tough 관계 등 이번 ZIP 밖 근거이며 재열람한 원본 설치 파일은 아님.

### 2. 능력치 사전 (원시 필드와 표시 단위)

| 표시/의미 | 파일 필드 | 단위 및 계산 문맥 | Buff 키 후보/공식 문서 |
| --- | --- | --- | --- |
| MAX HP 최대 체력 | armour.hp | 정수 HP; 현재 HP 별도 | combat_stat_multiply / max_hp (O1) |
| DMG LOW 최소 피해 | weapon.dmg 첫 값 | 피해량, 범위 하한 | combat_stat_multiply / damage_low (O1) |
| DMG HIGH 최대 피해 | weapon.dmg 두번째 값 | 피해량, 범위 상한 | combat_stat_multiply / damage_high (O1) |
| ACC MOD 명중 보정 | weapon.atk | % 원문 → 퍼센트포인트; 스킬 ACC 및 실제 명중률과 구별 | combat_stat_add / attack_rating (커뮤니티 자료, 실제 Buff 파일 필요) |
| CRIT 치명타 | weapon.crit | % → 퍼센트포인트, 스킬 보정 별도 | combat_stat_add / crit_chance (O1) |
| DODGE 회피 | armour.def | 소수 허용, % 원문 → 표시 포인트 | combat_stat_add / defense_rating (O1) |
| PROT 방어 | armour.prot | 관측값 0; 0 아닌 원문 단위 별도 확인, UI는 % | combat_stat_add / protection_rating (O1) |
| SPD 속도 | weapon.spd, armour.spd | 정수 기여값 각각 보존; 둘 모두 비영인 모드 합산 미검증 | combat_stat_add / speed_rating (O1) |

8개 내부 수치 슬롯은 DMG 양 끝을 각각 센 것; 화면상 DMG는 하나의 범위. STRESS, 현재 HP, 실제 명중률은 정적 장비 능력치와 별도. 전체 표본 weapon.atk=0%, armour.prot=0, armour.spd=0(각 75행). 이것은 표본의 관측값이지 필수값/허용값 제한이 아님. 0과 누락을 구별. % 토큰은 원문 보존, 표시 포인트/내부 비율을 구별. JSON amount=0.1과 .darkest 10%는 타입/필드 단위 확인 후 연결하며 모든 필드에 자동 적용하지 않는다.

### 3. 15개 영웅의 전 단계 실제 설정값
각 셀 순서: 파일 인덱스 0/1/2/3/4. 무기/방어구 등급은 독립. CRIT 및 DODGE는 % 토큰의 수치, SPD는 무기의 값. 각 행 출처: ZIP의 해당 hero_id/hero_id.info.darkest L3–12. 마지막 열은 파일 SHA-256 앞 12자리(전체 해시 포함 원시 필드 목록은 별도 CSV). 전체 파일을 복제하지 않고 수치 요약만 기록.

| Hero ID | MAX HP | DMG | CRIT | DODGE | SPD | SHA-256 prefix |
| --- | --- | --- | --- | --- | --- | --- |
| abomination | 26/31/36/41/46 | 6–11/7–13/8–15/10–18/11–20 | 2/3/4/5/6 | 7.5/12.5/17.5/22.5/27.5 | 7/7/8/8/9 | 7909bec43bc4 |
| antiquarian | 17/20/23/26/29 | 3–5/4–6/4–7/5–8/5–9 | 1/2/3/4/5 | 10/15/20/25/30 | 5/5/6/6/7 | f4d6f3757322 |
| arbalest | 27/32/37/42/47 | 4–8/5–10/6–11/6–13/7–14 | 6/7/8/9/10 | 0/5/10/15/20 | 3/3/4/4/5 | 84e921ff991b |
| bounty_hunter | 25/30/35/40/45 | 5–10/6–12/7–13/7–15/8–16 | 4/5/6/7/8 | 5/10/15/20/25 | 5/5/6/6/7 | dea5e605e3f5 |
| crusader | 33/40/47/54/61 | 6–12/7–14/8–16/9–17/10–19 | 3/4/5/6/7 | 5/10/15/20/25 | 1/1/2/2/3 | 6a0be6287e69 |
| grave_robber | 20/24/28/32/36 | 4–8/5–10/6–11/6–13/7–14 | 6/7/8/9/10 | 10/15/20/25/30 | 8/8/9/9/10 | 8e1c2f2dc412 |
| hellion | 26/31/36/41/46 | 6–12/7–14/8–16/9–17/10–19 | 5/6/7/8/9 | 10/15/20/25/30 | 4/4/5/5/6 | be520e3430da |
| highwayman | 23/28/33/38/43 | 5–10/6–12/7–13/8–15/9–16 | 5/6/7/8/9 | 10/15/20/25/30 | 5/5/6/6/7 | e97d6d852266 |
| houndmaster | 21/25/29/33/37 | 4–7/5–8/6–10/6–11/7–13 | 4/5/6/7/8 | 10/15/20/25/30 | 5/5/6/6/7 | cb550393ae80 |
| jester | 19/23/27/31/35 | 4–7/5–8/6–10/6–11/7–13 | 4/5/6/7/8 | 15/20/25/30/35 | 7/7/8/8/9 | c4c11b4e8fdd |
| leper | 35/42/49/56/63 | 8–16/9–18/10–21/12–23/13–26 | 1/2/3/4/5 | 0/5/10/15/20 | 2/2/3/3/4 | c14f4c5c78cb |
| man_at_arms | 31/37/43/49/55 | 5–9/6–10/7–12/7–13/8–14 | 2/3/4/5/6 | 5/10/15/20/25 | 3/3/4/4/5 | 5a0a1633e12e |
| occultist | 19/23/27/31/35 | 4–7/5–8/6–10/6–11/7–13 | 6/7/8/9/10 | 10/15/20/25/30 | 6/6/7/7/8 | f5717ae1d6a7 |
| plague_doctor | 22/26/30/34/38 | 4–7/5–8/6–10/6–11/7–13 | 2/3/4/5/6 | 0/5/10/15/20 | 7/7/8/8/9 | cdef15f4818a |
| vestal | 24/29/34/39/44 | 4–8/5–10/6–11/6–13/7–14 | 1/2/3/4/5 | 0/5/10/15/20 | 4/4/5/5/6 | 28633552b353 |

### 4. 저항력 데이터 (실제 원본, Resolve 0 기준 후보)
각 값은 원문 % 토큰의 수치. 순서: stun/poison/bleed/disease/move/debuff/death_blow/trap. poison은 게임에서 Blight. trap은 함정 관련 원시 저항 값으로, 정찰된 함정 해제 표시 확률과 구별. 출처는 ZIP 각 info L1.

| Hero ID | 기절 | 중독 | 출혈 | 질병 | 이동 | 약화 | 죽음의 일격 | 함정 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| abomination | 40 | 60 | 30 | 20 | 40 | 20 | 67 | 10 |
| antiquarian | 20 | 20 | 20 | 20 | 20 | 20 | 67 | 10 |
| arbalest | 40 | 30 | 30 | 30 | 40 | 30 | 67 | 10 |
| bounty_hunter | 40 | 30 | 30 | 20 | 40 | 30 | 67 | 40 |
| crusader | 40 | 30 | 30 | 30 | 40 | 30 | 67 | 10 |
| grave_robber | 20 | 50 | 30 | 30 | 20 | 30 | 67 | 50 |
| hellion | 40 | 40 | 40 | 30 | 40 | 30 | 67 | 20 |
| highwayman | 30 | 30 | 30 | 30 | 30 | 30 | 67 | 40 |
| houndmaster | 40 | 40 | 40 | 30 | 40 | 30 | 67 | 40 |
| jester | 20 | 40 | 30 | 20 | 20 | 40 | 67 | 30 |
| leper | 60 | 40 | 10 | 20 | 60 | 40 | 67 | 10 |
| man_at_arms | 40 | 30 | 40 | 30 | 40 | 30 | 67 | 10 |
| occultist | 20 | 30 | 40 | 40 | 20 | 60 | 67 | 10 |
| plague_doctor | 20 | 60 | 20 | 50 | 20 | 50 | 67 | 20 |
| vestal | 30 | 30 | 40 | 30 | 30 | 30 | 67 | 10 |

O1: Buff stat_type=resistance, stat_sub_type=해당 원문 이름. W1: 기절·중독·출혈·이동·약화·함정은 Resolve 레벨당 10pp 증가, 질병·죽음의 일격은 성장 제외. 죽음의 일격 87% 상한(Flagellant 기본 73%는 Wiki, 해당 ZIP에 없음). 함정 해제 표시 기본 후보 = trap + 40pp, 난이도별 해제 저항 별도. 현행 rules/progression 파일과 엔진 대조 전에는 WIKI_SUPPORTED로 표기한다.

### 5. 계산 규칙 증거별 분리
| 규칙 | 내용 | 근거·판정 |
| --- | --- | --- |
| GR-01-A | 장비 선택에서 무기 dmg/crit/spd와 방어구 hp/def/prot의 실제 필드 조회 | E6 VERIFIED_STATIC (150행); 모드 일반화 금지 |
| GR-01-B | 스킬 피해 = 선택 무기의 각 피해 끝값 × (1 + 스킬 dmg 비율), 다른 보정 제외 | O1 DOCUMENTED; 예: 6–12, -50% → 3–6 |
| GR-01-C | 스킬 치명 = 무기 crit + 스킬 crit, 다른 보정 제외 | O1 DOCUMENTED; is_crit_valid 조건 별도 |
| GR-01-D | 스킬 atk는 스킬 기준 명중. ACC MOD는 별도 기여값 | O1 + E6; 무기 atk 비영 값 실제 합산 미검증 |
| GR-01-E | 공격 명중 보정: ACC−DODGE, 역사 패치의 숨은 +5pp와 95% 보장 경계 | O2 DOCUMENTED_HISTORICAL, W2 보강; 연속 실패·특수 조건 및 현행 규칙 파일 미확인 |
| GR-01-F | 턴 순서 SPD + 1~8 무작위값, 동률/기습 별도 | W2 WIKI_SUPPORTED |
| GR-01-G | 직접 피해 PROT 경감, 상한 80%; 치명 피해 일반적으로 최대값 × 1.5 | W2 WIKI_SUPPORTED; 반올림/예외/관통 미확인 |
| GR-01-H | 저항 성장과 함정 해제 후보 | W1 WIKI_SUPPORTED; 실제 현재 설정 파일 미확인 |
| GR-01-I | 기벽 tough → MAXHP10 → max_hp, amount 0.1; 단일 배율 가정 시 33×1.1=36.3 (정수 결과 미정) | E1 + O1; 정적 관계 확인, 최종 HP·반올림 미검증 |
| GR-01-J | 복수 Buff 합연산/곱연산·우선순위·상한·조건 및 실제 실행 | UNKNOWN; GR-04 및 런타임 시험 필요 |

성전사 예: 장비 인덱스 0 → HP 33, DMG 6–12, CRIT 3%, DODGE 5, PROT 원문 0, SPD 무기 1/방어구 0. 기존 E1 smite 레벨0 atk 85%, dmg 0%, crit 0% → 다른 효과 없는 문서상 피해 6–12, 치명 3%. 종족 조건 Unholy Killer 등은 계산하지 않음. Resolve 3의 외부 문헌 기준 기절 70%, 중독 60%, 출혈 60%, 질병 30%, 이동 70%, 약화 60%, 죽음의 일격 67%, 함정 40%; 정찰 함정 해제 기준 후보 80% (난이도 보정 전). 이 값은 실제 게임 실행 확인이 아니라 예측 기준.

### 6. 남은 검증 및 구현 인계
필수 추가 파일: shared/rules.json 및 progression/resolve 관련 실제 정의, shared/buffs/ 전체, effects/ 전체, trinkets/, shared/quirk/, upgrades/heroes/ 및 DLC 5직업 info. 기존 설치 자료의 순정·활성 모드·빌드 식별 필요.
후속 검증 후보: T1 무기/방어구 독립 등급, T2 비영 weapon.atk/armour.spd/prot, T3 Resolve 0~6 저항 및 함정 UI, T4 단일/복수 양·음 Buff 및 조건 불충족, T5 HP·DMG 소수·반올림과 상한, T6 변신·자세·DLC·모드. 각각 원문 해시/게임 빌드/실제 UI·로그/기대/결과 기록. 모든 런타임 NOT_RUN. 계산 결과를 UNKNOWN에서 제품 PASS로 승격하지 않는다. 기존 T05-03 및 A14 의무 차단과 SDD 변경 없음. 새 GR-01-A~J는 연구 세부 키, 공식 REQ/AC/TV 아님.
