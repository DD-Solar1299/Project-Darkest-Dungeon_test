"""Codex (도감) categories served from already indexed files: skills, virtue/affliction, items,
narration, journals and media (CV-04, CV-07..CV-11 of SDD-CODEX-VIEW-001).

They reuse the catalog DTOs (CatalogList/CatalogDetail), so one screen, one address form and one
command pair (catalog.list / catalog.get) serve them like every other category. This module only
describes the categories and their DataID forms; it reads nothing.

DataID forms (stable, used in dd1:// addresses):
  skill       hero:<class>:<skill> | camp:<skill> | monster:<monster>:<skill>
  affliction  <trait id>
  item        <type> | <type>:<id>        (gold and provision have an empty id in the game files)
  narration   entry:<narration id> | line:<voice line>
  journal     <page number>
  media       <source-relative file path>
"""
ENTITY_PREFIX = "codex_"


def _category(category_id, ko, en):
    # Names come from per-record keys (see the service), not from one key pattern.
    return {"category_id": category_id, "route_id": "codex." + category_id, "entity_types": (ENTITY_PREFIX + category_id,),
        "name_key": None, "description_key": None, "ko": ko, "en": en}


# CatalogCategory fields as plain data, so the module file can register them without importing the catalog.
CODEX_CATEGORIES = (
    _category("skill", "스킬", "Skills"),
    _category("affliction", "영웅의 기상 / 붕괴", "Virtue / Affliction"),
    _category("item", "아이템", "Items"),
    _category("narration", "내레이션", "Narration"),
    _category("journal", "일지", "Journals"),
    _category("media", "음성 / 영상", "Sound / Video"),
)
CODEX_IDS = tuple(c["category_id"] for c in CODEX_CATEGORIES)

# Row labels shown inside a section, by game language (section titles are UI strings).
LABELS = {
    "kind.hero": ("영웅 스킬", "Hero skill"), "kind.camp": ("야영 스킬", "Camping skill"),
    "kind.monster": ("몬스터 스킬", "Monster skill"),
    "kind.virtue": ("기상", "Virtue"), "kind.affliction": ("붕괴", "Affliction"),
    "kind.entry": ("발동 상황", "Situation"), "kind.line": ("대사", "Voice line"),
    "kind.sound": ("음성", "Sound"), "kind.video": ("영상", "Video"),
    "item.supply": ("보급품", "Supply"), "item.provision": ("식량", "Provision"), "item.gem": ("보석", "Gem"),
    "item.gold": ("금화", "Gold"), "item.heirloom": ("가보", "Heirloom"), "item.quest_item": ("퀘스트 아이템", "Quest item"),
    "item.estate": ("영지 아이템", "Estate item"),
    "item.estate_currency": ("영지 재화", "Estate currency"), "item.shard": ("파편", "Shards"),
    # Narration situations of the original game, by entry id.
    "on.loading_screen_start": ("불러오는 화면", "Loading screen"), "on.quest_start": ("원정 시작", "Quest start"), "on.quest_end_completed": ("원정 성공", "Quest completed"),
    "on.quest_end_not_completed": ("원정 실패·포기", "Quest not completed"), "on.combat_start": ("전투 시작", "Combat start"), "on.kill_monster": ("몬스터 처치", "Monster killed"),
    "on.kill_hero": ("영웅 사망", "Hero killed"), "on.crit_monster": ("몬스터에게 치명타", "Critical hit on a monster"), "on.crit_hero": ("영웅이 치명타를 맞음", "Critical hit on a hero"),
    "on.deaths_door": ("죽음의 문턱", "Death's door"), "on.victory": ("전투 승리", "Victory"), "on.battle_retreat": ("전투 후퇴", "Retreat"),
    "on.battle_retreat_fail": ("후퇴 실패", "Retreat failed"), "on.enter_hallway": ("복도 진입", "Hallway entered"), "on.torchlight_out": ("횃불 꺼짐", "Torch out"),
    "on.torchlight_full": ("횃불 최대", "Torch full"), "on.afflicted": ("붕괴", "Affliction"), "on.virtue": ("기상", "Virtue"),
    "on.hunger": ("허기", "Hunger"), "on.hunger_starve": ("굶주림", "Starving"), "on.obstacle": ("장애물", "Obstacle"),
    "on.curio": ("골동품", "Curio"), "on.trap": ("함정", "Trap"), "on.loot": ("전리품", "Loot"),
    "on.camp": ("야영", "Camp"), "on.recruit_hero": ("영웅 고용", "Hero recruited"), "on.dismiss_hero": ("영웅 해고", "Hero dismissed"),
    "on.upgrade_building": ("건물 강화", "Building upgraded"), "on.town_visit_start": ("마을 도착", "Town visit"), "on.enter_quest_select": ("원정 고르기", "Quest selection"),
    "on.enter_provision_select": ("출정 준비", "Provisioning"), "on.enter_building": ("건물 들어가기", "Building entered"), "on.ancestor_talk": ("선조의 말", "Ancestor talk"),
    "on.heal": ("회복", "Heal"), "on.debuff": ("약화", "Debuff"), "on.inventory_full": ("가방 가득 참", "Inventory full"),
    "on.buff": ("강화", "Buff"), "on.wave_transition": ("다음 무리", "Next wave"),
    "level": ("레벨", "Level"), "position": ("사용 위치", "Position"), "target": ("대상", "Target"),
    "rank": ("열", "rank"), "enemy": ("적", "Enemy"), "ally": ("아군", "Ally"), "self": ("자신", "Self"),
    "all": ("전체", "all"), "one": ("하나", "one"), "random": ("무작위", "random"),
    "hero": ("영웅", "Hero"), "monster": ("몬스터", "Monster"), "type": ("종류", "Type"),
    "buff": ("강화", "buff"), "cost": ("야영 점수", "Camping points"), "use_limit": ("사용 횟수", "Uses"), "chance": ("확률", "Chance"),
    "weight": ("가중치", "Weight"), "condition": ("조건", "Condition"), "difficulty": ("난이도", "Difficulty"),
    "dungeon": ("던전", "Dungeon"), "amount": ("개수", "Amount"), "stack": ("한 칸 최대 개수", "Stack limit"),
    "buy": ("구매가", "Buy price"), "sell": ("판매가", "Sell price"), "page": ("쪽", "Page"),
    "pages": ("쪽 범위", "Pages"), "size": ("크기", "Size"), "format": ("형식", "Format"), "file": ("파일", "File"),
    "event": ("음성 이벤트", "Audio event"), "subtitle": ("자막", "Subtitle"), "order": ("불러오는 순서", "Load order"),
    "common": ("공통 대사", "Common line"), "curio_tag": ("끌리는 골동품 종류", "Curio tag"),
    "upgrade": ("배우는 비용", "Cost to learn"), "shop": ("출정 준비 상점", "Provision shop"),
    "effect": ("효과", "Effects"), "yes": ("예", "yes"), "no": ("아니요", "no"),
    "classes": ("배우는 영웅", "Hero classes"), "every_class": ("모든 영웅", "Every class"),
    "generated": ("붕괴·기상 판정에 나옴", "Can be rolled"), "keep_loot": ("전리품을 챙김", "Keeps loot"),
    "generate_modifier": ("발생 확률 보정", "Roll chance modifier"), "curio_chance": ("골동품에 손댈 확률", "Curio chance"),
    "raid_limit": ("원정당 횟수", "Per raid"), "lines": ("대사 수", "Lines"), "play": ("재생", "Playback"),
    "play": ("재생할 수 있는 화면 열기", "Open the screen that plays it"),
    "make_mod": ("이 항목으로 모드 만들기", "Make a mod from this"),
    "start": ("출정 시 기본 지급", "Starting supply"), "list": ("목록", "List"), "extra_stack": ("추가 보유", "Extra stack"),
}


def label(key, language):
    ko, en = LABELS[key]
    return ko if language.casefold() in ("koreana", "koreanb", "ko") else en
