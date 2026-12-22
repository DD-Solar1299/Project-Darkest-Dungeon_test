"""Game system explorer (SDD-V3-GSE-001): synthetic sources, committed index, no game files."""
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.analysis.system_explorer import SystemExplorerService
from dd_viewer.backend.services.analysis.system_table import EFFECT_SYSTEMS, ROLE_OF, RULE_SYSTEMS, STAT_SYSTEMS, SYSTEMS
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_relations import LinkStatus
from dd_viewer.shared.models.analysis_systems import CheckState, InteractionKind, PartRole, Reason, SystemGroup, Verdict
from tests.unit.test_catalog import put, scope

HERO = b'''id_index: .index 0
combat_skill: .id "smite" .level 0 .per_battle_limit 1 .effect "Stun 1" "Dark Pact"
'''
EFFECTS = b'''effect: .name "Stun 1" .target "target" .chance 100% .stun 1 .on_hit true .on_miss false
effect: .name "Dark Pact" .target "performer" .stress 10 .torch_decrease 5 .buff_ids "dark_acc" "gone" .on_hit true .on_miss true
effect: .name "Punish" .target "target" .health_damage 3 .keyStatus stunned .on_hit true
effect: .name "Odd" .new_magic 3
effect: .name "Inline" .target "target" .buff_type "stun_chance" .buff_amount 10%
'''
BUFFS = b'''{"buffs":[
{"id":"dark_acc","stat_type":"combat_stat_add","stat_sub_type":"attack_rating","amount":0.1,"rule_type":"lightbelow","is_false_rule":false,"rule_data":{"float":26,"string":""}},
{"id":"healthy","stat_type":"stun_chance","stat_sub_type":"","amount":0.1,"rule_type":"hpabove","is_false_rule":false,"rule_data":{"float":0.5,"string":""}},
{"id":"not_camp","stat_type":"stress_dmg_percent","amount":0.1,"rule_type":"in_camp","is_false_rule":true,"rule_data":{"float":0,"string":""}},
{"id":"plain","stat_type":"scouting_chance","amount":0.1,"rule_type":"always","is_false_rule":false,"rule_data":{"float":0,"string":""}},
{"id":"typed","stat_type":"combat_stat_add","amount":0.1,"rule_type":"monsterType","rule_data":{"float":0,"string":"unholy"}},
{"id":"strange","stat_type":"brand_new_stat","amount":1,"rule_type":"brand_new_rule"}]}'''


def build(tmp_path):
    store, sc = IndexStore(), scope(tmp_path / "base")
    put(sc.root, "heroes/crusader/crusader.info.darkest", HERO)
    put(sc.root, "effects/base.effects.darkest", EFFECTS)
    put(sc.root, "shared/buffs/base.buffs.json", BUFFS)
    report, ok = IndexService(ScannerService(), ParserService(), store).refresh(sc, expected_revision=0, generation=0)
    assert ok and report.complete, report.diagnostics
    return store, (sc.ref.source_id,)


def read(service, allowed, what, text=None, **filters):
    return service.read(Query("analysis_systems." + what, "english", text=text, filters=filters), allowed_sources=allowed)


def record(tmp_path, kind, data_id, **state):
    store, allowed = build(tmp_path)
    return read(SystemExplorerService(store), allowed, "record", type=kind, id=data_id, state=state).data


def test_table_places_each_key_once():
    for i, table in ((1, EFFECT_SYSTEMS), (2, STAT_SYSTEMS), (3, RULE_SYSTEMS)):
        assert sum(len(row[i]) for row in SYSTEMS.values()) == len(table)
    assert not set(EFFECT_SYSTEMS) & set(ROLE_OF)
    assert {g for row in SYSTEMS.values() for g in row[0]} == set(SystemGroup)


def test_overview_classifies_and_keeps_unclassified(tmp_path):
    store, allowed = build(tmp_path)
    service = SystemExplorerService(store)
    data = read(service, allowed, "overview").data
    by_id = {s.system_id: s for s in data.systems}
    assert (by_id["stun"].effects, by_id["stun"].buffs) == (2, 1)                   # .stun, inline buff_type, stat_type
    assert by_id["torch"].effects == by_id["stress"].effects == 1                   # one definition, several systems
    assert (by_id["combat_stats"].effects, by_id["combat_stats"].buffs, by_id["combat_stats"].through_buffs) == (0, 2, 1)
    assert {(u.channel, u.key) for u in data.unclassified} == {("effect", "new_magic"), ("stat", "brand_new_stat"), ("rule", "brand_new_rule")}
    assert all(u.in_base for u in data.unclassified) and data.no_action == 2 and data.definitions == 11
    combat = read(service, allowed, "overview", group="COMBAT").data.systems
    assert "guard" in {s.system_id for s in combat} and "torch" not in {s.system_id for s in combat}
    assert [s.system_id for s in read(service, allowed, "overview", text="torch_dec").data.systems] == ["torch"]


def test_system_scope_interactions_and_rules(tmp_path):
    store, allowed = build(tmp_path)
    service = SystemExplorerService(store)
    torch = read(service, allowed, "system", system="torch").data
    assert [m.node.data_id for m in torch.members] == ["Dark Pact"] and torch.members[0].users == 1
    assert torch.members[0].evidence_span.startswith("line:2")
    kinds = {(i.system_id, i.kind, i.outgoing) for i in torch.interactions}
    assert kinds == {("combat_stats", InteractionKind.CONDITION, True), ("combat_stats", InteractionKind.REFERENCE, True),
        ("stress", InteractionKind.TOGETHER, True)}                                 # declared together is not a cause
    scope_rows = {(r.kind, r.value): r.count for r in torch.scope}
    assert scope_rows == {("target", "performer"): 1, ("limit", "per_battle_limit"): 1, ("used_by", "combat_skill"): 1}
    stats = read(service, allowed, "system", system="combat_stats").data
    assert [(m.node.data_id, m.through) for m in stats.members] == [("Dark Pact", ("dark_acc",)), ("dark_acc", ()), ("typed", ())]
    assert ("stun", InteractionKind.CONDITION, True) in {(i.system_id, i.kind, True) for i in read(service, allowed, "system", system="damage").data.interactions}
    # Three test states stay separate, and nothing that was not run is a pass.
    rules = read(service, allowed, "rules").data.rules
    assert len(rules) == 15 and all(r.virtual is CheckState.NOT_RUN for r in rules)
    assert {r.rule_id for r in rules if r.game is CheckState.PASS} == {"CF-13", "CF-14"}


def test_record_parts_and_missing_reference(tmp_path):
    data = record(tmp_path, "effect", "Dark Pact")
    roles = {(p.role, p.key, p.value) for p in data.parts}
    assert {(PartRole.DEFINITION, "name", "Dark Pact"), (PartRole.SCOPE, "target", "performer"), (PartRole.ACTION, "stress", "10")} <= roles
    refs = {p.value: (p.status, p.systems) for p in data.parts if p.role is PartRole.REFERENCE}
    assert refs == {"dark_acc": (LinkStatus.RESOLVED, ("combat_stats",)), "gone": (LinkStatus.MISSING, ())}
    assert data.systems == ("stress", "torch", "combat_stats") and [u.data_id for u in data.users] == ["smite"]
    assert (data.static, data.game) == (CheckState.PASS, CheckState.NOT_RUN)
    odd = record(tmp_path / "2", "effect", "Odd")
    assert [p.key for p in odd.parts if p.role is PartRole.UNCLASSIFIED] == ["new_magic"]


def test_conditions_have_three_verdicts(tmp_path):
    store, allowed = build(tmp_path)
    service = SystemExplorerService(store)

    def check(kind, data_id, **state):
        d = read(service, allowed, "record", type=kind, id=data_id, state=state).data
        return d.verdict, d.conditions[0].reason

    assert check("buff", "dark_acc") == (Verdict.UNKNOWN, Reason.NOT_GIVEN)
    assert check("buff", "dark_acc", torch=10) == (Verdict.TRUE, Reason.COMPARED)
    assert check("buff", "dark_acc", torch=80) == (Verdict.FALSE, Reason.COMPARED)
    assert check("buff", "dark_acc", torch=26) == (Verdict.UNKNOWN, Reason.BOUNDARY)
    assert check("buff", "healthy", hp=60)[0] is Verdict.TRUE and check("buff", "healthy", hp=40)[0] is Verdict.FALSE
    assert check("buff", "not_camp", place="camp")[0] is Verdict.FALSE and check("buff", "not_camp", place="room")[0] is Verdict.TRUE
    assert check("buff", "not_camp")[0] is Verdict.UNKNOWN                           # inverting "cannot tell" stays that way
    assert check("buff", "plain")[0] is Verdict.TRUE
    assert check("buff", "typed", torch=10) == (Verdict.UNKNOWN, Reason.UNSUPPORTED)
    assert check("effect", "Stun 1", outcome="miss")[0] is Verdict.FALSE and check("effect", "Stun 1", outcome="hit")[0] is Verdict.TRUE
    # on_hit holds, but the required target state cannot be judged here.
    assert check("effect", "Punish", outcome="hit")[0] is Verdict.UNKNOWN
    assert check("effect", "Punish", outcome="miss") == (Verdict.UNKNOWN, Reason.NOT_STATED)


def test_bad_requests_are_refused(tmp_path):
    store, allowed = build(tmp_path)
    service = SystemExplorerService(store)
    for what, filters in (("nothing", {}), ("system", {"system": "magic"}), ("record", {"type": "buff", "id": "nope"}),
            ("record", {"type": "buff", "id": "plain", "state": {"torch": 500}}), ("record", {"type": "buff", "id": "plain", "state": {"luck": 1}}),
            ("overview", {"group": "MAGIC"})):
        assert read(service, allowed, what, **filters).status is ResultStatus.ERROR
