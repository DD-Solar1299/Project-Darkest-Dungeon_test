"""T02-02..09 synthetic read-only data foundation tests, not DD1 acceptance."""
import hashlib
import os
from pathlib import Path
import struct
from uuid import uuid4
import zlib

import pytest

from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus, Fingerprint
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.inventory import FileKind, ScanMode, ScanStatus, DeltaKind, HashStatus
from dd_viewer.shared.models.parsed import ParseStatus, JsonObject
from dd_viewer.shared.contracts.query import ResolutionKind
from dd_viewer.backend.discovery.sources import inspect_root, steam_library_paths, steam_manifest, steam_candidates, local_mod_candidates
from dd_viewer.backend.discovery.scanner import scan, classify
from dd_viewer.backend.discovery.manifest import compare_manifest, ManifestStatus
from dd_viewer.backend.parser.formats import parse_bytes
from dd_viewer.backend.normalization.normalize import normalize
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.source import SourceService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.relations import RelationService
from dd_viewer.backend.relations.policy import RelationStatus
from dd_viewer.backend.localization.xml_entries import read_localization, resolve_localization, LocalizationStatus
from dd_viewer.backend.resources.metadata import inspect_set, png_size, ResourceStatus


def put(root, rel, raw):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def scope(root, source=SourceType.BASE_GAME, exclusions=()):
    root.mkdir(parents=True, exist_ok=True)
    st = root.stat()
    return SourceScope(SourceRef(uuid4(), source, uuid4(), 0, SourceStatus.CANDIDATE),
        root, exclusions, root_identity=(st.st_dev, st.st_ino))


def ref(s, path, raw):
    return FileRef(path, source=s.ref.source_type, exists=True, source_id=s.ref.source_id,
        fingerprint=Fingerprint(hashlib.sha256(raw).hexdigest()))


def base_structure(root):
    for name in ("heroes", "effects", "shared", "mods"):
        (root / name).mkdir(parents=True)
    put(root, "_windows/Darkest.exe", b"synthetic-not-executable")


class MemorySettings:
    def __init__(self):
        self.scopes = ()

    def list_scopes(self):
        return self.scopes

    def replace(self, expected, updated):
        assert self.scopes == expected
        self.scopes = updated


def test_source_preview_apply_and_base_mod_exclusion(tmp_path):
    root = tmp_path / "synthetic game"
    base_structure(root)
    mod = root / "mods" / "modA"
    put(mod, "project.xml", b"<project/>")
    service = SourceService(MemorySettings())
    candidate = service.preview(root, SourceType.BASE_GAME)
    assert candidate.status is SourceStatus.CANDIDATE and candidate.exclusions == ("mods",)
    with pytest.raises(ValueError):
        service.apply_selected(candidate, confirmed=False)
    registered, refresh = service.apply_selected(candidate, confirmed=True)
    assert refresh.source_id == registered.ref.source_id
    assert service.apply_selected(candidate, confirmed=True) == (registered, None)
    mods = local_mod_candidates(root / "mods")
    assert len(mods) == 1
    mod_scope, _ = service.apply_selected(mods[0], confirmed=True)
    assert mod_scope.ref.source_id != registered.ref.source_id
    assert not any(e.ref.path.startswith("mods/") for e in scan(registered, generation=0).entries)
    assert any(e.ref.path == "project.xml" for e in scan(mod_scope, generation=0).entries)


def test_source_missing_invalid_empty_and_save(tmp_path):
    assert inspect_root(tmp_path / "missing", SourceType.LOCAL_MOD).status is SourceStatus.MISSING
    empty = tmp_path / "empty"
    empty.mkdir()
    assert inspect_root(empty, SourceType.LOCAL_MOD).status is SourceStatus.EMPTY
    assert inspect_root(empty, SourceType.BASE_GAME).status is SourceStatus.INVALID
    with pytest.raises(ValueError):
        inspect_root(empty, SourceType.SAVE)


def test_source_second_base_rests_and_overlapping_custom_refused(tmp_path):
    one, two = tmp_path / "one", tmp_path / "two"
    base_structure(one)
    base_structure(two)
    service = SourceService(MemorySettings())
    service.apply_selected(service.preview(one, SourceType.BASE_GAME), confirmed=True)
    service.apply_selected(service.preview(two, SourceType.BASE_GAME), confirmed=True)
    assert [s.root for s in service.list_scopes()] == [one, two] and [s.root for s in service.used_scopes()] == [one]
    nested = one / "custom"
    put(nested, "project.xml", b"<project/>")
    with pytest.raises(ValueError):
        service.apply_selected(service.preview(nested, SourceType.USER_CUSTOM), confirmed=True)


def test_steam_metadata_and_non_numeric_workshop(tmp_path):
    assert steam_library_paths('"libraryfolders" { "0" "C:/Steam" "1" { "path" "D:/Library" } }') == ("C:/Steam", "D:/Library")
    text = '"AppState" { "appid" "262060" "installdir" "DD" "buildid" "1" }'
    assert steam_manifest(text) == ("DD", "1")
    with pytest.raises(ValueError):
        steam_manifest(text.replace('"DD"', '"../DD"'))
    with pytest.raises(ValueError):
        steam_manifest(text.replace('"appid" "262060"', '"appid" "262060" "appid" "262060"'))
    lib = tmp_path / "lib"
    base_structure(lib / "steamapps/common/DD")
    put(lib, "steamapps/appmanifest_262060.acf", text.encode())
    put(lib, "steamapps/workshop/content/262060/non-numeric/project.xml", b"<project/>")
    candidates, diagnostics = steam_candidates((lib,))
    assert not diagnostics
    assert len(candidates) == 2 and candidates[1].folder_name == "non-numeric"


@pytest.mark.parametrize("path,kind", [
    ("x.INFO.DARKEST", FileKind.HERO_INFO), ("x.art.darkest", FileKind.HERO_ART),
    ("x.effects.darkest", FileKind.EFFECT), ("x.buffs.json", FileKind.BUFF),
    ("x.upgrades.json", FileKind.UPGRADE), ("project.xml", FileKind.MOD_METADATA),
    ("x.string_table.xml", FileKind.LOCALIZATION), ("x.loc2", FileKind.LOCALIZATION),
    ("fx/x.png", FileKind.RESOURCE), ("modfiles.txt", FileKind.MANIFEST), ("x.exe", FileKind.OTHER),
])
def test_classifier(path, kind):
    assert classify(path)[0] is kind


@pytest.mark.parametrize("path,kind", [
    ("monsters/brigand/brigand.info.darkest", FileKind.MONSTER_INFO),
    ("dlc/dlc/123/monsters/a/a.art.darkest", FileKind.MONSTER_ART),
    ("modes/stygian/monsters/a/a.info.darkest", FileKind.MONSTER_INFO),
    ("heroes/monsterslayer/monsterslayer.info.darkest", FileKind.HERO_INFO),
    ("dlc/dlc/123/heroes/a/a.art.darkest", FileKind.HERO_ART),
    ("scripts/starting_save/template.buffs.json", FileKind.JSON),
    ("dlc/123/modes/a/scripts/starting_save/template.entries.trinkets.json", FileKind.JSON),
    ("shared/template.buffs.json", FileKind.BUFF),
    ("trinkets/arena.entries.trinkets.json", FileKind.TRINKET),
])
def test_release_context_classification(path, kind):
    assert classify(path)[0] is kind


def test_directory_size_only_change_with_stable_membership(tmp_path, monkeypatch):
    import dd_viewer.backend.discovery.scanner as scanner
    s = scope(tmp_path / "root")
    fixture(s)
    original = scanner.signature
    calls = 0
    def varying_size(st):
        nonlocal calls
        import stat
        value = original(st)
        if stat.S_ISDIR(st.st_mode):
            calls += 1
            return value[:2] + (value[2] + calls,) + value[3:]
        return value
    monkeypatch.setattr(scanner, "signature", varying_size)
    assert scan(s, generation=0).complete


@pytest.mark.parametrize("freeze_directory_mtime", [False, True])
def test_release_directory_change_still_rejects_publication(tmp_path, monkeypatch, freeze_directory_mtime):
    import dd_viewer.backend.discovery.scanner as scanner
    s = scope(tmp_path / "root")
    fixture(s)
    if freeze_directory_mtime:
        import stat
        original_signature = scanner.signature
        def fixed_mtime(st):
            value = original_signature(st)
            return value[:3] + (0,) if stat.S_ISDIR(st.st_mode) else value
        monkeypatch.setattr(scanner, "signature", fixed_mtime)
    store, service = setup_index(s)
    revision = store.revision
    original_digest = scanner.digest_checked
    mutated = False
    def mutate_after_read(root, relative, **kwargs):
        nonlocal mutated
        result = original_digest(root, relative, **kwargs)
        if not mutated:
            mutated = True
            put(root, "added_during_scan.txt", b"new")
        return result
    monkeypatch.setattr(scanner, "digest_checked", mutate_after_read)
    try:
        report, published = service.refresh(s, expected_revision=0, generation=1)
        assert not published and not report.complete and report.status is ScanStatus.PARTIAL
        assert any(x.startswith("directory change detail:") and "added=1 removed=0" in x
                   for x in report.diagnostics)
        assert store.revision == revision
        assert store.resolve("effect", "hit", s.ref.source_id).kind is ResolutionKind.UNKNOWN
        assert all(d.kind is not DeltaKind.REMOVED for d in report.delta)
    finally:
        store.close()


def test_release_monster_and_template_raw_not_hero_normalization(tmp_path):
    s = scope(tmp_path / "root")
    fixture(s)
    # This is not a hero skill: rank is not declared. Under the previous
    # suffix-only classifier the file blocks the entire supported refresh.
    monster = put(s.root, "monsters/a/a.info.darkest", b"combat_skill: .id attack")
    template = put(s.root, "scripts/starting_save/template.buffs.json", b'{"save_template":true}')
    put(s.root, "heroes/crusader/crusader.info.darkest",
        b'id_index: .index 1\ncombat_skill: .id smite .level 0 .effect hit')
    originals = {p: p.read_bytes() for p in (monster, template)}
    store, service = setup_index(s)
    try:
        entries = {e.ref.path: e for e in store.list_inventory(s.ref.source_id)}
        for p, kind in ((monster, FileKind.MONSTER_INFO), (template, FileKind.JSON)):
            entry = entries[p.relative_to(s.root).as_posix()]
            assert entry.kind is kind
            parsed = store.file_snapshot(entry.ref).parsed
            assert parsed.status is ParseStatus.OK and parsed.raw == originals[p]
        assert store.resolve("hero_class", "crusader", s.ref.source_id).exact_ref
        assert store.resolve("combat_skill", "attack", s.ref.source_id).kind is ResolutionKind.MISSING
        assert all(p.read_bytes() == raw for p, raw in originals.items())
        # A broken supported file no longer hides the whole source: it is published as
        # "read in part" with its diagnostics, and the other files stay usable.
        put(s.root, "shared/duplicate.buffs.json", b'{"buffs":[{"id":"ok"},{"id":""}]}')
        assert service.refresh(s, expected_revision=0, generation=1)[1]
        assert [p for p, _ in store.partial_files(s.ref.source_id)] == ["shared/duplicate.buffs.json"]
        assert store.resolve("hero_class", "crusader", s.ref.source_id).exact_ref
    finally:
        store.close()


def test_scanner_delta_same_metadata_verify(tmp_path):
    s = scope(tmp_path / "root")
    p = put(s.root, "dlc/580_x/heroes/a.info.darkest", b"abc")  # dlc/dlc is a nested copy, never read for the base game
    first = scan(s, generation=0)
    assert first.complete and first.delta[0].kind is DeltaKind.ADDED
    st = p.stat()
    p.write_bytes(b"xyz")
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
    second = scan(s, generation=1, previous=first.entries, mode=ScanMode.INCREMENTAL)
    assert second.entries[0].hash_status is HashStatus.METADATA_ONLY
    assert second.delta[0].kind is DeltaKind.UNCHANGED
    verified = scan(s, generation=2, previous=first.entries, mode=ScanMode.VERIFY)
    assert verified.delta[0].kind is DeltaKind.MODIFIED
    assert verified.entries[0].context[:2] == ("dlc", "580_x")
    p.unlink()
    deleted = scan(s, generation=3, previous=verified.entries)
    assert deleted.complete and deleted.delta[0].kind is DeltaKind.REMOVED


def test_scanner_cancellation_and_missing_root(tmp_path):
    s = scope(tmp_path / "root")
    p = put(s.root, "file.txt", b"x")
    first = scan(s, generation=0)
    cancelled = scan(s, generation=1, previous=first.entries, cancelled=lambda: True)
    assert cancelled.status is ScanStatus.CANCELLED and not cancelled.entries
    p.unlink()
    s.root.rmdir()
    missing = scan(s, generation=2, previous=first.entries)
    assert missing.status is ScanStatus.FAILED
    assert missing.delta[0].kind is DeltaKind.UNKNOWN


def test_scanner_hardlink_partial_prevents_removal(tmp_path):
    s = scope(tmp_path / "root")
    p = put(s.root, "one", b"x")
    q = put(s.root, "two", b"y")
    before = scan(s, generation=0)
    q.unlink()
    os.link(p, s.root / "alias")
    result = scan(s, generation=1, previous=before.entries)
    assert result.status is ScanStatus.PARTIAL
    assert all(d.kind is not DeltaKind.REMOVED for d in result.delta)


def test_manifest_comparison(tmp_path):
    s = scope(tmp_path / "root")
    put(s.root, "a", b"abc")
    put(s.root, "b", b"x")
    report = scan(s, generation=0)
    result = compare_manifest((("a", 3), ("missing", 1), ("../x", 1)), report.entries, coverage_complete=True)
    assert [r.status for r in result] == [ManifestStatus.MATCH_SIZE, ManifestStatus.MISSING_ON_DISK,
        ManifestStatus.INVALID_ENTRY, ManifestStatus.UNLISTED_ON_DISK]
    partial = compare_manifest((("missing", 1),), report.entries, coverage_complete=False)
    assert partial[0].status is ManifestStatus.UNVERIFIED
    duplicate = compare_manifest((("a", 3), ("A", 3)), report.entries, coverage_complete=True)
    assert duplicate[0].status is duplicate[1].status is ManifestStatus.DUPLICATE_ENTRY


def test_darkest_raw_repeated_fields_and_rank_tokens(tmp_path):
    s = scope(tmp_path / "root")
    raw = b'combat_skill: .id "smite" .level 0 .effect "first effect" .effect second .target @4321 .empty .icon 1\n'
    r = parse_bytes(ref(s, "a.info.darkest", raw), FileKind.HERO_INFO, raw)
    assert r.status is ParseStatus.OK and r.raw == raw
    fields = r.nodes[0].fields
    assert [f.name for f in fields].count("effect") == 2
    assert fields[2].values[0].value == "first effect"
    assert fields[4].values[0].raw == "@4321" and fields[5].values == ()
    candidate = normalize(r).candidates[0]
    assert candidate.key.data_id == "smite" and candidate.key.definition_context.endswith("#level:0")
    assert [c.target_data_id for c in candidate.claims] == ["first effect", "second"]


def test_parser_failures_preserve_raw_and_stale(tmp_path):
    s = scope(tmp_path / "root")
    raw = b"\xff"
    r = parse_bytes(ref(s, "a.info.darkest", raw), FileKind.HERO_INFO, raw)
    assert r.status is ParseStatus.ERROR and r.raw == raw
    raw = b'combat_skill: .id a .level 0\ninvalid line'
    r = parse_bytes(ref(s, "a.info.darkest", raw), FileKind.HERO_INFO, raw)
    assert r.status is ParseStatus.PARTIAL and not normalize(r).complete
    assert parse_bytes(ref(s, "a.info.darkest", raw), FileKind.HERO_INFO, b"new").status is ParseStatus.STALE


def test_json_duplicate_and_xml_security(tmp_path):
    s = scope(tmp_path / "root")
    raw = b'{"x":0,"x":null,"y":["object",[]]}'
    r = parse_bytes(ref(s, "a.json", raw), FileKind.JSON, raw)
    assert isinstance(r.structured, JsonObject)
    assert r.structured.pairs[:2] == (("x", 0), ("x", None))
    assert r.structured.pairs[2][1] == ("object", ())
    raw = b'<!DOCTYPE x [<!ENTITY e "x">]><x>&e;</x>'
    assert parse_bytes(ref(s, "a.xml", raw), FileKind.XML, raw).status is ParseStatus.ERROR


def test_normalization_duplicate_context_keeps_later_definition(tmp_path):
    # Real game data (Crimson Court effects) repeats names in one file; the game loads it.
    # Assumption: the later definition wins inside a file. The duplicate is reported, not fatal.
    s = scope(tmp_path / "root")
    raw = b'combat_skill: .id smite .level 0 .dmg 1\ncombat_skill: .id smite .level 0 .dmg 2'
    r = parse_bytes(ref(s, "a.info.darkest", raw), FileKind.HERO_INFO, raw)
    n = normalize(r)
    smite = [c for c in n.candidates if c.key.data_type == "combat_skill"]
    assert n.complete and len(smite) == 1 and dict(smite[0].parsed_data["fields"])["dmg"] == ("2",)
    assert n.diagnostics == ("line 2: duplicate definition context (later definition kept)",)


def fixture(s):
    put(s.root, "heroes/crusader/crusader.info.darkest", b'combat_skill: .id smite .level 0 .effect "hit" .target 21')
    put(s.root, "heroes/crusader/crusader.art.darkest", b'skill: .id smite .icon 1 .anim attack_sword')
    put(s.root, "effects/a.effects.darkest", b'effect: .name hit .buff_ids buff1')
    put(s.root, "shared/buffs/a.buffs.json", b'{"buffs":[{"id":"buff1","amount":0}]}')


def setup_index(s):
    store = IndexStore()
    service = IndexService(ScannerService(), ParserService(), store)
    report, ok = service.refresh(s, expected_revision=0, generation=0)
    assert ok and report.complete
    return store, service


def test_pipeline_index_and_relation_read_only(tmp_path):
    s = scope(tmp_path / "root")
    fixture(s)
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in s.root.rglob("*") if p.is_file()}
    store, service = setup_index(s)
    assert store.revision == 1 and len(store.list_refs()) == 4
    skill = store.resolve("combat_skill", "smite", s.ref.source_id).exact_ref
    effect = store.resolve("effect", "hit", s.ref.source_id).exact_ref
    buff = store.resolve("buff", "buff1", s.ref.source_id).exact_ref
    assert skill and effect and buff
    assert store.get(skill).parsed_data["node"] == "combat_skill"
    relations = RelationService(store)
    edge = relations.outgoing(skill)[0]
    assert edge.resolution is RelationStatus.RESOLVED and edge.target_ref == effect
    assert relations.incoming(effect) == (edge,)
    assert relations.outgoing(effect)[0].target_ref == buff
    assert before == {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before}
    assert store.resolve("hero", "crusader").kind is ResolutionKind.UNKNOWN
    store.close()


def test_index_rebuild_and_two_sources_keep_separate_ids(tmp_path):
    a = scope(tmp_path / "a")
    b = scope(tmp_path / "b", SourceType.LOCAL_MOD)
    fixture(a)
    fixture(b)
    store, service = setup_index(a)
    original = store.resolve("effect", "hit", a.ref.source_id).exact_ref
    store.clear_derived()
    assert service.refresh(a, expected_revision=0, generation=1)[1]
    assert store.resolve("effect", "hit", a.ref.source_id).exact_ref == original
    assert service.refresh(b, expected_revision=0, generation=0)[1]
    result = store.resolve("effect", "hit")
    assert result.kind is ResolutionKind.AMBIGUOUS and len(result.candidates) == 2
    assert len({r.record_id for r in result.candidates}) == 2
    store.close()


def test_index_failed_parse_and_cancel_preserve_snapshot(tmp_path):
    s = scope(tmp_path / "root")
    fixture(s)
    store, service = setup_index(s)
    effect = store.resolve("effect", "hit", s.ref.source_id).exact_ref
    revision = store.revision
    put(s.root, "effects/a.effects.darkest", b"invalid")
    # The unreadable file is published as read in part; its records are gone, the file is listed.
    assert service.refresh(s, expected_revision=0, generation=1)[1]
    assert store.revision > revision and dict(store.partial_files(s.ref.source_id)).get("effects/a.effects.darkest")
    assert store.resolve("effect", "hit", s.ref.source_id).exact_ref == effect   # last good of that file
    revision = store.revision
    assert not service.refresh(s, expected_revision=0, generation=2, cancelled=lambda: True)[1]
    assert store.revision == revision
    with pytest.raises(ValueError):
        service.refresh(s, expected_revision=0, generation=1)
    store.close()


def test_index_deleted_identity_requires_reconciliation(tmp_path):
    s = scope(tmp_path / "root")
    fixture(s)
    store, service = setup_index(s)
    p = s.root / "effects/a.effects.darkest"
    raw = p.read_bytes()
    p.unlink()
    assert service.refresh(s, expected_revision=0, generation=1)[1]
    assert store.resolve("effect", "hit", s.ref.source_id).kind is ResolutionKind.MISSING
    revision = store.revision
    p.write_bytes(raw)
    with pytest.raises(ValueError):
        service.refresh(s, expected_revision=0, generation=2)
    assert store.revision == revision
    store.close()


def test_localization_duplicates_empty_fallback_and_binary(tmp_path):
    s = scope(tmp_path / "root")
    raw = b'<root><language id="english"><entry id="k"><![CDATA[a %s]]></entry><entry id="k">b</entry><entry id="empty"/></language></root>'
    report = read_localization(ref(s, "localization/a.string_table.xml", raw), raw)
    assert report.status is LocalizationStatus.OK
    assert [e.text for e in report.entries] == ["a %s", "b", ""]
    value = resolve_localization((report,), source_id=s.ref.source_id, key="k", selected="koreana", coverage_complete=True)
    assert value.status is LocalizationStatus.OK and value.language == "english" and value.fallback_step == 1
    assert [e.occurrence for e in value.entries] == [0, 1]
    fallback = resolve_localization((report,), source_id=s.ref.source_id, key="absent", selected="english", data_id="a", coverage_complete=True)
    assert fallback.status is LocalizationStatus.FALLBACK_ID and fallback.display_id == "a"
    binary = read_localization(ref(s, "localization/a.loc2", b"xyz"), b"xyz")
    assert binary.status is LocalizationStatus.UNSUPPORTED
    uncertain = resolve_localization((report, binary), source_id=s.ref.source_id, key="k", selected="english", coverage_complete=True)
    assert uncertain.status is LocalizationStatus.UNKNOWN


def test_localization_cross_file_ambiguity(tmp_path):
    s = scope(tmp_path / "root")
    raw = b'<root><language id="english"><entry id="k">a</entry></language></root>'
    reports = tuple(read_localization(ref(s, f"localization/{name}.string_table.xml", raw), raw) for name in ("a", "b"))
    value = resolve_localization(reports, source_id=s.ref.source_id, key="k", selected="english", coverage_complete=True)
    assert value.status is LocalizationStatus.AMBIGUOUS and len(value.entries) == 2


def png_header(width, height):
    chunk = b"IHDR" + struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + chunk + struct.pack(">I", zlib.crc32(chunk) & 0xffffffff)


def test_resource_static_metadata_and_mismatch(tmp_path):
    s = scope(tmp_path / "root")
    skel = b"\x00\x07" + b"2.1.27"
    atlas = b"page.png\nsize: 16, 8\nformat: RGBA8888\nregion\n  xy: 0, 0\n  size: 2, 2\n"
    png = png_header(16, 8)
    sk, at = ref(s, "anim/a.skel", skel), ref(s, "anim/a.atlas", atlas)
    tx = ref(s, "anim/page.png", png)
    assert png_size(png) == (16, 8)
    ready = inspect_set(sk, skel, at, atlas, [(tx, png)])
    assert ready.status is ResourceStatus.METADATA_READY
    assert ready.spine_version == "2.1.27"
    assert inspect_set(sk, skel, at, atlas, []).status is ResourceStatus.INCOMPLETE
    wrong = png_header(8, 8)
    mismatch = inspect_set(sk, skel, at, atlas, [(ref(s, tx.path, wrong), wrong)])
    assert mismatch.status is ResourceStatus.INCOMPLETE
    assert mismatch.texture_observations[0].declared_size == (16, 8)
    assert mismatch.texture_observations[0].actual_size == (8, 8)
    v25 = b"\x00\x07" + b"2.1.25"
    assert inspect_set(ref(s, sk.path, v25), v25, at, atlas, [(tx, png)]).status is ResourceStatus.UNSUPPORTED_VERSION
    other = scope(tmp_path / "other")
    assert inspect_set(sk, skel, at, atlas, [(ref(other, tx.path, png), png)]).status is ResourceStatus.INVALID


def test_parser_scope_and_fingerprint_recheck(tmp_path):
    s = scope(tmp_path / "root", exclusions=("mods",))
    data = b"combat_skill: .id a .level 0"
    p = put(s.root, "a.info.darkest", data)
    put(s.root, "mods/a.info.darkest", data)
    report = scan(s, generation=0)
    assert len(report.entries) == 1
    entry = report.entries[0]
    p.write_bytes(b"changed")
    assert ParserService().parse(s, entry).status is ParseStatus.STALE
    from dataclasses import replace
    excluded = replace(entry, ref=ref(s, "mods/a.info.darkest", data))
    assert ParserService().parse(s, excluded).status is ParseStatus.ERROR
    other = scope(tmp_path / "other")
    assert ParserService().parse(other, entry).status is ParseStatus.ERROR


def test_source_boundary_imports():
    import ast
    root = Path(__file__).resolve().parents[2] / "src" / "dd_viewer"
    for file in (root / "shared").rglob("*.py"):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not any(n.startswith(("dd_viewer.backend", "dd_viewer.frontend", "PySide6", "sqlite3")) for n in names), file
    for file in (root / "backend").rglob("*.py"):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not any(n.startswith(("dd_viewer.frontend", "PySide6", "backend.")) for n in names), file
            if "services" in file.parts:
                assert not any(n == "dd_viewer.backend.io_readonly" for n in names), file


# OSS-R01 / existing issue #47, T02-04. No engine grammar assertion.
@pytest.mark.parametrize("field,token",[
    ("hp","38.spd"),("target","1234.is_user_selected_targets"),
    ("chance","+7.5%.on_hit"),("duration","-.5.queue"),
    ("dmg","-2.crit"),("level","0.target"),
])
def test_r01_attached_numeric_candidate_is_not_normalized(tmp_path,field,token):
    s=scope(tmp_path / "root")
    line=f'combat_skill: .id "한글" .{field} {token} 0'
    raw=b"\xef\xbb\xbf"+(line+"\r\n").encode("utf-8")
    f=ref(s,"a.info.darkest",raw)
    parsed=parse_bytes(f,FileKind.HERO_INFO,raw)
    assert parsed.status is ParseStatus.ERROR
    assert parsed.raw==raw and parsed.fingerprint==f.fingerprint
    assert not parsed.nodes and not normalize(parsed).complete
    assert parsed.diagnostics==(f"line 1: ambiguous attached field at column {line.index(token)+1}",)


def test_r01_partial_keeps_only_trusted_rows_and_exact_bytes(tmp_path):
    s=scope(tmp_path / "root")
    raw=b'combat_skill: .id good .level 0 .effect hit\r\ncombat_skill: .id bad .level 0.target 1\r\n'
    parsed=parse_bytes(ref(s,"a.info.darkest",raw),FileKind.HERO_INFO,raw)
    assert parsed.status is ParseStatus.PARTIAL and parsed.raw==raw
    assert len(parsed.nodes)==1 and parsed.nodes[0].name=="combat_skill"
    assert parsed.diagnostics==("line 2: ambiguous attached field at column 30",)
    result=normalize(parsed)
    assert not result.complete and not result.candidates


@pytest.mark.parametrize("raw",[
    b'armour: .hp 38 .spd 0',
    b'weapon: .crit 7.5% .spd -2 .dmg 1 3',
    b'row: .id 1234.is_user_selected_targets .path 38.spd',
    b'row: .target "1234.is_user_selected_targets" .hp "38.spd"',
    b'row: .hp .5 .spd +2 .crit -7.5% .duration 1.',
    b'row: .hp 38.mod_specific .effect a.b .effect c .empty // comment',
    b'row: .id x .target 1234 .is_user_selected_targets true',
])
def test_r01_unambiguous_or_unclassified_values_preserved(tmp_path,raw):
    s=scope(tmp_path / "root")
    parsed=parse_bytes(ref(s,"a.darkest",raw),FileKind.DARKEST,raw)
    assert parsed.status is ParseStatus.OK and parsed.raw==raw
    assert not parsed.diagnostics


def test_r01_index_last_good_and_stale_on_attached_field(tmp_path):
    s=scope(tmp_path / "root")
    fixture(s)
    store,service=setup_index(s)
    try:
        effect=store.resolve("effect","hit",s.ref.source_id).exact_ref
        revision=store.revision
        path=put(s.root,"effects/a.effects.darkest",b'effect: .name hit .buff_ids buff1 .chance 20.on_hit true')
        before=path.read_bytes()
        # The uncertain record is not guessed: the file is listed as read in part, the record is absent.
        assert service.refresh(s,expected_revision=0,generation=1)[1]
        assert "effects/a.effects.darkest" in dict(store.partial_files(s.ref.source_id))
        assert store.resolve("effect","hit",s.ref.source_id).exact_ref==effect
        assert path.read_bytes()==before
    finally:
        store.close()


@pytest.mark.parametrize("separator", [b"---", b"/-----", b"  ----------  "])
def test_effect_separator_preserves_raw(tmp_path, separator):
    s=scope(tmp_path / "root")
    raw=separator+b'\neffect: .name "one"\n'
    parsed=parse_bytes(ref(s,"effects/test.effects.darkest",raw),FileKind.EFFECT,raw)
    assert parsed.status is ParseStatus.OK and parsed.raw==raw
    assert len(parsed.nodes)==1 and parsed.nodes[0].line==2
    assert normalize(parsed).complete


@pytest.mark.parametrize("separator", [b"-- bad", b"/---- data", b"---- effect:"])
def test_effect_mixed_separator_stays_blocked(tmp_path, separator):
    s=scope(tmp_path / "root")
    parsed=parse_bytes(ref(s,"effects/test.effects.darkest",separator),FileKind.EFFECT,separator)
    assert parsed.status is ParseStatus.ERROR and parsed.raw==separator


def test_buff_duplicate_diagnostics_report_all_conflicts_and_keep_later(tmp_path):
    # Base game shared/buffs/base.buffs.json repeats 3 ids; refusing it hid the whole game.
    s=scope(tmp_path / "root")
    raw=b'{"buffs":[{"id":"a","value":1},{"id":"a","value":2},{"id":"b"},{"id":"b"}]}'
    parsed=parse_bytes(ref(s,"shared/example.buffs.json",raw),FileKind.BUFF,raw)
    result=normalize(parsed)
    assert result.complete and parsed.raw==raw
    assert [(c.key.data_id, c.evidence[0].span) for c in result.candidates]==[("a","buffs[1].id"),("b","buffs[3].id")]
    assert len(result.diagnostics)==2
    assert "buffs[0].id and buffs[1].id" in result.diagnostics[0]
    assert "buffs[2].id and buffs[3].id" in result.diagnostics[1]


def test_release_effect_observed_closed_quote_boundary(tmp_path):
    s=scope(tmp_path / "root")
    # Exact lexical fragment retained in GR83, not a whole original file.
    raw=b'effect: .name "Cure Debuffs".target "target"'
    f=ref(s,"effects/example.effects.darkest",raw)
    parsed=parse_bytes(f,FileKind.EFFECT,raw)
    assert parsed.status is ParseStatus.OK and parsed.raw==raw and parsed.fingerprint==f.fingerprint
    fields=parsed.nodes[0].fields
    assert [(x.name,x.values[0].value) for x in fields]==[("name","Cure Debuffs"),("target","target")]
    assert fields[0].values[0].raw=='"Cure Debuffs"'
    assert fields[1].column==raw.index(b".target")+1
    assert normalize(parsed).candidates[0].key.data_id=="Cure Debuffs"


@pytest.mark.parametrize("kind,raw",[
    (FileKind.EFFECT,b'effect: .name "x".target_extra y'),
    (FileKind.EFFECT,b'effect: .name "x".unknown y'),
    (FileKind.EFFECT,b'effect: .name x .target "y".chance 1'),
    (FileKind.DARKEST,b'effect: .name "x".target y'),
    (FileKind.EFFECT,b'effect: .name x .chance 20.on_hit true'),
])
def test_release_effect_boundary_remains_narrow(tmp_path,kind,raw):
    s=scope(tmp_path / "root")
    parsed=parse_bytes(ref(s,"effects/example.effects.darkest",raw),kind,raw)
    assert parsed.status is ParseStatus.ERROR and parsed.raw==raw and not parsed.nodes
    assert not normalize(parsed).complete


def test_r01_cache_old_version_not_reused(tmp_path):
    from dataclasses import replace
    from types import SimpleNamespace
    s=scope(tmp_path / "root")
    raw=b'combat_skill: .id good .level 0'
    put(s.root,"a.info.darkest",raw)
    entry=scan(s,generation=0).entries[0]
    parsed=ParserService().parse(s,entry)
    assert parsed.status is ParseStatus.OK and parsed.parser_version==ParserService().cache_version
    class SnapshotStore:
        version="4"
        def file_snapshot(self,ref):
            return SimpleNamespace(source_revision=s.ref.source_revision,
                parsed=replace(parsed,parser_version=self.version))
    store=SnapshotStore()
    service=IndexService(ScannerService(),ParserService(),store)
    assert service._reusable_parse(s,entry,entry) is None
    store.version="5"
    assert service._reusable_parse(s,entry,entry) is None
    store.version=parsed.parser_version
    assert service._reusable_parse(s,entry,entry)==parsed


# R06/R07 synthetic diagnostics, not native game grammar or write acceptance.
def _loc_pair(s, left, right, *, extra=""):
    from xml.sax.saxutils import escape,quoteattr
    def block(lang, rows):
        if rows is None:return ""
        return '<language id='+quoteattr(lang)+'>'+''.join(
            '<entry id='+quoteattr(key)+'>'+escape(value)+'</entry>' for key,value in rows)+'</language>'
    raw=('<root>'+block("english",left)+block("koreana",right)+extra+'</root>').encode("utf-8")
    f=ref(s,"localization/a.string_table.xml",raw)
    return read_localization(f,raw)


def _loc_diagnose(report, **kwargs):
    from dd_viewer.backend.localization.xml_entries import diagnose_localization
    return diagnose_localization(report,source_language="english",target_language="koreana",
        expected_fingerprint=report.file_ref.fingerprint,**kwargs)


@pytest.mark.parametrize("source_text,target_text,expected",[
    ("%s %d %+d %%", "%s %d %+d %%", ()),
    ("%s %d", "%d %s", ("PROTECTED_SIGNATURE_MISMATCH",)),
    ("%s %s", "%s", ("PROTECTED_SIGNATURE_MISMATCH",)),
    ("%d", "%+d", ("PROTECTED_SIGNATURE_MISMATCH",)),
    ("a\\nb\nc", "x\\ny\nz", ()),
    ("a\\nb", "a\nb", ("PROTECTED_SIGNATURE_MISMATCH",)),
    ("{colour_start|red}%d{colour_end}", "{colour_start|blue}%d{colour_end}", ("PROTECTED_SIGNATURE_MISMATCH",)),
    ("{colour_start|red}%d", "{colour_start|red}%d", ("COLOUR_BALANCE_INVALID",)),
    ("{colour_end}", "{colour_end}", ("COLOUR_BALANCE_INVALID",)),
    ("{colour_start|red|x}", "{colour_start|red|x}", ("UNKNOWN_TOKEN_SYNTAX",)),
    ("%f", "%f", ("UNKNOWN_TOKEN_SYNTAX",)),
    ("<b>x</b>", "<b>y</b>", ("UNKNOWN_TOKEN_SYNTAX",)),
    ("{variable}", "{variable}", ("UNKNOWN_TOKEN_SYNTAX",)),
    ("100% raw", "100% raw", ("UNKNOWN_TOKEN_SYNTAX",)),
    ("", " ", ("SOURCE_EMPTY","TARGET_EMPTY")),
])
def test_r06_protection_signature_subset(tmp_path,source_text,target_text,expected):
    s=scope(tmp_path/"root")
    report=_loc_pair(s,[("k",source_text)],[("k",target_text)])
    before=report.raw
    result=_loc_diagnose(report)
    assert tuple(i.code for i in result.issues)==expected
    assert result.compared_unique_keys==1
    assert result.source_entries==result.target_entries==1
    assert result.missing_occurrences==result.extra_occurrences==0
    assert result.status==("ISSUES_OBSERVED" if any(i.severity=="ERROR" for i in result.issues)
        else "REVIEW_REQUIRED" if expected else "NO_ISSUES_IN_SUPPORTED_CHECKS")
    assert report.raw==before
    assert all(i.source_spans==("language[0]/entry[0]",) and i.target_spans==("language[1]/entry[0]",) for i in result.issues)


def test_r07_multiset_counts_duplicate_alignment_and_order(tmp_path):
    s=scope(tmp_path/"root")
    report=_loc_pair(s,[("a","%s"),("a","%d"),("b","B"),("c","C")],
        [("a","%d"),("b","B"),("b","B"),("d","D")])
    result=_loc_diagnose(report)
    assert result.missing_occurrences==2 and result.extra_occurrences==2
    assert result.compared_unique_keys==0
    rows={(i.code,i.key):i for i in result.issues}
    assert rows["MISSING_OCCURRENCES","a"].source_count==2
    assert rows["MISSING_OCCURRENCES","a"].target_count==1
    assert rows["EXTRA_OCCURRENCES","b"].target_count==2
    assert ("DUPLICATE_ALIGNMENT_UNVERIFIED","a") in rows
    assert ("MISSING_OCCURRENCES","c") in rows and ("EXTRA_OCCURRENCES","d") in rows
    assert not any(i.code=="PROTECTED_SIGNATURE_MISMATCH" for i in result.issues)
    reordered=_loc_diagnose(_loc_pair(s,[("a","%s"),("b","%d"),("a","%d")],
        [("a","%d"),("a","%s"),("b","%d")]))
    assert reordered.missing_occurrences==reordered.extra_occurrences==0
    assert reordered.compared_unique_keys==1 and reordered.status=="REVIEW_REQUIRED"
    assert {i.code for i in reordered.issues}=={"DUPLICATE_ALIGNMENT_UNVERIFIED","KEY_ORDER_CHANGED"}


def test_r07_language_coverage_and_exact_bytes(tmp_path):
    from dataclasses import replace
    from dd_viewer.backend.localization.xml_entries import diagnose_localization
    s=scope(tmp_path/"root")
    absent=_loc_diagnose(_loc_pair(s,[("k","x")],None))
    assert absent.status=="LANGUAGE_UNAVAILABLE" and absent.missing_occurrences is None
    empty=_loc_diagnose(_loc_pair(s,[("k","x")],[]))
    assert empty.status=="ISSUES_OBSERVED" and empty.missing_occurrences==1
    assert any(i.code=="TARGET_LANGUAGE_EMPTY" for i in empty.issues)
    duplicate=_loc_diagnose(_loc_pair(s,[("k","x")],[("k","y")],extra='<language id="KOREANA"/>'))
    assert duplicate.status=="LANGUAGE_AMBIGUOUS" and duplicate.missing_occurrences is None
    good=_loc_pair(s,[("k","x")],[("k","y")])
    changed=replace(good,entries=(replace(good.entries[0],text="forged"),good.entries[1]))
    assert _loc_diagnose(changed).status=="UNAVAILABLE"
    assert diagnose_localization(good,source_language="english",target_language="koreana",
        expected_fingerprint=Fingerprint("0"*64)).status=="STALE"
    with pytest.raises(ValueError):diagnose_localization(good,source_language="ENGLISH",target_language="english",expected_fingerprint=good.file_ref.fingerprint)
    with pytest.raises(InterruptedError):_loc_diagnose(good,cancelled=lambda:True)
    unsupported=read_localization(ref(s,"localization/a.loc2",b"x"),b"x")
    assert _loc_diagnose(unsupported).status=="UNSUPPORTED"
    invalid=b'<!DOCTYPE root [<!ENTITY x "x">]><root/>'
    assert _loc_diagnose(read_localization(ref(s,"localization/a.string_table.xml",invalid),invalid)).status=="ERROR"


def test_r07_diagnostic_limits(tmp_path):
    s=scope(tmp_path/"root")
    report=_loc_pair(s,[(str(i), "x") for i in range(501)],[])
    result=_loc_diagnose(report)
    assert result.missing_occurrences==501 and result.issue_count==502
    assert len(result.issues)==500 and result.truncated
    oversized=_loc_pair(s,[("k","x"*(2*1024*1024+1))],[("k","x")])
    result=_loc_diagnose(oversized)
    assert result.status=="LIMITED" and result.truncated and result.missing_occurrences is None


def test_r07_indexed_diagnostic_scope_and_stale(tmp_path):
    from dataclasses import replace
    from dd_viewer.backend.services.common.localization import LocalizationService
    s=scope(tmp_path/"root")
    fixture(s)
    original=_loc_pair(s,[("k","x %d")],[("k","y %d")]).raw
    p=put(s.root,"localization/a.string_table.xml",original)
    put(s.root,"localization/a.loc2",b"unsupported")
    store,index=setup_index(s)
    try:
        sid=s.ref.source_id
        service=LocalizationService(store)
        snapshot=store.localization_snapshot(sid)
        f=next(x.file_ref for x in snapshot.reports if x.status is LocalizationStatus.OK)
        def check(file_ref=f, revision=snapshot.index_revision, allowed=(sid,), **kwargs):
            return service.diagnose_indexed(file_ref,allowed_sources=allowed,expected_index_revision=revision,
                source_language="english",target_language="koreana",**kwargs)
        result=check()
        assert result.status=="NO_ISSUES_IN_SUPPORTED_CHECKS" and not result.source_coverage_complete
        assert result.index_revision==snapshot.index_revision and result.file_ref==f
        assert result.compared_unique_keys==1
        with pytest.raises(PermissionError):check(allowed=())
        with pytest.raises(InterruptedError):check(cancelled=lambda:True)
        assert check(replace(f,fingerprint=Fingerprint("0"*64))).status=="STALE"
        assert check(replace(f,path="localization/unknown.string_table.xml")).status=="UNAVAILABLE"
        assert p.read_bytes()==original
        p.write_bytes(original.replace(b"y %d",b"y %s"))
        assert index.refresh(s,expected_revision=0,generation=1)[1]
        assert check().status=="STALE"
        current=store.localization_snapshot(sid)
        new=next(x.file_ref for x in current.reports if x.status is LocalizationStatus.OK)
        changed=check(new,current.index_revision)
        assert changed.status=="ISSUES_OBSERVED"
        assert changed.issues[0].code=="PROTECTED_SIGNATURE_MISMATCH"
    finally:store.close()


def test_color_of_madness_detached_chance_dot(tmp_path):
    s=scope(tmp_path / "root")
    raw=b'effect: .name "cm_x" .target "target". chance 100% .on_hit true'
    f=ref(s,"effects/example.effects.darkest",raw)
    parsed=parse_bytes(f,FileKind.EFFECT,raw)
    assert parsed.status is ParseStatus.OK and parsed.raw==raw
    fields=[(x.name,tuple(v.value for v in x.values)) for x in parsed.nodes[0].fields]
    assert fields==[("name",("cm_x",)),("target",("target",)),("chance",("100%",)),("on_hit",("true",))]
    other=b'effect: .name "cm_y" .target "target". other 1'
    assert parse_bytes(ref(s,"effects/y.effects.darkest",other),FileKind.EFFECT,other).status is not ParseStatus.OK


def test_refresh_lists_files_read_in_part(tmp_path):
    from dd_viewer.backend.index.store import IndexStore
    from dd_viewer.backend.services.common.index import IndexService
    from dd_viewer.backend.services.common.scanner import ScannerService
    from dd_viewer.backend.services.common.parser import ParserService
    s = scope(tmp_path / "root")
    fixture(s)
    put(s.root, "shared/broken.buffs.json", b'{"buffs":[{"id":""}]}')
    store = IndexStore()
    service = IndexService(ScannerService(), ParserService(), store)
    try:
        assert service.refresh(s, expected_revision=0, generation=0)[1]
        assert service.refusals(s.ref.source_id) == ()
        [(path, reasons)] = store.partial_files(s.ref.source_id)
        assert path == "shared/broken.buffs.json" and "buff identity" in reasons[0]
    finally:
        store.close()


def test_resolve_is_unknown_not_missing_while_files_are_read_in_part(tmp_path):
    s = scope(tmp_path / "root")
    fixture(s)
    store, service = setup_index(s)
    try:
        assert store.resolve("effect", "nope", s.ref.source_id).kind is ResolutionKind.MISSING
        put(s.root, "effects/b.effects.darkest", b"invalid")
        assert service.refresh(s, expected_revision=0, generation=1)[1]
        assert store.has_partial_files(s.ref.source_id)
        assert store.resolve("effect", "nope", s.ref.source_id).kind is ResolutionKind.UNKNOWN
        assert store.resolve("effect", "hit", s.ref.source_id).exact_ref is not None
    finally:
        store.close()
