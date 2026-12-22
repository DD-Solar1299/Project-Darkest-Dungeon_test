"""Data relation explorer (SDD-V3-DRE-001): synthetic sources, committed index, no game files."""
import pytest
from dd_viewer.backend.services.analysis.relation_explorer import RelationExplorerService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_relations import LinkStatus, RelationKind, RowMark
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_catalog import base_fixture, put, scope

HERO = b'''id_index: .index 0
combat_skill: .id "smite" .level 0 .effect "Stun 1" "nowhere"
combat_skill: .id "smite" .level 1 .effect "Stun 1"
'''
EFFECTS = b'''effect: .name "Stun 1" .chance 100% .buff_ids sharp
effect: .name "Push 1A" .chance 100%
effect: .name "ping" .riposte_effect "pong"
effect: .name "pong" .riposte_effect "ping"
'''
BUFFS = b'{"buffs":[{"id":"sharp"},{"id":"sun_ring_1"}]}'


def game(root):
    base_fixture(root)
    put(root, "heroes/crusader/crusader.info.darkest", HERO)
    put(root, "effects/base.effects.darkest", EFFECTS)
    put(root, "shared/buffs/base.buffs.json", BUFFS)


def mod(root):
    put(root, "heroes/monk/monk.info.darkest", b'id_index: .index 9\ncombat_skill: .id "palm" .level 0 .effect "Stun 1" "dup"\n')
    put(root, "effects/a.effects.darkest", b'effect: .name "dup"\neffect: .name "Push 1A"\n')
    put(root, "effects/b.effects.darkest", b'effect: .name "dup"\n')


def build(tmp_path, with_mod=False, only_mod=False):
    store = IndexStore()
    service = IndexService(ScannerService(), ParserService(), store)
    scopes = [] if only_mod else [scope(tmp_path / "base")]
    if scopes:
        game(scopes[0].root)
    if with_mod or only_mod:
        scopes.append(scope(tmp_path / "mod", SourceType.LOCAL_MOD))
        mod(scopes[-1].root)
    for generation, sc in enumerate(scopes):
        report, ok = service.refresh(sc, expected_revision=0, generation=generation)
        assert ok and report.complete, report.diagnostics
    return store, tuple(s.ref.source_id for s in scopes)


def read(service, allowed, what, text=None, language="english", **filters):
    return service.read(Query("analysis.relations." + what, language, text=text, filters=filters), allowed_sources=allowed)


def ids(tree, **want):
    return [r.node.data_id for r in tree.rows if all(getattr(r, k) == v for k, v in want.items())]


def test_forward_chain_names_the_evidence_and_keeps_missing_targets(tmp_path):
    store, allowed = build(tmp_path)
    tree = read(RelationExplorerService(store), allowed, "explore", type="hero_class", id="crusader", direction="out", depth=3).data
    assert [(r.depth, r.node.data_id, r.kind, r.status) for r in tree.rows] == [
        (1, "smite", RelationKind.OWNERSHIP, LinkStatus.RESOLVED),
        (2, "Stun 1", RelationKind.TRIGGER, LinkStatus.RESOLVED),
        (3, "sharp", RelationKind.MODIFIER, LinkStatus.RESOLVED),
        (2, "nowhere", RelationKind.TRIGGER, LinkStatus.MISSING)]
    stun = tree.rows[1]
    assert stun.parent == 0 and stun.evidence_file.endswith("crusader.info.darkest") and stun.evidence_span.startswith("line:2")
    assert stun.evidence_count == 2                       # both skill levels name it
    assert (tree.direct, tree.indirect, tree.unresolved, tree.unconfirmed) == (1, 2, 1, 0) and tree.complete


def test_reverse_impact_is_direct_and_indirect_with_depth_limit(tmp_path):
    store, allowed = build(tmp_path)
    service = RelationExplorerService(store)
    tree = read(service, allowed, "explore", type="buff", id="sharp", direction="in", depth=4).data
    assert ids(tree, depth=1) == ["Stun 1"]
    assert set(ids(tree, depth=2)) == {"smite", "skeleton_defender_A"}
    assert "crusader" in ids(tree, depth=3) and "crypts" in ids(tree, depth=3)
    assert (tree.direct, tree.indirect) == (1, len({r.node.data_id + r.node.entity_type for r in tree.rows}) - 1)
    short = read(service, allowed, "explore", type="buff", id="sharp", direction="in", depth=1).data
    assert short.depth_limited == 1 and not short.complete and short.rows[0].mark is RowMark.DEPTH_LIMIT


def test_cycle_stops_and_is_not_an_error(tmp_path):
    store, allowed = build(tmp_path)
    service = RelationExplorerService(store)
    tree = read(service, allowed, "explore", type="effect", id="ping", direction="out", depth=6).data
    assert [(r.node.data_id, r.mark) for r in tree.rows] == [("pong", RowMark.NONE), ("ping", RowMark.CYCLE)]
    problems = read(service, allowed, "problems").data
    assert [{n.data_id for n in c} for c in problems.cycles] == [{"ping", "pong"}]
    assert {(p.origin.data_id, p.target_id, p.status) for p in problems.items} == {("smite", "nowhere", LinkStatus.MISSING),
        ("crypts", "ghoul", LinkStatus.MISSING)}
    # No curio definitions were read at all, so those targets are "cannot tell", not missing.
    props = read(service, allowed, "explore", type="dungeon_props", id="crypts", direction="out").data
    assert {r.status for r in props.rows} == {LinkStatus.UNKNOWN}


def test_species_name_links_variants_instead_of_reporting_missing(tmp_path):
    store, allowed = build(tmp_path)
    tree = read(RelationExplorerService(store), allowed, "explore", type="dungeon_mash", id="crypts", direction="out", depth=1).data
    rows = {(r.node.data_id, r.status) for r in tree.rows}
    assert ("skeleton_defender_A", LinkStatus.ALIAS) in rows and ("skeleton_defender_A", LinkStatus.RESOLVED) in rows


def test_other_mod_stays_a_candidate(tmp_path):
    store, allowed = build(tmp_path, with_mod=True)
    service = RelationExplorerService(store)
    tree = read(service, allowed, "explore", type="combat_skill", id="palm", direction="out", depth=2).data
    by_id = {r.node.data_id: r for r in tree.rows}
    assert by_id["Stun 1"].status is LinkStatus.CROSS_SOURCE and not by_id["Stun 1"].confirmed
    assert by_id["sharp"].status is LinkStatus.RESOLVED and not by_id["sharp"].confirmed
    assert by_id["dup"].status is LinkStatus.AMBIGUOUS and tree.unconfirmed == 3  # Stun 1, its buff, and the doubled "dup"
    # The same DataID in two sources stays two records; neither is called the winner.
    found = read(service, allowed, "search", text="push 1a").data
    assert len(found.items) == 2 and all(len(n.also_in) == 1 for n in found.items)
    # Leaving the base game out never links to it, and says so.
    alone = read(service, allowed[1:], "explore", type="combat_skill", id="palm", direction="out").data
    assert alone.base_missing and {r.status for r in alone.rows if r.node.data_id == "Stun 1"} == {LinkStatus.UNKNOWN}


def test_unread_source_makes_missing_unknown(tmp_path):
    store, allowed = build(tmp_path)
    from uuid import uuid4
    tree = read(RelationExplorerService(store), (*allowed, uuid4()), "explore", type="combat_skill", id="smite", direction="out").data
    assert {r.node.data_id: r.status for r in tree.rows}["nowhere"] is LinkStatus.UNKNOWN and tree.incomplete_sources


def test_filters_keep_the_path_and_empty_selection_stays_empty(tmp_path):
    store, allowed = build(tmp_path)
    service = RelationExplorerService(store)
    args = dict(type="hero_class", id="crusader", direction="out", depth=3)
    tree = read(service, allowed, "explore", kinds=("MODIFIER",), **args).data
    assert [(r.node.data_id, r.matches) for r in tree.rows] == [("smite", False), ("Stun 1", False), ("sharp", True)]
    assert tree.hidden == 1 and tree.indirect == 1 and tree.direct == 0
    assert read(service, allowed, "explore", kinds=(), **args).data.rows == ()


def test_search_names_types_and_bad_input(tmp_path):
    store, allowed = build(tmp_path)
    service = RelationExplorerService(store)
    hit = read(service, allowed, "search", text="해골", language="koreana").data
    assert [(n.data_id, n.name) for n in hit.items] == [("skeleton_defender_A", "해골 방패병")]
    assert hit.items[0].address.startswith("dd1://monster.list?id=") and "type=monster" in hit.items[0].explore_address
    assert {n.entity_type for n in read(service, allowed, "search", type="buff").data.items} == {"buff"}
    assert read(service, allowed, "explore", type="buff", id="no").errors[0].message_key == "alpha.analysis.error.record_missing"
    for bad in (dict(depth=9), dict(direction="up"), dict(kinds=("NOPE",))):
        assert read(service, allowed, "explore", type="buff", id="sharp", **bad).status is ResultStatus.ERROR
    assert service.read(Query("analysis.relations.search", "english"), allowed_sources=allowed + allowed,
        cancelled=lambda: True).status in (ResultStatus.OK, ResultStatus.CANCELLED)


@pytest.mark.parametrize("count", [2000])
def test_large_scope_stops_at_row_limit_and_cancels(tmp_path, count):
    root = scope(tmp_path / "big")
    put(root.root, "effects/x.effects.darkest", b"".join(b'effect: .name "e%d" .buff_ids shared\n' % i for i in range(count)))
    put(root.root, "shared/buffs/x.buffs.json", b'{"buffs":[{"id":"shared"}]}')
    store = IndexStore()
    IndexService(ScannerService(), ParserService(), store).refresh(root, expected_revision=0, generation=0)
    service, allowed = RelationExplorerService(store), (root.ref.source_id,)
    assert service.read(Query("analysis.relations.search", "english"), allowed_sources=allowed, cancelled=lambda: True).status is ResultStatus.CANCELLED
    tree = read(service, allowed, "explore", type="buff", id="shared", direction="in").data
    assert tree.row_limited and len(tree.rows) == 1000 and not tree.complete
