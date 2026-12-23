"""What a localization id names: ``str_monster_skill_groping_hands`` is the name of a monster skill.

The rules are the id patterns seen in the game's own tables and in published mods. The id only says
which text it is; nothing here checks that the named monster, hero or item exists. ``style`` says how
such a text is written (Resource Manager > texts > tone guide picks its rules by it).
"""
from dataclasses import dataclass
import re

STYLES = ("name", "description", "ui", "narration", "record", "hero", "afflicted", "virtued", "monster")
AFFLICTIONS = ("abusive", "depressed", "fearful", "hopeless", "irrational", "masochistic", "paranoid", "selfish")
VIRTUES = ("courageous", "focused", "powerful", "prosperous", "stalwart", "vigorous")

_PLATFORM = re.compile(r"\[([A-Za-z0-9|]+)\]")
_SPEAKER = re.compile(r"([A-Za-z0-9_]+)\+(?=str_)")
_MOOD = re.compile(r"_(" + "|".join(AFFLICTIONS + VIRTUES) + r")(?=_bark\Z|\Z)")
_ORDER = re.compile(r"_?\d+\Z")


@dataclass(frozen=True, slots=True)
class KeyInfo:
    key: str
    kind: str | None                 # None: not a known pattern
    style: str = "ui"
    ident: str = ""                  # the monster, item, quirk ... the text belongs to
    hero: str = ""                   # hero class id, also the speaker of a line
    number: str = ""                 # level, page or order
    mood: str = ""                   # affliction or virtue of the speaker
    platform: str = ""


# (kind, style, pattern); the first match wins. Groups: ident, hero, number.
_RULES = tuple((kind, style, re.compile(pattern + r"\Z")) for kind, style, pattern in (
    ("monster_name", "name", r"str_monstername_(?P<ident>.+)"),
    ("monster_skill", "name", r"str_monster_skill_(?P<ident>.+)"),
    ("hero_class", "name", r"hero_class_name_(?P<ident>.+)"),
    ("camp_skill", "name", r"camping_skill_name_(?P<ident>.+)"),
    ("camp_effect", "description", r"camping_skill_effect_(?P<ident>.+)"),
    ("weapon", "name", r"(?P<hero>[A-Za-z0-9_]+)_weapon_(?P<number>\d+)"),
    ("armour", "name", r"(?P<hero>[A-Za-z0-9_]+)_armour_(?P<number>\d+)"),
    ("trinket", "name", r"str_inventory_title_trinket(?P<ident>.+)"),
    ("trinket_text", "description", r"str_inventory_description_trinket(?P<ident>.+)"),
    ("set_name", "name", r"str_inventory_set_title_(?P<ident>.+)"),
    ("item", "name", r"str_inventory_title_(?P<ident>.+)"),
    ("item_text", "description", r"str_inventory_description_(?P<ident>.+)"),
    ("rarity", "name", r"(?:str_inventory_)?trinket_rarity_(?P<ident>.+)"),
    ("quirk", "name", r"str_quirk_name_(?P<ident>.+)"),
    ("quirk_text", "description", r"str_quirk_description_(?P<ident>.+)"),
    ("affliction", "name", r"str_affliction_name_(?P<ident>.+)"),
    ("affliction_text", "description", r"str_affliction_description_(?P<ident>.+)"),
    ("virtue", "name", r"str_virtue_name_(?P<ident>.+)"),
    ("virtue_text", "description", r"str_virtue_description_(?P<ident>.+)"),
    ("curio", "name", r"str_curio_title_(?P<ident>.+)"),
    ("curio_text", "description", r"str_curio_content_(?P<ident>.+)"),
    ("curio_tooltip", "ui", r"(?:str_)?curio_tooltip_(?P<ident>.+)"),
    ("curio_type", "name", r"curio_type_(?P<ident>.+)"),
    ("curio_result", "description", r"str_curio_(?P<ident>.+)"),
    ("curio_trigger", "description", r"trigger_curio_(?:quirk|affliction)_(?P<ident>.+)"),
    ("dungeon", "name", r"dungeon_name_(?P<ident>.+)"),
    ("building", "name", r"town_name_(?P<ident>.+)"),
    ("building_verbose", "narration", r"building_verbose_(?P<ident>.+)"),
    ("activity", "name", r"town_activity_name_(?P<ident>.+)"),
    ("activity_text", "description", r"town_activity_description_(?P<ident>.+)"),
    ("action_verbose", "narration", r"action_verbose_body_(?P<ident>.+)"),
    ("district", "name", r"str_district_(?:name|title)_(?P<ident>.+)"),
    ("district_text", "description", r"str_district_(?:description|buff|buff_name)_(?P<ident>.+)"),
    ("event", "name", r"town_event_title_(?P<ident>.+)"),
    ("event_text", "narration", r"town_event_description_(?P<ident>.+)"),
    ("event_info", "description", r"town_event_info_(?P<ident>.+)"),
    ("quest", "name", r"town_quest_name_(?P<ident>.+)"),
    ("quest_text", "description", r"town_quest_description_(?P<ident>.+)"),
    ("quest_progress", "ui", r"town_quest_progress_(?P<ident>.+)"),
    ("quest_goal", "ui", r"str_caretaker_goal_(?P<ident>.+)"),
    ("quest_start", "record", r"str_embarked_on_(?P<ident>.+)"),
    ("quest_end", "record", r"str_returned_from_(?P<ident>.+)"),
    ("upgrade", "name", r"upgrade_tree_name_(?P<ident>.+)"),
    ("upgrade_text", "description", r"upgrade_tree_tooltip_(?:description_)?(?P<ident>.+)"),
    ("buff_text", "description", r"buff_stat_tooltip_(?P<ident>.+)"),
    ("buff_rule", "description", r"buff_rule_(?:data_)?tooltip_(?P<ident>.+)"),
    ("buff_source", "name", r"buff_bsrc_(?P<ident>.+)"),
    ("effect_text", "description", r"effect_tooltip_(?P<ident>.+)"),
    ("status_icon", "ui", r"tray_(?:icon|status_bar)_tooltip_(?P<ident>.+)"),
    ("resistance", "name", r"resistance_name_(?P<ident>.+)"),
    ("enemy_type", "name", r"enemy_type_name_(?P<ident>.+)"),
    ("building_level", "description", r"str_(?P<ident>.+)_(?:upgrade_lvl|level)_(?P<number>\d+)\w*"),
    ("stat", "ui", r"str_stat_(?P<ident>.+)"),
    ("resolve", "name", r"str_resolve_(?P<number>\d+)"),
    ("mode_info", "ui", r"str_skill_mode_info_(?P<ident>.+)"),
    ("glossary_text", "description", r"str_glossary_term_definition_(?P<number>.+)"),
    ("glossary", "name", r"str_glossary_term_(?P<number>.+)"),
    ("tutorial_title", "name", r"tutorial_popup_(?P<ident>.+)_title"),
    ("tutorial_text", "description", r"tutorial_popup_(?P<ident>.+)_description"),
    ("journal", "name", r"journal_page_title_(?P<number>.+)"),
    ("journal_text", "record", r"journal_page_text_(?P<number>.+)"),
    ("achievement", "name", r"str_achievement_title_(?P<ident>.+)"),
    ("achievement_text", "description", r"str_achievement_description_(?P<ident>.+)"),
    ("dlc", "name", r"str_dlc_title_(?P<ident>.+)"),
    ("person_name", "name", r"hero_name_(?P<number>\d+)"),
    ("party_name", "name", r"party_name_(?P<number>\d+)"),
    ("help", "ui", r"str_help_(?P<ident>.+)"),
    ("narrator", "narration", r"str_vo_(?P<ident>.+)"),
    ("plot", "ui", r"str_plot_(?P<ident>.+)"),
    ("death", "record", r"str_death_(?P<ident>.+)"),
    ("battle_word", "ui", r"str_ui_(?P<ident>.+)"),
    ("monster_line", "monster", r"str_monster_attack_(?P<ident>.+)"),
    ("option", "ui", r"(?:menu_|options_|modal_|fe_flow_|front_end_|str_controls_|hero_action_|\w+_presence_)(?P<ident>.+)"),
))
# Lines a hero says: (kind, pattern after "str_"). The longer pattern comes first.
_LINES = tuple((kind, re.compile(pattern)) for kind, pattern in (
    ("line_camp_stress", r"bark_stress_camp"), ("line_stress", r"(?:bark_|back_)(?:stress|increasingstress)"),
    ("line_deathsdoor", r"bark_deathsdoor"), ("line_wound", r"bark_bigwound"), ("line_dot", r"bark_\w*dot"),
    ("line_hp", r"bark_hp"), ("line_torch", r"bark_torch"), ("line_supplies", r"bark_(?:provisions|firewood)"),
    ("line_party", r"bark_party"), ("line_curio", r"bark_curio|comment_curio"),
    ("line_move", r"bark_(?:startmoving|stopmoving|backingup)"), ("line_camp", r"bark_(?:pep_talk|hobby|first_aid|encourage)"),
    ("line_bark", r"bark_"), ("line_ally_hit", r"comment_ally_hit"), ("line_ally_missed", r"comment_ally_missed"),
    ("line_ally_attack_hit", r"comment_ally_attack_hit"), ("line_ally_attack_missed", r"comment_ally_attack_missed"),
    ("line_self_hit", r"comment_self_hit"), ("line_self_missed", r"comment_self_missed"),
    ("line_moved_back", r"change_pos_back"), ("line_moved_forward", r"change_pos"),
    ("line_refuse_camp", r"block_camping"), ("line_refuse_heal", r"block_heal"), ("line_refuse_buff", r"block_buff"),
    ("line_refuse_item", r"block_item"), ("line_refuse_move", r"block_move"), ("line_refuse_retreat", r"block_combat_retreat"),
    ("line_disobey", r"(?:random|ignore)_command"), ("line_attack_self", r"attack_self"), ("line_attack_ally", r"attack_friendly"),
    ("line_mark_self", r"mark_self"), ("line_afflicted", r"afflicted"), ("line_virtued", r"virtued"),
    ("line_heal", r"heal_self|stress_heal"), ("line_buff", r"buff_"), ("line_heart_attack", r"heart_attack"),
    ("line_crit", r"critbyhero"), ("line_ambush", r"night_ambush"), ("line_roster", r"roster_list"),
    ("line_town_no", r"\w+_rejection"), ("line_town_yes", r"\w+_committed"), ("line_monster_choice", r"monster_"),
    ("line_quest", r"quest_"),
))
# These lines also exist without a speaker ("str_bark_hobby"): any hero may say them.
_ANY_HERO = re.compile(r"(?:bark|comment|change_pos|block|random_command|ignore_command|attack_self|attack_friendly|mark_self|"
    r"afflicted|virtued|heal_self|stress_heal|buff_party|buff_random|critbyhero|heart_attack_|night_ambush)")
_SHOWS_HERO = re.compile(r"hero_class_name_(.+)|([A-Za-z0-9_]+)\+str_.+|([A-Za-z0-9_]+)_(?:weapon|armour)_\d+")
GAME_HEROES = frozenset(("abomination", "antiquarian", "arbalest", "bounty_hunter", "crusader", "flagellant", "grave_robber", "hellion",
    "highwayman", "houndmaster", "jester", "leper", "man_at_arms", "musketeer", "occultist", "plague_doctor", "shieldbreaker", "vestal"))


def explain(key, heroes=GAME_HEROES):
    """``heroes``: known hero class ids, to split ``combat_skill_name_<hero>_<skill>``."""
    found = _PLATFORM.match(key)
    platform, rest = (found[1], key[found.end():]) if found else ("", key)
    speaker = _SPEAKER.match(rest)
    hero, rest = (speaker[1], rest[speaker.end():]) if speaker else ("", rest)
    if rest.startswith("str_") and (hero or _ANY_HERO.match(rest, 4)):
        body = rest[4:]
        mood = _MOOD.search(_ORDER.sub("", body))
        mood = mood[1] if mood else ""
        style = "afflicted" if mood in AFFLICTIONS else "virtued" if mood else "hero"
        kind = next((kind for kind, pattern in _LINES if pattern.match(body)), "line")
        return KeyInfo(key, kind, style, body if kind == "line" else "", hero, "", mood, platform)
    if rest.startswith("combat_skill_name_"):
        body = rest[len("combat_skill_name_"):]
        owner = max((h for h in heroes if body.startswith(h + "_")), key=len, default="")
        return KeyInfo(key, "hero_skill", "name", body[len(owner) + 1:] if owner else body, owner, platform=platform)
    for kind, style, pattern in _RULES:
        if match := pattern.match(rest):
            groups = match.groupdict()
            return KeyInfo(key, kind, style, groups.get("ident") or "", groups.get("hero") or "",
                groups.get("number") or "", platform=platform)
    return KeyInfo(key, None, platform=platform)


def heroes_in(keys):
    """Hero class ids that a set of ids shows, with those of the game."""
    return GAME_HEROES.union(next(g for g in m.groups() if g) for k in keys if (m := _SHOWS_HERO.fullmatch(k)))


def describe(info, words, names=None):
    """One sentence for a person or an AI. ``words``: UI strings; ``names``: hero id -> shown name."""
    say = lambda name, fallback="": words.get("alpha.texttools.key." + name, fallback)
    if info.kind is None:
        return say("unknown")
    name = (names or {}).get(info.hero) or say("hero." + info.hero)
    hero = f"{name} ({info.hero})" if name else info.hero
    kind = "skill" if info.kind == "hero_skill" and not info.hero else info.kind
    text = say(kind).format(id=info.ident, hero=hero or say("any_hero"), number=info.number)
    if info.mood:
        text += say("mood").format(mood=say("mood." + info.mood))
    if info.platform:
        text += say("platform").format(platform=info.platform)
    return text
