"""Which declaration keys belong to which game system, and the recorded calculation rules.

Keys are the ones observed in original/DLC files or in the game program's own name list
(2026-12-19 survey). The grouping follows the key names (assumption); a key not listed here is
reported as unclassified, never guessed. Rule states come from the 2026-12-20 combat test data.
"""
from dd_viewer.shared.models.analysis_systems import CheckState, GameRule, PartRole, SystemGroup

C, S, R, I = SystemGroup.COMBAT, SystemGroup.STATUS, SystemGroup.RESOURCE, SystemGroup.INTERACTION


def _w(text):
    return tuple(text.split())


def _dot(name):
    """The buff stat family of one damage-over-time kind."""
    return tuple(f"{name}_{x}percent" for x in ("amount_", "amount_received_", "duration_", "duration_received_"))


# system id: (groups, effect fields, buff stat types, buff rule types)
SYSTEMS = {
    "combat_stats": ((C,), _w("combat_stat_buff attack_rating_add attack_rating_multiply crit_chance_add crit_chance_multiply "
        "defense_rating_add defense_rating_multiply protection_rating_add protection_rating_multiply speed_rating_add "
        "speed_rating_multiply speed_rating critical_rating damage_low_multiply damage_high_multiply damage_low_add "
        "damage_high_add max_hp_add max_hp_multiply"), _w("combat_stat_add combat_stat_multiply"), ()),
    "critical": ((C,), (), _w("crit_received_chance crit_dmg_add crit_dmg_multiply heal_crit_chance_add heal_crit_chance_multiply"), ()),
    "damage": ((C,), _w("health_damage health_damage_percent health_damage_blocks lifedrain"),
        _w("damage_received_percent damage_reflect_percent ignore_protection"), ()),
    "resistance": ((C, S), (), ("resistance",), ()),
    "movement": ((C,), _w("push pull shuffletarget shuffleparty instant_shuffle dotShuffle immobilize unimmobilize clear_rank_target"),
        ("move_chance", "shuffle_dot", "shuffle_dot_duration_percent", "shuffle_dot_duration_received_percent"),
        _w("in_rank target_in_rank walking_backwards")),
    "turn_order": ((C,), _w("initiative_change bonus_action_next_turn daze undaze"), (), _w("activated_first activated_last firstroundonly")),
    "surprise": ((C,), (), _w("monsters_surprise_chance party_surprise_chance ambush_chance"), ()),
    "skill_use": ((C,), ("refreshes_skill_uses",), _w("disable_combat_skill disable_combat_skill_attribute"), _w("skill meleeonly rangedonly")),
    "target_choice": ((C,), (), _w("random_target_attack_chance random_target_friendly_chance"), ()),
    "riposte": ((C, I), _w("riposte riposte_on_hit_chance_add riposte_on_miss_chance_add riposte_on_hit_chance_multiply "
        "riposte_on_miss_chance_multiply riposte_effect riposte_validate clear_riposte"), _w("riposte riposte_duration_percent"), ("riposte",)),
    "guard": ((C, I), _w("guard clearguarding clearguarded clearguard swap_source_and_target"),
        _w("guard_blocked guarded ignore_guard guard_duration_percent guard_duration_received_percent"),
        _w("is_guarded is_guarding target_is_guarded target_is_guarding")),
    "death": ((C, S), _w("kill kill_enemy_types cure_mortality"), _w("deathblow_chance"), _w("at_deaths_door ondeathsdoorenter")),
    "summon": ((C, I), _w("summon_monsters summon_count summon_chances summon_ranks summon_limits summon_can_spawn_loot "
        "summon_does_roll_initiatives summon_erase_data_on_roll summon_rank_is_previous_monster_class"), (), ()),
    "transform": ((C, S), _w("set_mode set_monster_class_id set_monster_class_ids set_monster_class_chances set_monster_class_reset_hp "
        "set_monster_class_reset_buffs set_monster_class_reset_scale set_monster_class_clear_initative "
        "set_monster_class_clear_monster_brain_cooldowns set_monster_class_carry_over_hp_min_percent"), (), ("in_mode",)),
    "capture": ((C, I), _w("capture capture_remove_from_party control uncontrol"), (), ()),
    "stun": ((S,), _w("stun unstun"), ("stun_chance",), ()),
    "bleed": ((S,), _w("dotBleed cure_bleed"), ("hp_dot_bleed", "bleed_chance", "cure_bleed_chance", "cure_bleed_received_chance", *_dot("hp_dot_bleed")), ()),
    "poison": ((S,), _w("dotPoison cure_poison"), ("hp_dot_poison", "poison_chance", "cure_poison_chance", "cure_poison_received_chance", *_dot("hp_dot_poison")), ()),
    "burn": ((S,), _w("dotBurn cure_burn controlled_burn_amount controlled_burn_duration"), ("hp_dot_burn", "hp_dot_burn_decay_percent",
        "wildfire_apply_adjacent_targets", "cure_burn_chance", "cure_burn_received_chance", *_dot("hp_dot_burn")), _w("any_is_burning target_is_burning")),
    "mark": ((S, I), _w("tag untag"), ("tag_blocked",), ()),
    "stealth": ((S,), _w("stealth unstealth"), _w("stealth ignore_stealth"), _w("is_stealthed target_is_stealthed")),
    "buff_control": ((S,), _w("clear_debuff steal_buff_source_type steal_buff_stat_type debuffenemy"), _w("debuff_chance buff_duration_percent "
        "effect_chance transfer_buff_from_attacker_chance transfer_debuff_from_attacker_chance"), ("has_buff",)),
    "quirk_disease": ((S,), _w("disease cure_disease cure_quirk_tags gain_random_quirk_positive_percentage gain_random_quirk_negative"),
        _w("remove_negative_quirk_chance quirk_evolution_death_immune quirk_tag_evolution_duration"), _w("has_quirk negative_quirk_above")),
    "vampire": ((S,), _w("remove_vampire xform_vampire"), ("vampire_evolution_duration",), _w("is_vampire target_is_vampire")),
    "health": ((R,), _w("heal heal_percent dotHpHeal add_current_hp reset_hp can_crit_heal antihealaoe"), ("hp_heal_percent", "hp_heal_received_percent",
        "hp_heal_amount", "hp_heal_amount_received", "hp_dot_heal", *_dot("hp_heal_dot")), _w("hpabove hpbelow target_hpabove target_hpbelow")),
    "stress": ((R, S), _w("stress healstress dotStress clearDotStress clearvirtue"), ("stress_dmg_percent", "stress_dmg_received_percent", "stress_heal_percent",
        "stress_heal_received_percent", "stress_on_miss", "stress_from_idle_in_town", "heartattack_stress_heal_percent", "resolve_check_percent",
        "stress_dot", *_dot("stress_dot")), _w("stress_above stress_below afflicted virtued")),
    "torch": ((R,), _w("torch_increase torch_decrease"), _w("torch_increase_percent torch_decrease_percent torchlight_burn_percent"), _w("lightabove lightbelow")),
    "items": ((R, I), _w("item use_item_type use_item_id gain_trinket gain_random_trinket destroy_trinket gain_loot is_in_inventory"),
        _w("food_consumption_percent starving_damage_percent shard_consume_percent shard_reward_percent"),
        _w("has_item_id has_item_type no_trinkets quest_uses_remaining_above")),
    "town": ((R, I), ("guaranteed_town_event",), _w("activity_side_effect_chance upgrade_discount resolve_xp_bonus_percent"), ("in_activity",)),
    "exploration": ((R, I), (), ("scouting_chance",), _w("in_corridor in_room in_dungeon in_camp")),
    "curio": ((I,), _w("curio skips_endless_wave_curio"), (), ()),
}
EFFECT_SYSTEMS, STAT_SYSTEMS, RULE_SYSTEMS = ({k: s for s, row in SYSTEMS.items() for k in row[i]} for i in (1, 2, 3))
# Effects may write a buff inline: .buff_type holds a stat type.
INLINE_STAT = "buff_type"
# .keyStatus (state the target must already have) -> system.
KEY_STATUS = {"stunned": "stun", "bleeding": "bleed", "poisoned": "poison", "blighted": "poison", "burning": "burn",
    "tagged": "mark", "marked": "mark", "stealthed": "stealth", "guarded": "guard"}

ROLES = {
    PartRole.DEFINITION: _w("name"),
    PartRole.SCOPE: _w("target performer_rank_target spawn_target_actor_base_class_id"),
    PartRole.CHANCE: _w("chance"),
    PartRole.CONDITION: _w("on_hit on_miss monsterType keyStatus requires_kill_target can_apply_on_death can_apply_on_corpse requires_status "
        "virtue_blockable_chance affliction_blockable_chance trigger_limit_minimum_increase trigger_limit_maximum_increase"),
    PartRole.RESULT: _w("duration buff_type buff_sub_type buff_amount buff_duration_type buff_source_type source_heal_type damage_type damage_source_type "
        "damage_source_data dotSource"),
    PartRole.REFERENCE: _w("buff_ids"),
    PartRole.OPTION: _w("queue apply_once apply_with_result curio_result_type has_description crit_doesnt_apply_to_roll skill_instant is_trigger_effect "
        "dot_irresistible buff_is_clear_debuff_valid bark cure actor_dot suppress_bark suppress_resist_popup suppress_zero_heal_popup force_resist_type"),
}
ROLE_OF = {k: role for role, keys in ROLES.items() for k in keys}

N, P, H = CheckState.NOT_RUN, CheckState.PASS, CheckState.PARTIAL
# (id, systems, formula, value read from the original file, real-game result, open question recorded)
RULES = tuple(GameRule(i, s, f, static, N, game, is_open) for i, s, f, static, game, is_open in (
    ("CF-01", ("combat_stats",), "clamp(skill.atk + ACC - DODGE, ?, 0.95)", H, N, True),
    ("CF-02", ("critical", "damage"), "damage * 1.5", P, N, True),
    ("CF-03", ("stun", "bleed", "poison", "burn", "movement", "resistance", "buff_control"), "chance + skill_mods - resist (crit: roll - 0.2)", H, N, True),
    ("CF-04", ("combat_stats", "health"), "base * (1 + Σa)  |  base * Π(1 + a)", N, H, True),
    ("CF-05", ("combat_stats", "damage", "health"), "floor | ceil | nearest", N, N, True),
    ("CF-06", ("torch",), "75< / 50<x≤75 / 25<x≤50 / 0<x≤25 / ≤0", H, N, True),
    ("CF-07", ("torch",), "torch > N ?  |  torch < N ?", N, N, True),
    ("CF-08", ("combat_stats",), "(hit and on_hit) or (miss and on_miss)", N, N, True),
    ("CF-09", ("buff_control", "turn_order"), "duration N", N, N, True),
    ("CF-10", ("death", "stress"), "8 (100%), 4 (25%)  /  4, 2", P, N, True),
    ("CF-11", ("critical", "stress"), "-3 (100%), -3 (25%)  /  +10 (100%), +5 (50%)", P, N, True),
    ("CF-12", ("stress",), "clamp(0.75 ± x, 0.05, 0.99)", H, N, True),
    ("CF-13", (), "last read definition", N, P, False),
    ("CF-14", ("items",), "first read definition", N, P, False),
    ("CF-15", ("turn_order",), "0.7 + 0.05 * tries", P, N, True),
))
