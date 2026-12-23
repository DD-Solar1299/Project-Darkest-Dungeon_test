"""I03/I04 bounded parsing and observed hero declarations; synthetic integration."""
import hashlib
from uuid import uuid4

import pytest

from dd_viewer.backend.parser import formats
from dd_viewer.backend.normalization.normalize import normalize
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.relations import RelationService
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus, Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.parsed import ParseStatus
from dd_viewer.shared.models.related import RelationStatus
from dd_viewer.shared.contracts.query import ResolutionKind


def parse(raw, kind, path="heroes/sample/sample.info.darkest"):
    fp = Fingerprint(hashlib.sha256(raw).hexdigest())
    ref = FileRef(path, source=SourceType.LOCAL_MOD, source_id=uuid4(), exists=True, fingerprint=fp)
    return formats.parse_bytes(ref, kind, raw)


@pytest.mark.parametrize("kind,raw", [
    (FileKind.JSON, b'{"a":[0,1,2,3,4]}'),
    (FileKind.XML, b"<a><b/><c/><d/><e/><f/></a>"),
    (FileKind.DARKEST, b"a:\nb:\nc:\nd:\ne:\nf:\n"),
])
def test_structural_budget_retains_raw(monkeypatch, kind, raw):
    monkeypatch.setattr(formats, "MAX_STRUCTURE_NODES", 4)
    monkeypatch.setattr(formats, "MAX_TOKENS", 4)
    result = parse(raw, kind)
    assert result.status is ParseStatus.ERROR and result.raw == raw
    assert result.fingerprint.digest == hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize("raw", [b'{"x":1e999}', b'{"x":-1e999}', b'{"x":NaN}'])
def test_nonfinite_json_remains_error(raw):
    result = parse(raw, FileKind.JSON)
    assert result.status is ParseStatus.ERROR and result.raw == raw


def test_valid_json_preserves_duplicate_order_and_zero_empty_missing():
    result = parse(b'{"a":0,"a":[],"b":null,"c":1e2}', FileKind.JSON)
    assert result.status is ParseStatus.OK
    assert result.structured.pairs == (("a",0),("a",()),("b",None),("c",100.0))


def test_hero_declaration_occurrences_missing_and_explicit_empty():
    raw = (b'id_index: .index 9\ncrit: .effects "hit" hit\n'
           b'deaths_door: .buffs death .recovery_buffs\n')
    result = parse(raw, FileKind.HERO_INFO)
    report = normalize(result)
    assert report.complete
    hero = next(c for c in report.candidates if c.key.data_type == "hero_class")
    assert [(c.target_type,c.target_data_id) for c in hero.claims] == [
        ("effect","hit"),("effect","hit"),("buff","death")]
    assert hero.claims[0].evidence.span != hero.claims[1].evidence.span
    assert hero.claims[0].evidence.raw_value == '"hit"'
    assert hero.claims[0].evidence.fingerprint == result.fingerprint
    assert [(label,status) for label,status,_ in hero.parsed_data["declared_references"]] == [
        ("crit.effects","DECLARED"),("deaths_door.buffs","DECLARED"),
        ("deaths_door.recovery_buffs","EMPTY"),("deaths_door.recovery_heart_attack_buffs","MISSING")]
    assert result.raw == raw


@pytest.mark.parametrize("line", [
    b'crit: .effects hit .effects other',
    b'crit: .effects hit\ncrit: .effects other',
    b'deaths_door: .buffs " "',
])
def test_ambiguous_or_blank_hero_declaration_does_not_publish(line):
    result = parse(b'id_index: .index 9\n' + line, FileKind.HERO_INFO)
    assert result.status is ParseStatus.OK
    report = normalize(result)
    assert not report.complete and not report.candidates and report.diagnostics


def test_blank_upgrade_code_is_preserved_without_invalid_claim():
    result = parse(b'weapon: .name sample_weapon_1 .upgradeRequirementCode " "',
                   FileKind.HERO_INFO)
    report = normalize(result)
    assert report.complete
    weapon = report.candidates[0]
    assert not weapon.claims
    assert ("upgradeRequirementCode", ('" "',)) in weapon.raw_data


def test_hero_declarations_publish_and_reverse_resolve_with_same_source(tmp_path):
    root = tmp_path / "source"
    hero_dir = root / "heroes" / "sample"
    hero_dir.mkdir(parents=True)
    hero_file = hero_dir / "sample.info.darkest"
    raw = (b'id_index: .index 9\ncrit: .effects hit\n'
           b'deaths_door: .buffs death .recovery_buffs recovery .recovery_heart_attack_buffs heart')
    hero_file.write_bytes(raw)
    (root / "a.effects.darkest").write_bytes(b'effect: .name hit')
    (root / "a.buffs.json").write_bytes(b'{"buffs":[{"id":"death"},{"id":"recovery"},{"id":"heart"}]}')
    st = root.stat()
    scope = SourceScope(SourceRef(uuid4(), SourceType.LOCAL_MOD, uuid4(), 0, SourceStatus.CANDIDATE),
                        root, root_identity=(st.st_dev, st.st_ino))
    store = IndexStore()
    service = IndexService(ScannerService(), ParserService(), store)
    relations = RelationService(store)
    try:
        assert service.refresh(scope, expected_revision=0, generation=0)[1]
        ref = store.resolve("hero_class","sample",scope.ref.source_id).exact_ref
        edges = relations.outgoing(ref)
        assert len(edges) == 4
        assert all(e.resolution is RelationStatus.RESOLVED for e in edges)
        for edge in edges:
            assert any(incoming.from_ref == ref for incoming in relations.incoming(edge.target_ref))
        checkpoint = store.identity_checkpoint()
        assert service.refresh(scope, expected_revision=0, generation=1)[1]
        assert store.resolve("hero_class","sample",scope.ref.source_id).exact_ref == ref
        assert store.identity_checkpoint().entries == checkpoint.entries
        hero_file.write_bytes(raw + b'\ncrit: .effects other')
        # Unfinished refresh (cancelled) keeps the last good snapshot, marked stale.
        assert not service.refresh(scope, expected_revision=0, generation=2, cancelled=lambda: True)[1]
        assert store.get(ref).metadata["stale"]
        assert all(edge.resolution is RelationStatus.UNKNOWN for edge in relations.outgoing(ref))
        assert store.identity_checkpoint().entries == checkpoint.entries
    finally:
        store.close()


def test_base_sized_string_table_is_read_not_refused():
    # Base game dialogue.string_table.xml is ~9.5 MB (12 languages); it must not hit the input limit.
    from dd_viewer.backend.localization.xml_entries import read_localization
    from dd_viewer.backend.workspace import serializer
    from dd_viewer.shared.models.localization import LocalizationStatus
    body = "".join(f'<entry id="k{i}"><![CDATA[{"x" * 180}]]></entry>' for i in range(4400))
    raw = ("<root>" + "".join(f'<language id="l{n}">{body}</language>' for n in range(12)) + "</root>").encode()
    assert len(raw) > 9_400_000
    ref = FileRef("localization/dialogue.string_table.xml", source=SourceType.BASE_GAME, source_id=uuid4(),
        exists=True, fingerprint=Fingerprint(hashlib.sha256(raw).hexdigest()))
    report = read_localization(ref, raw)
    assert report.status is LocalizationStatus.OK and len(report.entries) == 12 * 4400
    assert serializer.MAX_BYTES >= formats.MAX_BYTES


def test_binary_json_says_not_text_and_why_it_is_partial():
    # Real base game: dlc/1117860_arena_mp/trinkets/arena.entries.trinkets.json is not text (probably encrypted).
    raw = bytes.fromhex("750e57055760 8e65826e2e21de72ecbd".replace(" ", "")) * 4
    result = parse(raw, FileKind.TRINKET, "dlc/1117860_arena_mp/trinkets/arena.entries.trinkets.json")
    assert result.status is ParseStatus.ERROR and result.diagnostics == ("not text (binary or encrypted data)",)
    report = normalize(result)
    assert not report.complete and report.diagnostics[0] == "not text (binary or encrypted data)"
