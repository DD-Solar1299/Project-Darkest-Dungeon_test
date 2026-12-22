"""Balance analysis (SDD-V3-BA-001): synthetic sources, committed index, no game files."""
import pytest
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.analysis.balance_analysis import BalanceAnalysisService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.settings.balance_profile_storage import BalanceProfileStorage
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_balance import Area, Cell, CellState, difference
from dd_viewer.shared.models.analysis_combat import Estimate, NoteKind
from dd_viewer.shared.models.analysis_systems import CheckState
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_catalog import put, scope
from tests.unit.test_combat_simulation import HERO, fixture

SETS = b'''{"entries":[
{"id":"sun","buffs":["acc10"],"hero_class_requirements":["crusader"],"rarity":"rare","price":7500,"set_id":"pair"},
{"id":"moon","buffs":["hp10"],"hero_class_requirements":["crusader"],"rarity":"rare","price":2500,"set_id":"pair"},
{"id":"curse","buffs":["acc10","frail"],"hero_class_requirements":[],"rarity":"rare"},
{"id":"a1","buffs":[],"rarity":"rare","set_id":"many"},{"id":"a2","buffs":[],"rarity":"rare","set_id":"many"},{"id":"a3","buffs":[],"rarity":"rare","set_id":"many"},
{"id":"other","buffs":["acc10"],"hero_class_requirements":["leper"],"rarity":"rare","price":1}]}'''
MORE = b'{"buffs":[{"id":"frail","stat_type":"combat_stat_multiply","stat_sub_type":"max_hp","amount":-0.1,"rule_type":"always"}]}'


DOTS = b'''effect: .name "Rot" .target "target" .chance 80% .dotPoison 4 .duration 3 .on_hit true .on_miss false .can_apply_on_death true
effect: .name "Hunt" .target "target" .chance 100% .push 1 .on_hit true .on_miss false .monsterType beast
'''
NURSE = HERO.replace(b'"Stun 1" "Self Buff"', b'"Rot" "Hunt" "Nowhere"')


def fill(root):
    fixture(root)
    put(root, "trinkets/set.entries.trinkets.json", SETS)
    put(root, "trinkets/set.sets.trinkets.json", b'{"sets":[{"id":"pair","buffs":["stun20"]},{"id":"many","buffs":["hp10"]}]}')
    put(root, "shared/buffs/more.buffs.json", MORE)
    put(root, "effects/dots.effects.darkest", DOTS)


@pytest.fixture
def balance(tmp_path):
    store = IndexStore()
    refs = []
    for name, kind in (("base", SourceType.BASE_GAME), ("mod", SourceType.LOCAL_MOD)):
        sc = scope(tmp_path / name, kind)
        if name == "base":
            fill(sc.root)
        else:
            put(sc.root, "effects/mod.effects.darkest", b'effect: .name "Stun 1" .target "target" .chance 60% .stun 1 .on_hit true .on_miss false\n')
            put(sc.root, "heroes/guest/guest.info.darkest", HERO)
            put(sc.root, "heroes/nurse/nurse.info.darkest", NURSE)
        report, ok = IndexService(ScannerService(), ParserService(), store).refresh(sc, expected_revision=0, generation=0)
        assert ok and report.complete, report.diagnostics
        refs.append(sc.ref.source_id)
    service = BalanceAnalysisService(store)

    def run(view="skills", raw=False, **filters):
        if view != "trinkets":
            filters.setdefault("heroes", ("crusader",))
        result = service.read(Query("analysis_balance." + view, "english", filters=filters), allowed_sources=tuple(refs))
        return result if raw else result.data
    run.refs = refs
    return run


def cells(report, label, side="before"):
    row = next(r for r in report.rows if label in (r.label, r.node.data_id) and (r.label or r.node.data_id) == label)
    return dict(zip((m.key for m in report.metrics), getattr(row, side))), row


def error(result):
    assert result.status is ResultStatus.ERROR
    return result.errors[0].message_key.rsplit(".", 1)[1]


def test_average_damage_of_one_action(balance):
    data = balance()
    smite, row = cells(data, "smite")
    # 85% × (97% × 9 + 3% × 13.5); dice averages of 6~12 and 9~18
    assert smite["damage"].value.point == pytest.approx(.85 * (.97 * 9 + .03 * 13.5)) and smite["damage"].value.exact
    assert row.roles == (Area.ATTACK,) and row.node.data_id == "crusader"
    lance, _ = cells(data, "holy_lance")
    assert lance["targets"].value.point == 3 and lance["damage"].value.point == pytest.approx(3 * lance["damage_one"].value.point)
    assert (data.static, data.virtual, data.game) == (CheckState.PASS, CheckState.PARTIAL, CheckState.NOT_RUN) and "CF-01" in data.rules


def test_not_done_is_not_zero_and_roles_stay_apart(balance):
    data = balance()
    heal, row = cells(data, "battle_heal")
    assert heal["damage"].state is heal["hit"].state is CellState.NONE and heal["heal"].value.point == 2.5
    assert heal["uses"].value.point == 2 and row.roles == (Area.HEAL,)
    stun, row = cells(data, "stunning_blow")
    assert stun["stun"].value.point == pytest.approx(.9) and row.roles == (Area.ATTACK, Area.CONTROL, Area.SUPPORT)
    assert stun["bleed"].state is CellState.NONE
    assert not hasattr(data, "score")


def test_written_conditions_that_only_widen_an_effect(balance):
    row = cells(balance(heroes=("nurse",)), "stunning_blow")[0]
    assert row["poison"].value.point == pytest.approx(.9 * .8)           # can_apply_on_death true never stops it
    assert row["move"].state is CellState.UNKNOWN                       # only against beasts: not judged
    assert row["stun"].state is CellState.UNKNOWN                       # one written effect has no definition


def test_reference_monster_and_big_targets(balance):
    data = balance(target={"type": "monster", "id": "big_A"})
    assert cells(data, "holy_lance")[0]["targets"].value.point == 2 and data.target == "big_A"
    damage = cells(data, "smite")[0]["damage"].value
    assert damage.low < damage.point < damage.high                      # 4.5~9 after PROT: rounding is not confirmed
    assert error(balance(raw=True, target={"type": "monster", "id": "nobody"})) == "target_missing"


def test_selection_is_never_widened(balance):
    assert error(balance(raw=True, heroes=())) == "empty"
    data = balance(heroes=("crusader", "nobody"))
    assert [(e.subject, e.reason) for e in data.excluded] == [("nobody", "missing")]
    high = balance(before={"skill_level": 1})
    assert {r.label for r in high.rows} == {"smite"} and {e.reason for e in high.excluded} == {"level"}


def test_growth_steps_and_missing_steps(balance):
    data = balance("stats")
    first, second = cells(data, "0")[0], cells(data, "1")[0]
    assert first["max_hp"].value.point == 33 and first["damage_low"].value.point == 6 and second["damage_low"].value.point == 7
    assert second["max_hp"].state is CellState.UNKNOWN                  # no second armour is written


def test_condition_change_names_every_factor(balance):
    data = balance(before={}, after={"torch": 10})
    smite, row = cells(data, "smite", "after")
    change = difference(*(dict(zip((m.key for m in data.metrics), side))["crit"] for side in (row.before, row.after)))
    assert data.factors == ("torch",) and change.point == pytest.approx(.02) and change.certain
    assert balance(before={}, after={"torch": 10, "weapon": 1}).factors == ("torch", "weapon")


def test_source_comparison_uses_the_mod_first(balance):
    mod = {"source": str(balance.refs[1])}
    data = balance(before={}, after=mod)
    after, row = cells(data, "stunning_blow", "after")
    assert after["stun"].value.point == pytest.approx(.9 * .6) and cells(data, "stunning_blow")[0]["stun"].value.point == pytest.approx(.9)
    guest = balance(heroes=("guest",), before={"source": str(balance.refs[0])}, after=mod)
    _, row = cells(guest, "smite")
    assert all(c.state is CellState.UNKNOWN for c in row.before) and row.before_source == "" and row.after_source.startswith("local_mod")
    assert error(balance(raw=True, before={"source": "nowhere"})) == "source_missing"


def test_trinkets_cost_limits_and_sets(balance):
    data = balance("trinkets", hero="crusader", skill="stunning_blow", trinkets=("sun", "moon", "curse", "other", "gone"),
        target={"type": "monster", "id": "bones_A"})
    assert [(e.subject, e.reason) for e in data.excluded] == [("other", "class"), ("gone", "missing")]
    sun, row = cells(data, "sun", "after")
    assert sun["price"].value.point == 7500 and sun["hit"].value.point == pytest.approx(.9) and not row.combination
    assert cells(data, "curse", "after")[0]["price"].state is CellState.UNKNOWN
    curse = cells(data, "curse")
    assert difference(curse[0]["max_hp"], cells(data, "curse", "after")[0]["max_hp"]).point == pytest.approx(-3.3)
    pair, row = cells(data, "pair", "after")
    assert row.combination and pair["price"].value.point == 10000 and pair["stun"].value.point == pytest.approx(.9 * .95)
    many, row = cells(balance("trinkets", hero="crusader", skill="smite", trinkets=("a1", "a2", "a3")), "many", "after")
    assert not row.combination and many["price"].state is CellState.NONE and many["max_hp"].value.point == pytest.approx(36.3)
    ring = balance("trinkets", hero="crusader", skill="smite", trinkets=("ring",)).rows[0]
    assert {n.kind for n in ring.notes} == {NoteKind.NOT_JUDGED, NoteKind.MISSING}
    assert error(balance("trinkets", raw=True, hero="crusader", skill="nothing", trinkets=("ring",))) == "skill_missing"


def test_difference_marks_overlap():
    cell = lambda *v: Cell(CellState.VALUE, Estimate(*v))
    assert not difference(cell(1, 3, 2), cell(2, 4, 3)).certain and difference(cell(1, 1, 1), cell(2, 4, 3)).certain
    assert difference(cell(1, 1, 1), Cell(CellState.UNKNOWN)) is None


@pytest.mark.parametrize("on_disk", (True, False))
def test_profiles_keep_every_revision(tmp_path, on_disk):
    store = BalanceProfileStorage(tmp_path if on_disk else None)
    body = dict(scope="analysis_balance.skills", filters={"heroes": ["crusader"]}, metric_revision=1, metrics=["damage"], rules=["CF-01"])
    first = store.save(name=" My  run ", rows={"a": [[1, 1, 1]]}, **body)
    second = store.save(name="My run", rows={"a": [None]}, profile_id=first["profile_id"], **body)
    assert first["name"] == "My run" and [p["revision"] for p in store.list()] == [2, 1] and second["rows"] != store.list()[1]["rows"]
    with pytest.raises(ValueError):
        store.save(name="", rows={}, **body)
    with pytest.raises(ValueError):
        store.save(name="x", rows={}, profile_id="0" * 32, **body)
    if on_disk:
        file = next(tmp_path.rglob("001.json"))
        file.write_bytes(file.read_bytes().replace(b"My run", b"My fun"))
        assert [p["revision"] for p in store.list()] == [2] and store.load_errors == 1
        assert not list(tmp_path.rglob("*.part"))
