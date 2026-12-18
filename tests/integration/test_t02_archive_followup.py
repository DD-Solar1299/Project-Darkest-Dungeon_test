"""T02 actual-schema regressions with synthetic inputs; no game files in CI."""
from dataclasses import replace
import hashlib
from uuid import uuid4

import pytest

from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.relations import RelationService
from dd_viewer.backend.relations.policy import RelationStatus
from dd_viewer.backend.normalization.hero_projection import project_hero_files
from dd_viewer.backend.parser.formats import parse_bytes
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus, Fingerprint
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.parsed import ParseStatus
from dd_viewer.shared.contracts.query import Query, PageRequest, ResolutionKind
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.errors import ErrorCode


def put(root, path, raw):
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(raw)
    return file


def scoped(root):
    root.mkdir(parents=True, exist_ok=True)
    st = root.stat()
    return SourceScope(SourceRef(uuid4(), SourceType.USER_CUSTOM, uuid4(), 0, SourceStatus.CANDIDATE),
        root, root_identity=(st.st_dev, st.st_ino))


def parsed(source_id, path, kind, raw):
    ref = FileRef(path, source=SourceType.USER_CUSTOM, source_id=source_id, exists=True,
        fingerprint=Fingerprint(hashlib.sha256(raw).hexdigest()))
    return parse_bytes(ref, kind, raw)


def setup():
    store = IndexStore()
    return store, IndexService(ScannerService(), ParserService(), store)


def test_hero_field_observations_preserve_arity_empty_zero_missing_and_duplicates():
    sid = uuid4()
    info = parsed(sid, "heroes/a/a.info.darkest", FileKind.HERO_INFO,
        b'resistances: .stun 0% .bleed .disease 10% 20% .move 1 .move 2\nweapon: .name w0 .atk 0 .dmg 1 2 .crit 0% .spd 0 .upgradeRequirementCode a\narmour: .name a0 .hp 0 .def 0')
    art = parsed(sid, "heroes/a/a.art.darkest", FileKind.HERO_ART, b'weapon: .name w0 .icon one\narmour: .name a0 .icon two')
    projection = project_hero_files(info, art)
    by_name = {f.name: f for f in projection.resistances}
    assert by_name["stun"].status == "PRESENT" and by_name["stun"].fields[0].values[0].raw == "0%"
    assert by_name["poison"].status == "MISSING" and not by_name["poison"].fields
    assert by_name["bleed"].status == "EMPTY"
    assert by_name["disease"].status == "INVALID_ARITY"
    assert by_name["move"].status == "AMBIGUOUS" and len(by_name["move"].fields) == 2
    weapon = next(c for c in projection.components if c.kind == "weapon")
    fields = {f.name:f for f in weapon.info_values}
    assert [v.raw for v in fields["dmg"].fields[0].values] == ["1","2"]
    assert fields["atk"].fields[0].values[0].raw == "0"
    armour = next(c for c in projection.components if c.kind == "armour")
    assert next(f for f in armour.info_values if f.name == "upgradeRequirementCode").status == "MISSING"
    assert projection.complete  # component pairing only; field observations are independent
    assert projection.info_nodes == info.nodes


@pytest.mark.parametrize("raw", [b'{"x":"\\ud800"}', b'{"\\udfff":0}', b'["\\ud800"]'])
def test_json_lone_surrogate_is_parse_error_not_unstorable_record(raw):
    p = parsed(uuid4(), "x.json", FileKind.JSON, raw)
    assert p.status is ParseStatus.ERROR and p.raw == raw


def test_json_valid_surrogate_pair_remains_supported():
    p = parsed(uuid4(), "x.json", FileKind.JSON, b'{"x":"\\ud83d\\ude00"}')
    assert p.status is ParseStatus.OK and p.structured.pairs[0][1] == "\U0001F600"


def test_upgrade_code_is_candidate_not_auto_resolved_even_if_unique(tmp_path):
    scope = scoped(tmp_path / "mod")
    put(scope.root, "heroes/a/a.info.darkest", b'weapon: .name w0 .upgradeRequirementCode "0"')
    file = put(scope.root, "upgrades/heroes/a.upgrades.json",
        b'{"trees":[{"id":"a.weapon","requirements":[{"code":"0","gold":10}]}]}')
    store, index = setup()
    try:
        assert index.refresh(scope, expected_revision=0, generation=0)[1]
        weapon = store.resolve("weapon", "w0", scope.ref.source_id).exact_ref
        relation = RelationService(store)
        edge = relation.outgoing(weapon)[0]
        assert edge.resolution is RelationStatus.UNKNOWN and edge.target_ref is None
        assert edge.evidence.raw_value == '"0"' and len(edge.candidates) == 1
        tree = store.resolve("upgrade_tree", "a.weapon", scope.ref.source_id).exact_ref
        unique = relation.upgrade_candidates(weapon, tree)
        assert unique.kind is ResolutionKind.UNKNOWN and len(unique.candidates) == 1
        assert relation.incoming(unique.candidates[0]) == ()
        file.write_bytes(b'{"trees":[{"id":"a.weapon","requirements":[{"code":"0","gold":10}]},{"id":"b.weapon","requirements":[{"code":"0","gold":20}]}]}')
        assert index.refresh(scope, expected_revision=0, generation=1)[1]
        weapon = store.resolve("weapon", "w0", scope.ref.source_id).exact_ref
        edge = relation.outgoing(weapon)[0]
        assert edge.resolution is RelationStatus.AMBIGUOUS and len(edge.candidates) == 2
        a = store.resolve("upgrade_tree","a.weapon",scope.ref.source_id).exact_ref
        b = store.resolve("upgrade_tree","b.weapon",scope.ref.source_id).exact_ref
        a_result, b_result = relation.upgrade_candidates(weapon,a), relation.upgrade_candidates(weapon,b)
        assert a_result.kind is b_result.kind is ResolutionKind.UNKNOWN
        assert a_result.candidates[0].record_id != b_result.candidates[0].record_id
    finally:
        store.close()


def test_retire_derived_source_keeps_identity_and_rejects_old_jobs(tmp_path):
    a, b = scoped(tmp_path/"a"), scoped(tmp_path/"b")
    for s in (a,b):
        put(s.root,"effects/a.effects.darkest",b"effect: .name shared")
    before = {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in tmp_path.rglob("*") if p.is_file()}
    store,index = setup()
    try:
        assert index.refresh(a,expected_revision=0,generation=0)[1]
        assert index.refresh(b,expected_revision=0,generation=0)[1]
        old = store.resolve("effect","shared",a.ref.source_id).exact_ref
        q = Query("effect","english",source_filter=(a.ref.source_id,b.ref.source_id),page_request=PageRequest(1))
        cursor = index.query(q).data.next_cursor
        checkpoint = store.identity_checkpoint().entries
        with pytest.raises(ValueError):
            index.retire_source(a,expected_index_revision=0,expected_generation=0)
        store.prepare(a,1)
        with pytest.raises(ValueError):
            index.retire_source(a,expected_index_revision=store.revision,expected_generation=1)
        store.abort(a,1)
        revision = index.retire_source(a,expected_index_revision=store.revision,expected_generation=1)
        assert revision == 3
        assert store.get(old) is None and store.list_inventory(a.ref.source_id) == ()
        assert store.identity_checkpoint().entries == checkpoint
        assert store.resolve("effect","shared",a.ref.source_id).kind is ResolutionKind.UNKNOWN
        assert store.resolve("effect","shared",b.ref.source_id).kind is ResolutionKind.EXACT
        assert index.query(replace(q,page_request=PageRequest(1,cursor))).errors[0].code is ErrorCode.STALE_REVISION
        assert index.query(q).status is ResultStatus.PARTIAL
        with pytest.raises(ValueError):
            index.refresh(a,expected_revision=0,generation=2)
        assert before == {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in before}
    finally:
        store.close()


def test_sql_keyset_pages_preserve_unicode_order_literal_search_and_filter(tmp_path, monkeypatch):
    scope = scoped(tmp_path/"mod")
    ids = [f"unit{i:04}" for i in range(750)] + ["A","a","a%_","ss","ß","한글"]
    raw = "\n".join('effect: .name "'+value+'"' for value in ids).encode()
    put(scope.root,"effects/fixture.effects.darkest",raw)
    store,index = setup()
    try:
        assert index.refresh(scope,expected_revision=0,generation=0)[1]
        def forbidden(**kwargs):
            raise AssertionError("query must not materialize full ref list")
        monkeypatch.setattr(store,"list_refs",forbidden)
        for sort in (("data_id",),("-data_id",)):
            q = Query("effect","english",source_filter=(scope.ref.source_id,),sort=sort,page_request=PageRequest(77))
            seen=[]
            result=index.query(q)
            assert result.status is ResultStatus.OK and result.data.total == len(ids)
            while True:
                seen.extend(item.ref.data_id for item in result.data.items)
                if result.data.next_cursor is None:
                    break
                result=index.query(replace(q,page_request=PageRequest(77,result.data.next_cursor)))
                assert result.status is ResultStatus.OK
            assert seen == sorted(ids,key=lambda value:(value.casefold(),value),reverse=sort==("-data_id",))
        literal = index.query(Query("effect","english",source_filter=(scope.ref.source_id,),text="%_"))
        assert [i.ref.data_id for i in literal.data.items] == ["a%_"]
        folded = index.query(Query("effect","english",source_filter=(scope.ref.source_id,),text="SS"))
        assert [i.ref.data_id for i in folded.data.items] == ["ss","ß"]
        exact = index.query(Query("effect","english",source_filter=(scope.ref.source_id,),filters={"data_id":"a"}))
        assert [i.ref.data_id for i in exact.data.items] == ["a"]
    finally:
        store.close()
