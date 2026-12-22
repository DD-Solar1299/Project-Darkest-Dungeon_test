"""Combat simulation (SDD-V3-CS-001): synthetic sources, committed index, no game files."""
import pytest
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.analysis.combat_simulation import CombatSimulationService, _stack
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_combat import ActionStatus, Estimate, NoteKind, TargetKind
from dd_viewer.shared.models.analysis_systems import CheckState, Verdict
from tests.unit.test_catalog import put, scope

HERO = b'''id_index: .index 0
resistances: .stun 40% .poison 30% .bleed 30% .disease 30% .move 40% .debuff 30% .death_blow 67% .trap 10%
weapon: .name "crusader_weapon_0" .atk 0% .dmg 6 12 .crit 3% .spd 1
weapon: .name "crusader_weapon_1" .atk 0% .dmg 7 14 .crit 4% .spd 1 .upgradeRequirementCode 0
armour: .name "crusader_armour_0" .def 5% .prot 0 .hp 33 .spd 0
combat_skill: .id "smite" .level 0 .type "melee" .atk 85% .dmg 0% .crit 0% .launch 12 .target 12
combat_skill: .id "smite" .level 1 .type "melee" .atk 90% .dmg 0% .crit 1% .launch 12 .target 12
combat_skill: .id "stunning_blow" .level 0 .type "melee" .atk 90% .dmg -50% .crit 0% .launch 12 .target 12 .effect "Stun 1" "Self Buff"
combat_skill: .id "holy_lance" .level 0 .type "ranged" .atk 85% .dmg 0% .crit 6% .launch 34 .target ~234
combat_skill: .id "battle_heal" .level 0 .heal 2 3 .launch 1234 .target @1234 .per_battle_limit 2
combat_skill: .id "bulwark" .level 0 .launch 12 .target .effect "Self Buff"
'''
MONSTER = b'''display: .size 1
enemy_type: .id "unholy"
stats: .hp 15 .def 10% .prot 0.25 .spd 0 .stun_resist 25% .poison_resist 10% .bleed_resist 200% .debuff_resist 15% .move_resist 50%
skill: .id "axe" .type "melee" .atk 72.5% .dmg 3 5 .crit 6% .launch 21 .target 12
'''
BIG = MONSTER.replace(b".size 1", b".size 2")
EFFECTS = b'''effect: .name "Stun 1" .target "target" .chance 100% .stun 1 .on_hit true .on_miss false
effect: .name "Self Buff" .target "performer" .chance 100% .protection_rating_add 20% .combat_stat_buff 1 .on_hit true .on_miss true
'''
BUFFS = b'''{"buffs":[
{"id":"hp10","stat_type":"combat_stat_multiply","stat_sub_type":"max_hp","amount":0.1,"rule_type":"always"},
{"id":"hp20","stat_type":"combat_stat_multiply","stat_sub_type":"max_hp","amount":0.2,"rule_type":"always"},
{"id":"acc10","stat_type":"combat_stat_add","stat_sub_type":"attack_rating","amount":0.1,"rule_type":"always"},
{"id":"melee_acc","stat_type":"combat_stat_add","stat_sub_type":"attack_rating","amount":0.05,"rule_type":"meleeonly"},
{"id":"dark_dodge","stat_type":"combat_stat_add","stat_sub_type":"defense_rating","amount":0.05,"rule_type":"lightbelow","rule_data":{"float":26,"string":""}},
{"id":"stun20","stat_type":"stun_chance","stat_sub_type":"","amount":0.2,"rule_type":"always"},
{"id":"scout","stat_type":"scouting_chance","amount":0.1,"rule_type":"always"}]}'''
TRINKETS = b'{"entries":[{"id":"ring","buffs":["acc10","dark_dodge","gone"],"hero_class_requirements":[],"rarity":"common"}]}'
CRUSADER = {"type": "hero_class", "id": "crusader"}
BONES = {"type": "monster", "id": "bones_A"}
DUMMY = {"type": "dummy", "id": "training_dummy"}


def fixture(root):
    put(root, "heroes/crusader/crusader.info.darkest", HERO)
    put(root, "monsters/bones/bones_A/bones_A.info.darkest", MONSTER)
    put(root, "monsters/big/big_A/big_A.info.darkest", BIG)
    put(root, "effects/base.effects.darkest", EFFECTS)
    put(root, "shared/buffs/base.buffs.json", BUFFS)
    put(root, "trinkets/base.entries.trinkets.json", TRINKETS)


def build(tmp_path):
    store, sc = IndexStore(), scope(tmp_path / "base")
    fixture(sc.root)
    report, ok = IndexService(ScannerService(), ParserService(), store).refresh(sc, expected_revision=0, generation=0)
    assert ok and report.complete, report.diagnostics
    return store, (sc.ref.source_id,)


@pytest.fixture
def fight(tmp_path):
    store, allowed = build(tmp_path)
    service = CombatSimulationService(store)

    def run(skill="smite", heroes=(CRUSADER,), monsters=(DUMMY,), actor=("heroes", 0), raw=False, **filters):
        result = service.read(Query("analysis_combat.action", "english", filters=dict(skill=skill, heroes=heroes, monsters=monsters, actor=actor,
            **filters)), allowed_sources=allowed)
        return result if raw else result.data
    run.service, run.allowed = service, allowed
    return run


def stat(unit, name):
    return next(s for s in unit.stats if s.stat == name)


def close(estimate, low, high):
    assert (estimate.low, estimate.high) == (pytest.approx(low), pytest.approx(high))


def test_roster(fight):
    data = fight.service.read(Query("analysis_combat.roster", "english"), allowed_sources=fight.allowed).data
    hero = data.heroes[0]
    assert (hero.weapons, hero.armours, {s.skill_id: s.levels for s in hero.skills}["smite"]) == (2, 1, 2)
    assert {m.node.data_id: m.size for m in data.monsters} == {"big_A": 2, "bones_A": 1}
    assert {n.data_id for n in data.modifiers} >= {"ring", "hp10"}


def test_plain_attack_on_the_dummy(fight):
    data = fight()
    t = data.targets[0]
    close(t.hit, .85, .85), close(t.crit, .03, .03), close(t.damage, 6, 12), close(t.crit_damage, 9, 18), close(t.hp_after, 88, 94)
    assert data.status is ActionStatus.READY and data.target_kind is TargetKind.SINGLE
    assert (data.static, data.virtual, data.game) == (CheckState.PASS, CheckState.PARTIAL, CheckState.NOT_RUN)
    assert {"CF-01", "CF-02", "CF-05"} <= set(data.rules)


def test_target_defence_and_unrounded_range(fight):
    t = fight(monsters=(BONES,)).targets[0]
    close(t.hit, .75, .75), close(t.damage, 4, 9)                       # 6~12 less 25% PROT = 4.5~9
    capped = fight(monsters=(DUMMY,), heroes=({**CRUSADER, "items": (("buff", "acc10"), ("buff", "melee_acc"))},)).targets[0]
    close(capped.hit, .95, 1)                                           # at the cut-off: capped or always hits


def test_modifiers_need_a_met_condition(fight):
    unit = fight(heroes=({**CRUSADER, "items": (("trinket", "ring"), ("buff", "melee_acc"), ("buff", "scout"))},)).units[0]
    assert stat(unit, "attack_rating").value.point == pytest.approx(.15)
    kinds = {n.text.split(" ")[-1] if n.kind is NoteKind.MISSING else n.text.split(" (")[0]: n.kind for n in unit.notes}
    assert kinds == {"ring: dark_dodge": NoteKind.NOT_JUDGED, "gone": NoteKind.MISSING, "scout": NoteKind.UNSUPPORTED}
    dark = fight(heroes=({**CRUSADER, "items": (("trinket", "ring"),)},), environment={"torch": 10}).units[0]
    assert stat(dark, "defense_rating").value.point == pytest.approx(.10) and stat(dark, "crit_chance").value.point == pytest.approx(.05)
    ranged = fight("holy_lance", heroes=(CRUSADER, CRUSADER, {**CRUSADER, "items": (("buff", "melee_acc"),)}), actor=("heroes", 2),
        monsters=(DUMMY, DUMMY)).units[2]
    assert [n.kind for n in ranged.notes] == [NoteKind.NOT_MET]


def test_max_hp_stacking_is_a_range_only_when_unconfirmed(fight):
    assert _stack(100, (), (.1,)) == (pytest.approx(110),) * 3          # measured in the game on 2026-12-09
    one = stat(fight(heroes=({**CRUSADER, "items": (("buff", "hp10"),)},)).units[0], "max_hp").value
    assert one.exact and one.point == pytest.approx(36.3)
    two = stat(fight(heroes=({**CRUSADER, "items": (("buff", "hp10"), ("buff", "hp20"))},)).units[0], "max_hp").value
    close(two, 33 * 1.3, 33 * 1.32)


def test_ranks_and_occupancy(fight):
    big = {"type": "monster", "id": "big_A"}
    assert fight(heroes=(CRUSADER, CRUSADER, CRUSADER), actor=("heroes", 2)).status is ActionStatus.WRONG_RANK
    assert fight(monsters=(big, big, )).valid_targets == (1,)            # the second one stands on ranks 3 and 4
    assert fight(monsters=(DUMMY, DUMMY, DUMMY), target=2).status is ActionStatus.BAD_TARGET
    lance = fight("holy_lance", heroes=(CRUSADER,) * 3, actor=("heroes", 2), monsters=(DUMMY, big))
    assert lance.target_kind is TargetKind.MULTIPLE and [t.index for t in lance.targets] == [1]
    assert fight("holy_lance", heroes=(CRUSADER,) * 3, actor=("heroes", 2)).status is ActionStatus.NO_TARGET
    assert fight(heroes=({**CRUSADER, "hp": 0},)).status is ActionStatus.DOWN
    assert fight(monsters=({**DUMMY, "hp": 0}, DUMMY)).valid_targets == (2,)


def test_heal_is_capped_and_self_skill(fight):
    heal = fight("battle_heal", heroes=(CRUSADER, {**CRUSADER, "hp": 32}), target=1)
    close(heal.targets[0].heal, 2, 3), close(heal.targets[0].hp_after, 33, 33)
    assert heal.targets[0].hit is None and [n.text for n in heal.notes] == ["per_battle_limit 2"]
    own = fight("bulwark")
    assert own.target_kind is TargetKind.SELF and own.valid_targets == (0,) and own.other_effects[0].chance.point == 1


def test_effect_chance_condition_and_resistance_stay_apart(fight):
    data = fight("stunning_blow", monsters=(BONES,), heroes=({**CRUSADER, "items": (("buff", "stun20"),)},))
    stun = data.targets[0].effects[0]
    assert (stun.written_chance, stun.resist, stun.checks[0].verdict) == (1, "stun", Verdict.TRUE)
    assert stun.chance.point == pytest.approx(.95) and [e.effect_id for e in data.other_effects] == ["Self Buff"]
    close(data.targets[0].damage, 2, 5)                                 # 3~6 less 25% = 2.25~4.5


def test_monster_attacks_and_torch(fight):
    lit = fight("axe", monsters=(BONES,), actor=("monsters", 0)).targets[0]
    close(lit.hit, .675, .675), close(lit.damage, 3, 5)
    dark = fight("axe", monsters=(BONES,), actor=("monsters", 0), environment={"torch": 0}).targets[0]
    close(dark.hit, .8, .8), close(dark.crit, .11, .11), close(dark.damage, 3, 7)


def test_same_seed_same_dice(fight):
    a, b = (fight("stunning_blow", monsters=(BONES,), seed=7) for _ in range(2))
    assert a.rolls == b.rolls and a.rolls[0].key == "hit" and not fight().rolls
    seen = [fight("stunning_blow", monsters=(BONES,), seed=s).rolls for s in range(40)]
    assert {r[0].success for r in seen} == {True, False}
    for rolls in seen:
        amounts = [r.amount for r in rolls if r.key == "damage"]
        assert bool(amounts) == rolls[0].success and all(2 <= a <= 7 for a in amounts)
        if not rolls[0].success:
            assert [r.success for r in rolls if r.key == "effect"] == [None]


def test_bad_requests_are_refused(fight):
    for change in (dict(skill="nope"), dict(actor=("heroes", 3)), dict(heroes=(CRUSADER,) * 5), dict(heroes=(BONES,)), dict(seed=-1),
            dict(environment={"torch": 101}), dict(environment={"hp": 10}), dict(heroes=({**CRUSADER, "skill_level": 3},)),
            dict(heroes=({**CRUSADER, "id": "nobody"},)), dict(heroes=({**CRUSADER, "luck": 1},)), dict(heroes=({**CRUSADER, "items": (("spell", "x"),)},))):
        assert fight(raw=True, **change).status is ResultStatus.ERROR
