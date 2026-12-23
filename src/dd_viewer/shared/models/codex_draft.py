"""Codex Settings: the record types that can go into a mod, and the DTOs passed between the read
service, the mod-making service and the screen. A draft is always the text of one record."""
from dataclasses import dataclass, field
from dd_viewer.shared.models.address import Address

SETTINGS_ROUTE = "codex.settings"


@dataclass(frozen=True, slots=True)
class DraftType:
    type_id: str
    category_id: str                 # catalog category that lists the records
    ko: str
    en: str
    suffix: str                      # indexed files that hold the records
    output: str                      # file made in the mod; {mod} = mod id (free name + fixed suffix = additive)
    container: str                   # JSON array key, or the .darkest line name
    id_field: str = "id"
    name_key: str | None = None
    description_key: str | None = None
    icon: str | None = None          # picture a new record needs
    template: str = ""
    file: str | None = None          # file the user supplies for the record itself (sound bank, video)
    prefix: str = ""                 # start of the codex DataIDs of this type
    suffixes: tuple[str, ...] = ()   # endings of the codex DataIDs of this type; () = any
    has_list: bool = True            # False: always made from the blank template

    @property
    def text_only(self):
        """Only localization entries: the record itself has no file."""
        return not self.output

    @property
    def attached(self):
        """Mod path of the file the user can hand over, as a pattern, or None."""
        return self.file or self.icon

    def draft_id(self, data_id):
        """Codex DataID -> the ID used here, or None when this type cannot make that record."""
        if not data_id.startswith(self.prefix) or self.suffixes and not data_id.casefold().endswith(self.suffixes):
            return None
        return data_id[len(self.prefix):]

    @property
    def is_json(self):
        return not self.output.endswith(".darkest")

    def label(self, language):
        return self.ko if language == "koreana" else self.en


_QUIRK = '{"id": "", "show_explicit_curio_description": false, "random_chance": 1.0, "is_positive": %s, "is_disease": %s, ' \
    '"classification": "physical", "incompatible_quirks": [], "curio_tag": "", "curio_tag_chance": 0, "keep_loot": false, "buffs": []}'

DRAFT_TYPES = (
    DraftType("trinket", "trinket", "장신구", "Trinket", ".entries.trinkets.json", "trinkets/{mod}.entries.trinkets.json", "entries",
        name_key="str_inventory_title_trinket{id}", description_key="str_inventory_description_trinket{id}",
        icon="panels/icons_equip/trinket/inv_trinket+{id}.png",
        template='{"id": "", "buffs": [], "hero_class_requirements": [], "rarity": "common", "price": 1000, "limit": 1, "origin_dungeon": ""}'),
    DraftType("quirk", "quirk", "기벽", "Quirk", "quirk_library.json", "shared/quirk/{mod}.quirk_library.json", "quirks",
        name_key="str_quirk_name_{id}", description_key="str_quirk_description_{id}", template=_QUIRK % ("true", "false")),
    DraftType("disease", "disease", "질병", "Disease", "quirk_library.json", "shared/quirk/{mod}.quirk_library.json", "quirks",
        name_key="str_quirk_name_{id}", description_key="str_quirk_description_{id}", template=_QUIRK % ("false", "true")),
    DraftType("buff", "buff", "버프 / 디버프", "Buff / debuff", ".buffs.json", "shared/buffs/{mod}.buffs.json", "buffs",
        template='{"id": "", "stat_type": "combat_stat_add", "stat_sub_type": "attack_rating", "amount": 0.05, '
            '"remove_if_not_active": false, "rule_type": "always", "is_false_rule": false, "rule_data": {"float": 0, "string": ""}}'),
    DraftType("effect", "effect", "효과", "Effect", ".effects.darkest", "effects/{mod}.effects.darkest", "effect", id_field="name",
        template='effect: .name "" .target "target" .curio_result_type "negative" .chance 100% .stun 1 .on_hit true .on_miss false'),
    DraftType("camping", "skill", "야영 스킬", "Camping skill", "camping_skills.json", "raid/camping/{mod}.camping_skills.json", "skills",
        prefix="camp:", name_key="camping_skill_name_{id}", icon="raid/camping/skill_icons/camp_skill_{id}.png",
        template='{"id": "", "level": 0, "cost": 3, "use_limit": 1, "effects": [{"selection": "self", "requirements": [], '
            '"chance": {"code": "", "amount": 1}, "type": "stress_heal_amount", "sub_type": "", "amount": 10}], "hero_classes": [], '
            '"upgrade_requirements": [{"code": "0", "currency_cost": [{"type": "gold", "amount": 1750}], "prerequisite_requirements": []}]}'),
    DraftType("affliction", "affliction", "기상 / 붕괴", "Virtue / affliction", "trait_library.json",
        "shared/trait/{mod}.trait_library.json", "traits", name_key="str_{kind}_name_{id}", description_key="str_{kind}_description_{id}",
        template='{"id": "", "overstress_type": "affliction", "buff_ids": [], "curio_tag": "", "curio_tag_chance": 0, '
            '"generate_chance_modifier": 1, "is_generated": true, "keep_loot": false, "combat_start_turn_act_outs": [], "reaction_act_outs": []}'),
    DraftType("item", "item", "아이템", "Item", ".inventory.items.darkest", "inventory/{mod}.inventory.items.darkest", "inventory_item",
        name_key="str_inventory_title_{type}{id}", description_key="str_inventory_description_{type}{id}",
        icon="panels/icons_equip/{type}/inv_{type}+{id}.png",
        template='inventory_item: .type "supply" .id "" .base_stack_limit 6 .purchase_gold_value 100 .sell_gold_value 0'),
    # A situation's lines are added to those of the other narration files (DLC and mods do the same).
    DraftType("narration", "narration", "내레이션", "Narration", "narration.json", "audio/{mod}.narration.json", "entries", prefix="entry:",
        template='{"id": "", "tone": "neutral", "chance": 1, "audio_events": [{"queue_only_on_empty": false, "queue_while_audio_playing": true, '
            '"audio_event": "", "chance": 1, "priority": 0, "max_raid_occurrences": 0, "max_town_visit_occurrences": 0, '
            '"max_campaign_occurrences": 0, "filter": "", "check_all_tags": false, "tags": []}]}'),
    DraftType("subtitle", "narration", "대사 자막", "Voice line subtitle", "", "", "", prefix="line:",
        description_key="str_{id}", template='{"id": ""}'),
    DraftType("journal", "journal", "일지", "Journal page", "", "", "",
        name_key="journal_page_title_{id}", description_key="journal_page_text_{id}", template='{"id": ""}'),
    DraftType("sound", "media", "음성", "Sound bank", "", "audio/{id}.{when}.load_order.json", "event_guid_overrides", has_list=False,
        file="audio/secondary_banks/{id}.bank",
        template='{"id": "", "load_when": "campaign", "event_guid_overrides": [{"event_id": "event:/vo/", "guid_override": ""}]}'),
    DraftType("video", "media", "영상", "Video", "", "{id}", "", suffixes=(".ogv",), file="{id}", template='{"id": "video/"}'),
)
DRAFT_BY_ID = {t.type_id: t for t in DRAFT_TYPES}


def settings_address(type_id, data_id, source_id=None):
    """Opens Codex Settings with one record as the starting point. Nothing is written by opening it."""
    source = (("source", str(source_id)),) if source_id is not None else ()
    return Address(SETTINGS_ROUTE, (("type", type_id), ("id", data_id), *source)).format()


@dataclass(frozen=True, slots=True)
class DraftChoice:
    data_id: str                     # as in the codex list, without the "camp:" prefix
    name: str
    source_label: str
    source_id: str


@dataclass(frozen=True, slots=True)
class DraftChoices:
    type_id: str
    items: tuple[DraftChoice, ...]
    known: tuple = field(repr=False)             # ((kind, (ID, ...)), ...) for the ID and reference checks
    source_roots: tuple[str, ...] = field(default=(), repr=False)   # folders a mod is never written into


@dataclass(frozen=True, slots=True)
class DraftBase:
    """One record as the screen starts from it."""
    type_id: str
    data_id: str
    text: str
    path: str
    names: tuple                     # ((language, name, description), ...)


@dataclass(frozen=True, slots=True)
class Draft:
    type_id: str
    text: str
    original_id: str = ""            # "" = made from the blank template
    original_text: str = ""
    names: tuple = ()                # ((language, name, description), ...); blank text = no entry
    original_names: tuple = ()       # names as loaded, for the subtitle line count
    attachment: str = ""             # full path of the picture, sound bank or video to copy into the mod


def _strings(value, count):
    if not isinstance(value, (list, tuple)) or len(value) != count or not all(isinstance(v, str) for v in value):
        raise ValueError("draft fields")
    return tuple(value)


@dataclass(frozen=True, slots=True)
class DraftProject:
    """A saved set of drafts: what the screen shows, so work can go on another day."""
    name: str
    mod_id: str
    title: str
    drafts: tuple                    # (Draft, ...)
    editing: Draft | None = None     # the draft on screen that is not collected yet
    saved_at: str = ""

    def to_json(self):
        def item(draft):
            return {"type": draft.type_id, "text": draft.text, "original_id": draft.original_id, "original_text": draft.original_text,
                "names": [list(n) for n in draft.names], "attachment": draft.attachment, "original_names": [list(n) for n in draft.original_names]}
        return {"name": self.name, "mod_id": self.mod_id, "title": self.title, "saved_at": self.saved_at,
            "drafts": [item(d) for d in self.drafts], "editing": item(self.editing) if self.editing else None}

    @classmethod
    def from_json(cls, data):
        def item(row):
            type_id, *texts = _strings([row[k] for k in ("type", "text", "original_id", "original_text", "attachment")], 5)
            if type_id not in DRAFT_BY_ID:
                raise ValueError("draft type")
            names, start = (tuple(_strings(n, 3) for n in row[k]) for k in ("names", "original_names"))
            return Draft(type_id, *texts[:3], names, start, texts[3])
        name, mod_id, title, saved_at = _strings([data[k] for k in ("name", "mod_id", "title", "saved_at")], 4)
        return cls(name, mod_id, title, tuple(item(d) for d in data["drafts"]), item(data["editing"]) if data["editing"] else None, saved_at)
