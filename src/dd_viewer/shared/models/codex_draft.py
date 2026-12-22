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

    @property
    def is_json(self):
        return self.output.endswith(".json")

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
        name_key="camping_skill_name_{id}", icon="raid/camping/skill_icons/camp_skill_{id}.png",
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
