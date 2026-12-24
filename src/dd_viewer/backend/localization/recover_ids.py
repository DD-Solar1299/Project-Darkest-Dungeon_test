"""Names for the id hashes of a .loc2: ids that tables show, and ids built from a mod's data.

A wrong guess would need the same 32-bit hash by chance, and even then the text stays in its place,
because the game only compares hashes.
"""
import re

from dd_viewer.backend.localization.key_info import AFFLICTIONS, VIRTUES
from dd_viewer.backend.localization.loc2 import key_hash

MAX_WORDS, MAX_NUMBER, MAX_STEPS = 200_000, 3000, 300
_WORD = re.compile(rb"[A-Za-z0-9_+.\-]{2,80}")
_FORMS = tuple(p.split("{}") for p in (
    "{}", "str_monstername_{}", "str_monster_skill_{}", "str_monster_attack_{}", "hero_class_name_{}", "camping_skill_name_{}",
    "camping_skill_effect_{}", "str_inventory_title_trinket{}", "str_inventory_description_trinket{}", "str_inventory_title_{}",
    "str_inventory_description_{}", "str_inventory_title_supply{}", "str_inventory_description_supply{}",
    "str_inventory_title_provision{}", "str_inventory_description_provision{}", "str_inventory_title_estate{}",
    "str_inventory_description_estate{}", "str_inventory_title_gem{}", "str_inventory_description_gem{}",
    "str_inventory_title_heirloom{}", "str_inventory_description_heirloom{}", "str_inventory_title_quest_item{}",
    "str_inventory_description_quest_item{}", "str_inventory_set_title_{}", "trinket_rarity_{}", "str_inventory_trinket_rarity_{}",
    "str_quirk_name_{}", "str_quirk_description_{}", "str_affliction_name_{}", "str_affliction_description_{}",
    "str_virtue_name_{}", "str_virtue_description_{}", "str_curio_title_{}", "str_curio_content_{}",
    "str_curio_tooltip_investigate_{}", "str_curio_{}", "str_curio_{}_effect", "str_curio_{}_loot", "str_curio_nothing_{}",
    "curio_tooltip_investigate_{}", "curio_type_{}", "trigger_curio_quirk_{}", "trigger_curio_affliction_{}", "dungeon_name_{}",
    "town_name_{}", "str_{}_title", "str_{}_description", "str_{}_summary", "str_district_name_{}", "str_district_title_{}",
    "str_district_description_{}", "str_district_buff_{}", "str_district_buff_name_{}", "town_event_title_{}",
    "town_event_description_{}", "town_event_info_{}", "town_activity_name_{}", "town_activity_description_{}",
    "town_quest_name_{}", "town_quest_description_{}", "town_quest_progress_{}", "str_caretaker_goal_{}", "str_plot_{}_tip",
    "str_plot_{}_audio_line", "str_embarked_on_{}", "str_returned_from_{}_success", "str_returned_from_{}_failure",
    "upgrade_tree_name_{}", "upgrade_tree_tooltip_description_{}", "buff_stat_tooltip_{}", "buff_stat_tooltip_upgrade_discount_{}",
    "buff_rule_tooltip_{}", "buff_rule_tooltip_{}_false", "buff_rule_data_tooltip_{}", "effect_tooltip_{}", "enemy_type_name_{}",
    "resistance_name_{}", "str_skill_mode_info_{}", "str_bark_{}", "town_event_title_first_{}",
    "town_event_description_first_{}", "action_verbose_body_guild_{}", "action_verbose_body_blacksmith_{}",
    "action_verbose_body_camping_trainer_{}", "actor_mode_name_{}", "str_incompatible_party_member_{}",
    "camping_skill_effect_loot_{}"))
_HERO = "hero_class_name_"
# Hero lines whose ids are fixed by the game's data, not by the mod: str_<line>, with and without a state of mind.
_LINES = tuple("""afflicted attack_friendly attack_self back_stress bark_accelerated_stall bark_backingup bark_bigwound bark_bigwound_ally
    bark_bleeddot bark_companionship bark_curiobad bark_curiogood bark_curiomeh bark_deathsdoor bark_deathsdoor_ally bark_deathsdoorsurvive
    bark_deathsdoorsurvive_ally bark_encourage bark_firewood_high bark_firewood_low bark_first_aid bark_hobby bark_hp_heal_dot
    bark_hp_partyhigh bark_hp_partylow bark_hp_selfhigh bark_hp_selflow bark_increasingstress bark_party_great_condition
    bark_party_poor_condition bark_pep_talk bark_poisondot bark_provisions_high bark_provisions_low bark_startmoving bark_stopmoving
    bark_stress bark_stress_camp bark_stress_partyhigh bark_stress_partylow bark_stress_selfhigh bark_stress_selflow bark_torch bark_torch0
    bark_torch_0 bark_torch_1 bark_torch_2 block_buff block_camping_meal block_camping_skill_performer block_camping_skill_target
    block_combat_retreat block_effect block_heal block_item block_move buff_party buff_random_party_member change_pos change_pos_back
    change_pos_fwd combat_knockback combat_wastingtime comment_ally_attack_hit comment_ally_attack_missed comment_ally_hit
    comment_ally_missed comment_curio_interaction comment_move comment_self_hit comment_self_missed comment_trap_triggered consume_item
    critbyhero heal_self heart_attack ignore_command mark_self night_ambush_bark_0 night_ambush_bark_1 night_ambush_bark_2
    night_ambush_bark_3 override_invalid_rejection quest_too_easy quest_too_hard random_command roster_list_bark
    roster_list_darkest_dungeon_survivor_bark roster_list_high_stress_bark roster_list_low_stress_bark roster_list_medium_stress_bark
    stagecoach_roster_full_rejection stress_heal stress_heal_party stress_heal_self virtued wave_curio_room wave_spawn_mash
    wave_dungeon_cove wave_dungeon_crypts wave_dungeon_darkestdungeon wave_dungeon_farm wave_dungeon_town wave_dungeon_warrens
    wave_dungeon_weald""".split())
_ACTIVITIES = ("bar", "brothel", "gambling", "prayer", "meditation", "flagellation", "treatment", "disease_treatment")
_REFUSERS = ("alcoholism", "deviant_tastes", "enlightened", "faithless", "flagellant", "gambler", "god_fearing", "known_cheat",
    "love_interest", "resolution", "unquiet_mind", "witness")
_DISEASES = tuple("disease_vampire_" + s for s in ("passive", "crave", "wasting", "blood_lust"))
# Common lines a hero can answer with its own words: ``crusader+str_prisoner_damage_cauldron_full``.
_SHARED_LINE = re.compile(r"str_(?:bark|boss|control|death|monster|night|prisoner|stagecoach)_|trigger_curio_")
_NUMBERED = ("journal_page_title_", "journal_page_text_", "party_name_", "str_glossary_term_", "str_glossary_term_definition_")
_MOODS = AFFLICTIONS + VIRTUES + _DISEASES + ("masochist", "color_madness")


def tokens_of(raw):
    return {w.decode("ascii").strip(".") for w in _WORD.findall(raw)}


def _hero_forms(ids, moods):
    """The id forms the known heroes use, without the hero: ``+str_bark_hobby``, ``_weapon_0`` ..."""
    moods = dict.fromkeys((*_MOODS, *moods))
    heroes = {k[len(_HERO):] for k in ids if k.startswith(_HERO)}
    forms = {f"+str_{line}{mood}" for line in _LINES for mood in ("", *("_" + m for m in moods))}
    forms |= {f"+str_roster_list_{m}_bark" for m in (*moods, *_ACTIVITIES)}
    forms |= {f"+str_{a}_committed" for a in _ACTIVITIES} | {f"+str_{r}_{a}_rejection" for r in _REFUSERS for a in _ACTIVITIES}
    for key in ids:
        head, plus, rest = key.partition("+")
        if plus and rest.startswith("str_"):
            forms.add("+" + rest)
        elif _SHARED_LINE.match(key):
            forms.add("+" + key)
        else:
            for hero in (h for h in heroes if key.startswith((h + "_weapon_", h + "_armour_"))):
                forms.add(key[len(hero):])
    return forms


def known_ids(own, other, words, heroes, moods=()):
    """{hash: id}. ``own``: ids of the mod's tables, ``other``: ids of other sources, ``words``: ``tokens_of`` its
    data files, ``heroes``: hero classes it brings or changes, ``moods``: ``tokens_of`` its trait files. A real id wins over a built one."""
    own, other = set(own), set(other)
    words = sorted({w for w in words if w} | set(heroes) | {"move", "armour", "weapon"})[:MAX_WORDS]
    out = {}

    def add(before, hashes, after=""):
        start, factor, tail = key_hash(before), pow(53, len(after), 1 << 32), key_hash(after)
        for word, value, size in hashes:
            out[((start * size + value) * factor + tail) & 0xFFFFFFFF] = before + word + after

    def hashed(names):
        return [(w, key_hash(w), pow(53, len(w), 1 << 32)) for w in names]
    all_words, all_heroes = hashed(words), hashed(heroes)
    for before, after in _FORMS:
        add(before, all_words, after)
    for after in _hero_forms(own | other, moods):
        add("", all_heroes, after)
    for hero in heroes:
        add(f"combat_skill_name_{hero}_", all_words)
        add(f"upgrade_tree_name_{hero}.", all_words)
        for line in ("str_bark_", "str_monster_attack_", "trigger_curio_quirk_", "trigger_curio_affliction_"):
            add(f"{hero}+{line}", all_words)
        steps = [w for w in words if w.startswith(hero + "_")][:MAX_STEPS]      # quirks that turn into one another
        pairs = hashed(f"{a}_to_{b}" for a in steps for b in steps)
        add("quirk_transition_", pairs)
        add(f"{hero}+quirk_transition_", pairs)
    numbers = hashed(map(str, range(MAX_NUMBER)))
    for before in _NUMBERED:
        add(before, numbers)
    out.update((key_hash(k), k) for k in other)
    out.update((key_hash(k), k) for k in own)
    return out
