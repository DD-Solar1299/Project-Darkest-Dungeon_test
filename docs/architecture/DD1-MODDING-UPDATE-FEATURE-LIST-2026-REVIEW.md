# DD1 공식 사이트 및 2026 모딩 변경사항 — 자료 확보·차이 검토 v0.1

2026-12-09 KST / DOCUMENTED_UPDATE / RUNTIME_NOT_RUN. 사용자가 제공한 Red Hook 공식 공지의 한국어 본문 및 Feature List DOCX를 근거로 기록. 공식 공지는 이번 웹 재열람 실패, 홈페이지는 확인. Feature List는 공식 공지가 소개하는 제작자/테스터 작성 문서이며 엔진 소스나 독립 실행 시험 결과가 아니다. 특정 빌드 번호/최소 지원 버전/모든 생략 기본값은 본문에 없음.

## 공식 사이트 및 자료

- [Darkest Dungeon 공식 홈페이지](https://www.darkestdungeon.com/)
- [Ode to Mods Update](https://www.darkestdungeon.com/news/darkest-dungeon-ode-to-mods-update/)
- [Feature List 원문 Google Docs](https://docs.google.com/document/d/1zkAFFAiRS-q11wW06DiSHo5QSGyzACnXgr8CAxW1dfY/edit?tab=t.x0y9ern28ubv)
- [Red Hook 역사적 공식 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757)
- [공식 지원센터](https://redhookgames.zendesk.com/)
- [기존 공식 모드 매니저 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=3823164126) — 본문 미확보.

MR-03 본문 미확보 상태를 사용자 제공 DOCX 확보로 갱신. 원본 파일명 Darkest Dungeon Modding Update _ Feature List.docx, 1,817,136 bytes, SHA256 10983ce7a4a518ad2c2132244e80f7e7922455794d345966d6fb08a31ef30a3f. DOCX 직접 파싱: 223개 문단(빈 문단 포함), 표0, 인라인 이미지4. 텍스트 전부 읽음; 이미지 내용 별도 검증하지 않음. 원문은 [개인 파일 Library](https://chatgpt.com/library/d/6b1844a7ba9c8191b32b9674c9c60c08)에 실제 저장. Google Docs 서버 원본과 바이트/Revision 동일성은 미검증. 문서 첫머리의 툴팁 제작 책임은 모더에게 있다는 주의사항 유지.

## 문서 순서에 따른 변경사항 및 GR 연결

### Effects (GR-02/03/04/08/09/06; DOCX 문단 3–86)
- Daze: .daze duration, Stun Resist 검사, .undaze, dazed keyStatus. 적용 즉시 initiative 재정렬이 아니라 턴 시작에서 해당 턴을 라운드 끝으로 이동. Stun은 Daze 제거, 기절 대상은 Daze 면역. Daze 중복이 자동 Stun으로 바뀌지 않아 별도 .requires_status "dazed" 등의 구현 필요. 정확한 지속·복수 행동·큐 순서 시험은 별도.
- target 선택자 10개: target_hero_random, performer_adjacent_random/performer_adjacents/performer_adjacent_front/performer_adjacent_behind, target_adjacent_random/target_adjacents/target_adjacent_front/target_adjacent_behind, other_trinket. 3+ 슬롯에서 other_trinket은 자신 제외 가장 왼쪽 슬롯(빈 슬롯 가능)을 선택. 슬롯 수 변경 자체의 방법은 문서에 없음.
- .gain_loot: 전투 중 전리품 테이블 추첨을 전투 후 보상에 연결, 전투 밖 미발동. .health_damage_percent: 대상 최대 HP 비례 피해. .dotShuffle: 수행자의 Move Chance 반영.
- .cure_burn, .cure_mortality, .cure_quirk_tags: 각 상태 제거. 마지막은 지정 tag를 가진 긍정/부정 기벽·질병 제거. .force_resist_type: 수행자 status_chance와 대상 지정 저항 검사, 기존 저항 미검사 효과에도 적용.
- .requires_status: keyStatus 조건, .requires_bsrc: Buff Source 조건. .description_tooltip_id: 자동 설명 대신 지정 문자열, has_description=false 무시. .suppress_resist_popup, .suppress_zero_heal_popup, .suppress_bark: 표시 억제(명시 .bark는 후자 영향 없음). 상태량/기간 0 이하 팝업 및 tray 표시 수정.
- .set_trigger_limit, .trigger_limit_minimum_decrease, .trigger_limit_maximum_decrease: 장신구 발동 제한 조정. 소유 limit과 별개.

### Buffs (GR-03/04/08; 문단 87–148)
- 트리거 기반 Effect ID 배열 25개(문서 열거 기준): attack, friendly, move_skill, attack_crit, melee_attack, ranged_attack, riposte, riposte_crit, on_dodge, was_hit, was_hit_all_heroes, was_hit_all_monsters, kill_performer, kill_all_heroes, kill_all_monsters, riposte_kill, was_killed, was_killed_all_heroes, was_killed_all_monsters, quest_start, combat_start, turn_start, turn_end, round_end, battle_finished_successfully. 모두 접미사 _additional_effect_ids. 조건 적용 가능. move_skill은 전투만. attack/attack_crit/melee_attack/ranged_attack은 Trinket Trigger와 달리 Riposte에도 작동한다고 문서 명시. was_hit_all의 heroes/monsters는 아군/적군, kill_all/was_killed_all은 실제 영웅/몬스터. was_killed에서 죽은 개체가 performer와 target. turn_start는 Bleed/Blight/Regen보다 선행. 배열 선언 순서/중첩/재귀 및 모든 발동 순서 미확정.
- 신규 stat_type 7개: effect_chance(stat_sub_type=Effect ID, 다른 상태 확률과 중첩), crit_dmg_multiply/crit_dmg_add(치명타 배율 이전 적용), heal_crit_chance_add/heal_crit_chance_multiply, hp_heal_amount_received(받는 회복량 고정값), disable_combat_skill(stat_sub_type=skill ID). hp_dot_burn_decay_percent 양수는 Burn 감소 속도 증가로 변경.
- ignore_stealth 조건 반영 수정(스킬 클릭 후 대상 선택 사이 조건 변경 시 갱신되지 않음); hp_dot_heal 문자열 Rule crash 및 미충족 팝업 수정; force_negative=true는 표시상 debuff 처리. 실제 수치 부호와 동일 개념 아님.

### Dungeons & Hamlet (GR-09/10/11/12; 문단149–175)
- example_id.cove.1.props: 지역/난이도별 Prop pool 추가 형식, Base 대체가 아니라 추가라고 명시. 정확한 실제 확장자/파일 탐색 규칙과 복수 파일 병합·가중치 실측 필요. 모든 파일 타입의 일반 병합 규칙으로 확대 금지.
- event:/music/mus_battle_example_dungeon_id_hallway: 지역별 FMOD 이벤트 분리.
- battle_modifier: .ignore_hp_scale True: Stygian 및 기타 NG+ Max HP 보정 무시. 몬스터 수신 피해 하한0.
- Town Event specific_recruit: string_data 클래스 ID, number_data 레벨, 항목마다 모집1. event_cost는 embark_party_buff 지원, 비용 지불 후 발동 및 UI 표시. 모집 가능 클래스 전부 파티 제한1일 때 Stagecoach crash 수정.

### Hero Skills (GR-02/05/06/08; 문단176–202)
- .ai_valid False: Act-Out/Charmed 선택 제외. .counts_towards_skill_limit False: 장착 한도 계산 제외. .skill_visible False: 캐릭터 시트 및 강화 메뉴 숨김, 전투에서 표시하려면 upgrades 정의 필요(모든 레벨 불필요). .force_selection True: 해당 스킬 선택 해제 금지.
- 야영 스킬 type=effect, sub_type=Effect ID, selection/requirements/chance/amount 예시. 영웅 사망·이동·몬스터 소환·포획·매혹 사용 회피 권고(문서의 경고, 엔진 강제 금지라고 단정하지 않음). has_description=false 설명 숨김.

### Trinkets & Quirks (GR-06/07/03/04/12; 문단203–223)
- 장신구 트리거 4개 추가: move_skill_additional_effects, quest_start_additional_effects, combat_start_additional_effects, turn_start_additional_effects. Buff의 _ids 접미사와 분리. 모든 장신구 트리거는 더 이상 효과에 Buff Source를 강제하지 않는다고 명시.
- 다중 tray icon 중복 수정. quirk tag 기반 shared/character/disease_overlay_quirk_tag_id.png 및 shared/hero/portrait_icon_quirk_tag_id.png으로 질병/기벽 외형 연결.
- evolution_duration_type: 기존 턴 기준에서 combat_end 또는 quest_end로 전환; evolution_duration_min/max 예시10. 생략 시 기존 턴 기준이라는 문헌 설명과 허용 enum 두 가지 보존. min/max의 정확한 추첨 및 전환/치료/Save 판정은 실측 필요.

## 기존 작업에 반영할 근거

GR v1.0은 제공 원본 스냅샷 관측으로 보존. 신규 문법을 과거 관측에 역삽입하지 않는다. 모드 생성 규격 v0.3 기본 Control2/생략30/정적43/런타임39 상태 불변. 새 문헌은 장신구/기벽의 확장 프로필, 조건·상태·시간 단위·툴팁·리소스·참조/파일 등록 검증 후보에 사용한다. 기본 장신구 7/기벽15/Buff8 공통 필드의 필수 여부는 이 문서로 해결되지 않았다. 다음 실제 시험은 T/Q 기준 모드 등록·부여·효과, 이후 새 트리거/진화 단위 등을 별도 검증. BM01/03 진화, BM02/05/06 조건부 Effect/지역/자원 사례와 대조 시 적용 빌드·해시·문맥을 분리. 2026 문서가 명시한 기능과 BM에서 관측된 구조만으로 신규 엔진 기능 수/실효 로드/동작을 확정하지 않음. V3 MTL/MA/AMM/BA, V4 THM/SYS/DUN/STY 및 V2 제작자 가이드 참고 근거. 실제 제품/게임 실행0, 승인 REQ/AC/TV/SDD/코드/게이트 불변. GitHub 문서만, main 미병합; 원본 DOCX 미커밋, Notion 원본 파일 직접 첨부 아님.

[모드 생성 규격 Master](https://app.notion.com/p/430c68f5db4c814daceec23df4348b12) · [GR 사전](https://app.notion.com/p/42fc68f5db4c81ec9a5fc73288685fb1) · [BM Master](https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c)
