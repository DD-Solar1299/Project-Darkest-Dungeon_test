"""System & overhaul creation (requirement 4): words shared by the service and the screen.

A *creation plan* lists the pieces of one large mod (theme overhaul, story, system, town economy,
campaign), how they lead to or need each other, and which finished mod holds each piece. A plan is
app data only. A *recipe* is a form that writes the files of one connected system.
"""
from dataclasses import dataclass

from dd_viewer.shared.models.address import Address

ROUTE = "tools.creation"
VIEWS = ("plan", "system", "ai", "tools")
PLAN_KINDS = ("overhaul", "story", "system", "economy", "campaign")


@dataclass(frozen=True, slots=True)
class PieceType:
    type_id: str
    domain: str              # hero | codex | monster | curio | dungeon | hamlet | "" (planning only)
    route: str | None        # the screen that makes this piece; None = planning only
    known: str | None = None  # group of IDs in the registered sources
    params: tuple = ()       # address parameters that screen accepts for the type


PIECE_TYPES = (
    PieceType("hero", "hero", "hero.settings", "hero"),
    PieceType("equipment", "hero", "hero.settings"),
    PieceType("trinket", "codex", "codex.settings", "trinket"),
    PieceType("quirk", "codex", "codex.settings", "quirk"),
    PieceType("disease", "codex", "codex.settings", "quirk"),
    PieceType("effect", "codex", "codex.settings", "effect"),
    PieceType("narration", "codex", "codex.settings", "narration"),
    PieceType("video", "codex", "codex.settings", "video"),
    PieceType("monster", "monster", "monster.settings", "monster"),
    PieceType("curio", "curio", "curio.settings", "curio"),
    PieceType("dungeon", "dungeon", "dungeon.settings", "dungeon"),
    PieceType("quest", "dungeon", "dungeon.settings"),
    PieceType("event", "hamlet", "hamlet.settings", "town_event", (("kind", "event"),)),
    PieceType("district", "hamlet", "hamlet.settings", "district", (("kind", "district"),)),
    PieceType("building", "hamlet", "hamlet.settings", "building", (("kind", "building"),)),
    PieceType("system", "", ROUTE, None, (("view", "system"),)),
    PieceType("scene", "", None),
    PieceType("state", "", None),
)
TYPE_BY_ID = {t.type_id: t for t in PIECE_TYPES}
DOMAINS = ("hero", "codex", "monster", "curio", "dungeon", "hamlet")

INTENTS = ("new", "modify", "replace", "extend", "keep")   # what the author means to do with the piece
PROGRESS = ("idea", "making", "made", "excluded")
# What is known about the game side: existing format / parts work but the combination is untested /
# needs an engine change (requirement 5) / needs an outside program (requirement 6) / unknown.
SUPPORT = ("format", "verify", "engine", "external", "unknown")
OUT_OF_DATA = ("engine", "external")
FLOW = ("next", "choice", "success", "fail")
LINK_KINDS = (*FLOW, "needs")

# Requests to an outside AI: ideas for pieces, fill in pieces, lines of dialogue, a second look, a filled-in system form.
AI_KINDS = ("ideas", "fill", "lines", "review", "system")
DECISIONS = ("open", "accepted", "rejected", "held")

# Official DLC folders by the end of their name, and the words people write for them.
DLC_WORDS = {
    "crimson_court": ("crimson court", "핏빛 궁정", "핏빛궁정", "크림슨 코트", "크림슨코트"), "shieldbreaker": ("shieldbreaker", "방패파괴자", "방패 파괴자"),
    "color_of_madness": ("color of madness", "colour of madness", "광기의 색채", "광기의 색"), "musketeer": ("musketeer", "총사", "머스킷티어"),
    "arena_mp": ("butcher", "도살자"),
}

MAX_PIECES, MAX_LINKS, MAX_TEXT, MAX_LINE = 300, 900, 20_000, 200


def creation_address(view=None, plan_id=None):
    params = (("plan", str(plan_id)),) if plan_id else ()
    return Address(ROUTE, params + ((("view", view),) if view else ())).format()


def piece_address(piece):
    """The screen that makes a piece, or None. Only the screen is opened; nothing is filled in or written."""
    found = TYPE_BY_ID[piece["type"]]
    if found.route is None:
        return None
    # The town settings need a record to open on, so its parameters go along only with an existing ID.
    params = found.params if found.domain != "hamlet" else \
        (*found.params, ("id", piece["data_id"])) if piece["data_id"] and piece["intent"] != "new" else ()
    return Address(found.route, params).format()


@dataclass(frozen=True, slots=True)
class FormField:
    key: str
    # text | number | count | choice | check | sample (a record of the registered data; choices = its group)
    # A "keep" number may stay blank: the value of the sample is kept.
    kind: str
    default: object = ""
    choices: tuple = ()


@dataclass(frozen=True, slots=True)
class Recipe:
    recipe_id: str
    fields: tuple            # one value each
    columns: tuple           # one value per row
    start_rows: tuple        # dicts laid over the column defaults
    min_rows: int = 1
    max_rows: int = 12


# stat choice -> ((stat_type, stat_sub_type), ...). Amounts are typed as percent except "speed".
STATS = {
    "none": (),
    "accuracy": (("combat_stat_add", "attack_rating"),),
    "dodge": (("combat_stat_add", "defense_rating"),),
    "crit": (("combat_stat_add", "crit_chance"),),
    "prot": (("combat_stat_add", "protection_rating"),),
    "speed": (("combat_stat_add", "speed_rating"),),
    "damage": (("combat_stat_multiply", "damage_low"), ("combat_stat_multiply", "damage_high")),
    "max_hp": (("combat_stat_multiply", "max_hp"),),
    "stress_received": (("stress_dmg_received_percent", ""),),
    "stress_heal": (("stress_heal_received_percent", ""),),
    "heal_received": (("hp_heal_received_percent", ""),),
    "scouting": (("scouting_chance", ""),),
    "food": (("food_consumption_percent", ""),),
    **{f"resist_{r}": (("resistance", r),) for r in ("stun", "bleed", "poison", "move", "debuff", "disease")},
}
PLAIN_STATS = ("speed",)
# buff rule_type -> what has to be typed: "" nothing, "number", "percent" (stored as a share), "id"
CONDITIONS = {
    "always": "", "lightabove": "number", "lightbelow": "number", "hpabove": "percent", "hpbelow": "percent",
    "stress_above": "number", "stress_below": "number", "afflicted": "", "virtued": "", "at_deaths_door": "",
    "firstroundonly": "", "meleeonly": "", "rangedonly": "", "in_camp": "", "in_corridor": "", "no_trinkets": "",
    "negative_quirk_above": "number", "has_quirk": "id", "in_mode": "id", "in_dungeon": "id", "in_activity": "id",
    "monsterType": "id",
}
CARRIERS = ("quirk_good", "quirk_bad", "disease", "trinket", "effect")
# town event action -> what string_data names: "" nothing, else the kind of ID
ACTIONS = {
    "bonus_currency": "currency", "event_cost": "currency", "roster_stress_heal": "", "free_activity": "activity",
    "activity_lock": "activity", "stage_coach_bonus_recruits": "", "provision_item_type_cost_change": "item_type",
    "provision_item_type_amount_change": "item_type", "bonus_recruit": "hero", "embark_party_buff": "buff", "idle_buff": "buff",
}
MONEY_ACTIONS = ("bonus_currency", "event_cost", "provision_item_type_cost_change", "provision_item_type_amount_change",
                 "free_activity", "activity_lock")
TONES = ("neutral", "good", "bad")

MAP_ROOMS = ("empty", "battle", "battle_curio", "curio", "treasure", "battle_treasure")
MAP_HALLS = ("none", "open", "battle", "trap", "obstacle", "curio")
MODE_FORMS = ("form", "base", "both")
MAP_SIZE = 8                                # rooms per side; the largest base map spans about 50 tiles

_NAMES = (FormField("name", "text"), FormField("name_en", "text"), FormField("text", "text"))


def _event_columns(actions):
    return (*_NAMES, FormField("week", "count", 0), FormField("chance", "number", 10), FormField("cooldown", "count", 5),
            FormField("once", "check", False), FormField("tone", "choice", "neutral", TONES),
            FormField("action", "choice", actions[0], actions), FormField("target", "text"), FormField("amount", "number", 0))


RECIPES = (
    Recipe("progression",
           (FormField("sort", "choice", "disease", ("disease", "quirk")), FormField("natural", "check", True),
            FormField("ending", "choice", "stay", ("stay", "loop", "death")),
            FormField("infect", "check", True), FormField("infect_chance", "number", 30),
            FormField("relief_type", "text"), FormField("relief_item", "text")),
           (*_NAMES, FormField("stat", "choice", "none", tuple(STATS)), FormField("amount", "number", 0),
            FormField("stat2", "choice", "none", tuple(STATS)), FormField("amount2", "number", 0),
            FormField("days_min", "count", 3), FormField("days_max", "count", 5)),
           ({"stat": "resist_disease", "amount": -5}, {"stat": "accuracy", "amount": -5}, {"stat": "max_hp", "amount": -15}), 2, 8),
    Recipe("conditional",
           (FormField("carrier", "choice", "quirk_good", CARRIERS), *_NAMES, FormField("duration", "count", 3)),
           (FormField("condition", "choice", "lightbelow", tuple(CONDITIONS)), FormField("value", "text"),
            FormField("unless", "check", False), FormField("stat", "choice", "accuracy", tuple(STATS)), FormField("amount", "number", 5)),
           ({"value": "26", "stat": "crit", "amount": 5}, {"condition": "lightabove", "value": "75", "stat": "dodge", "amount": -5})),
    # Both start from a record of the registered data, so only values seen in a real file are written.
    Recipe("combat", (FormField("hero", "sample", "", ("hero",)),),
           (FormField("sample", "sample", "", ("effect",)), FormField("skill", "sample", "", ("hero_skill",)), FormField("percent", "keep"), FormField("duration", "keep"),
            FormField("swap", "text"), FormField("skill_buff", "choice", "none", tuple(STATS)), FormField("amount", "number", 0)),
           ({},), 1, 12),
    Recipe("quests", (FormField("after", "text"),),
           (*_NAMES, FormField("sample", "sample", "", ("quest",)), FormField("difficulty", "keep"), FormField("resolve_xp", "keep"),
            FormField("gold", "keep")), ({}, {}), 1, 12),
    # A map of rooms on a grid with a quest that uses it (backend/services/creation/map_file.py).
    Recipe("map", (*_NAMES, FormField("dungeon", "text", "crypts"), FormField("difficulty", "count", 1),
                   FormField("sample", "sample", "plot_tutorial_crypts", ("quest",)), FormField("after", "text"),
                   FormField("resolve_xp", "keep"), FormField("gold", "keep"), FormField("start", "count", 1), FormField("hall", "count", 6),
                   FormField("hall_monsters", "text"), FormField("hall_curio", "text")),
           (FormField("x", "count", 1), FormField("y", "count", 1), FormField("room", "choice", "empty", MAP_ROOMS), FormField("monsters", "text"),
            FormField("curio", "text"), FormField("right", "choice", "none", MAP_HALLS), FormField("up", "choice", "none", MAP_HALLS)),
           ({"right": "open"}, {"x": 2, "right": "open", "up": "open"}, {"x": 3}, {"x": 2, "y": 2}), 2, 26),
    # A second form for a hero, written the way the Abomination does it.
    Recipe("modes", (FormField("hero", "sample", "", ("hero",)), FormField("switch", "sample", "", ("hero_skill",)), FormField("name", "text"), FormField("name_en", "text"),
                     FormField("limit", "keep", 2), FormField("stress", "keep"), FormField("stat", "choice", "none", tuple(STATS)), FormField("amount", "number", 0),
                     FormField("duration", "count", 4)),
           (FormField("skill", "sample", "", ("hero_skill",)), FormField("form", "choice", "form", MODE_FORMS)), ({}, {}), 1, 12),
    Recipe("events", (), _event_columns(tuple(ACTIONS)),
           ({"week": 1, "once": True, "action": "roster_stress_heal", "amount": 10}, {"week": 5, "once": True, "action": "bonus_currency",
             "target": "gold", "amount": 1000}), 1, 24),
    Recipe("economy", (), _event_columns(MONEY_ACTIONS),
           ({"tone": "good", "action": "bonus_currency", "target": "gold", "amount": 1500},
            {"tone": "bad", "action": "event_cost", "target": "gold", "amount": 1000}), 1, 24),
)
# What makes an effect a special combat action, and the field that names another record.
SPECIAL_EFFECTS = {
    "riposte": None, "guard": None, "tag": None, "stealth": None, "set_mode": "mode", "set_monster_class_id": "monster",
    "summon_monsters": "monster", "capture": None, "control": None, "lifedrain": None, "kill_enemy_types": None,
    "steal_buff_stat_type": None, "bonus_action_next_turn": None, "initiative_change": None, "health_damage_blocks": None,
    "refreshes_skill_uses": None, "immobilize": None, "swap_source_and_target": None,
}
RECIPE_BY_ID = {r.recipe_id: r for r in RECIPES}
