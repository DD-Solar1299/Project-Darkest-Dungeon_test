"""T02-10 synthetic integration: no real DD1/Save or persistent app writes."""
from dataclasses import replace
import hashlib
import os
import struct
from uuid import uuid4
import zlib

import pytest

from dd_viewer.shared.models.identity import SourceType, SourceStatus, Fingerprint
from dd_viewer.shared.models.inventory import FileKind, ScanStatus, DeltaKind
from dd_viewer.shared.models.parsed import ParseStatus, JsonObject
from dd_viewer.shared.contracts.query import Query, PageRequest, ResolutionKind
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.backend.discovery.sources import inspect_root, read_steam_library_metadata
from dd_viewer.backend.discovery.scanner import scan
from dd_viewer.backend.discovery.manifest import compare_manifest, ManifestStatus
from dd_viewer.backend.parser.formats import parse_bytes, scalar_candidate
from dd_viewer.backend.normalization.normalize import normalize
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.source import SourceService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.relations import RelationService
from dd_viewer.backend.services.common.localization import LocalizationService
from dd_viewer.backend.services.common.resources import ResourceService
from dd_viewer.backend.localization.xml_entries import read_localization, resolve_localization, LocalizationStatus
from dd_viewer.backend.resources.metadata import ResourceStatus


class MemoryRegistry:
    def __init__(self):
        self.scopes = ()

    def list_scopes(self):
        return self.scopes

    def replace(self, expected, updated):
        assert expected == self.scopes
        self.scopes = updated


def put(root, relative, raw):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def png_header(width, height):
    chunk = b"IHDR" + struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + chunk + struct.pack(">I", zlib.crc32(chunk) & 0xffffffff)


def manifest(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*") if p.is_file()}


def make_base(root):
    put(root, "_windows/Darkest.exe", b"synthetic only")
    put(root, "heroes/a/a.info.darkest", b'combat_skill: .id smite .level 0 .effect "hit" .target 21\ncombat_move_skill: .id move .target 4321\n')
    put(root, "heroes/a/a.art.darkest", b'combat_skill: .id smite .icon one .anim attack_sword\ncombat_move_skill: .id move .anim idle\n')
    put(root, "effects/a.effects.darkest", b'effect: .name hit .buff_ids buff1')
    put(root, "shared/buffs/a.buffs.json", b'{"buffs":[{"id":"buff1","amount":0}]}')
    put(root, "upgrades/heroes/a.upgrades.json", b'{"trees":[{"id":"a.weapon","requirements":[{"code":"0","gold":750},{"code":"1","gold":1000}]}]}')
    put(root, "shared/other.json", b'{"x":0,"x":null,"items":["object",[]]}')
    put(root, "localization/heroes.string_table.xml", b'<root><language id="english"><entry id="hero_class_name_a">A</entry><entry id="dialog">first</entry><entry id="dialog"/></language></root>')
    put(root, "heroes/a/anim/a.skel", b"\x00\x07" + b"2.1.27")
    put(root, "heroes/a/anim/a.atlas", b"page.png\nsize: 16, 8\nformat: RGBA8888\nregion\n  rotate: true\n  xy: 10, 6\n  size: 2, 4\n")
    put(root, "heroes/a/anim/page.png", png_header(16, 8))
    (root / "mods").mkdir(exist_ok=True)


def register(service, path, kind):
    candidate = service.preview(path, kind)
    scope, request = service.apply_selected(candidate, confirmed=True)
    assert request.source_id == scope.ref.source_id and request.source_revision == 0
    return scope


def setup(root):
    make_base(root)
    sources = SourceService(MemoryRegistry())
    s = register(sources, root, SourceType.BASE_GAME)
    store = IndexStore()
    index = IndexService(ScannerService(), ParserService(), store)
    report, ok = index.refresh(s, expected_revision=0, generation=0)
    assert ok and report.complete
    return s, store, index, report


def test_four_source_end_to_end_and_originals_unchanged(tmp_path):
    base = tmp_path / "base game"
    make_base(base)
    mod_roots = ((base / "mods" / "local", SourceType.LOCAL_MOD),
                 (tmp_path / "workshop-nonnumeric", SourceType.STEAM_MOD),
                 (tmp_path / "사용자 custom", SourceType.USER_CUSTOM))
    for root, kind in mod_roots:
        put(root, "project.xml", b"<project><Title>Example</Title><PublishedFileId>123</PublishedFileId></project>")
        put(root, "effects/a.effects.darkest", b"effect: .name hit")
    before = manifest(tmp_path)
    source = SourceService(MemoryRegistry(), protected_roots=(tmp_path / "app-output",))
    s = register(source, base, SourceType.BASE_GAME)
    scopes = [s, *(register(source, root, kind) for root, kind in mod_roots)]
    store = IndexStore()
    index = IndexService(ScannerService(), ParserService(), store)
    try:
        for scope in scopes:
            report, ok = index.refresh(scope, expected_revision=0, generation=0)
            assert ok and report.complete
        inventory = {e.ref.path: e for e in store.list_inventory(s.ref.source_id)}
        assert not any(p.startswith("mods/") for p in inventory)
        assert store.resolve("effect", "hit").kind is ResolutionKind.AMBIGUOUS
        assert len(store.resolve("effect", "hit").candidates) == 4
        for entity, data_id in (("combat_skill","smite"), ("combat_move_skill","move"),
                ("skill_art","smite"), ("move_skill_art","move"),
                ("upgrade_tree","a.weapon"), ("upgrade_requirement","0")):
            assert store.resolve(entity, data_id, s.ref.source_id).kind is ResolutionKind.EXACT
        skill = store.resolve("combat_skill", "smite", s.ref.source_id).exact_ref
        effect = store.resolve("effect", "hit", s.ref.source_id).exact_ref
        buff = store.resolve("buff", "buff1", s.ref.source_id).exact_ref
        relations = RelationService(store)
        edge = relations.outgoing(skill)[0]
        assert edge.target_ref == effect and relations.incoming(effect) == (edge,)
        assert relations.outgoing(effect)[0].target_ref == buff
        raw = index.file_snapshot(inventory["shared/other.json"].ref)
        assert raw.status is ResultStatus.OK and raw.data.parsed.raw == b'{"x":0,"x":null,"items":["object",[]]}'
        assert isinstance(raw.data.parsed.structured, JsonObject)
        assert raw.data.parsed.structured.pairs[:2] == (("x",0),("x",None))
        q = Query("all", "koreana", source_filter=(s.ref.source_id,), page_request=PageRequest(3))
        result = index.query(q)
        assert result.status is ResultStatus.OK and result.data.total == 9
        seen = []
        while True:
            seen.extend(item.ref.record_id for item in result.data.items)
            if result.data.next_cursor is None:
                break
            result = index.query(replace(q, page_request=PageRequest(3, result.data.next_cursor)))
            assert result.status is ResultStatus.OK
        assert len(seen) == len(set(seen)) == 9
        assert index.query(Query("all", "english")).status is ResultStatus.PARTIAL
        assert index.query(Query("all", "english", source_filter=())).data.total == 0
        loc = LocalizationService()
        translation = loc.read(s, inventory["localization/heroes.string_table.xml"])
        value = loc.resolve((translation,), source_id=s.ref.source_id, key="dialog", selected="koreana", coverage_complete=True)
        assert value.status is LocalizationStatus.OK and [e.text for e in value.entries] == ["first", ""]
        resources = ResourceService()
        resource = resources.inspect(s, inventory["heroes/a/anim/a.skel"].ref,
            inventory["heroes/a/anim/a.atlas"].ref, (inventory["heroes/a/anim/page.png"].ref,))
        assert resource.status is ResourceStatus.METADATA_READY
        assert resource.texture_observations[0].region_bounds[0].status == "IN_BOUNDS"
        assert manifest(tmp_path) == before
    finally:
        store.close()


def test_identity_checkpoint_rebuild_and_stale_cursor(tmp_path):
    s, first, index, report = setup(tmp_path / "base")
    ref = first.resolve("effect", "hit", s.ref.source_id).exact_ref
    q = Query("all", "english", source_filter=(s.ref.source_id,), page_request=PageRequest(1))
    cursor = index.query(q).data.next_cursor
    checkpoint = first.identity_checkpoint()
    first.close()
    second = IndexStore(checkpoint=checkpoint)
    index = IndexService(ScannerService(), ParserService(), second)
    try:
        assert second.resolve("effect", "hit", s.ref.source_id).kind is ResolutionKind.UNKNOWN
        assert index.refresh(s, expected_revision=0, generation=0)[1]
        assert second.resolve("effect", "hit", s.ref.source_id).exact_ref == ref
        old = index.query(replace(q, page_request=PageRequest(1, cursor)))
        assert old.status is ResultStatus.ERROR and old.errors[0].code is ErrorCode.STALE_REVISION
        put(s.root, "effects/a.effects.darkest", b"effect: .name hit .buff_ids buff1 buff2")
        assert index.refresh(s, expected_revision=0, generation=1)[1]
        changed = second.resolve("effect", "hit", s.ref.source_id).exact_ref
        assert changed.record_id == ref.record_id and changed.record_revision == ref.record_revision + 1
    finally:
        second.close()


def test_replay_stale_scope_and_failed_publication(tmp_path):
    s, store, index, report = setup(tmp_path / "base")
    try:
        revision = store.revision
        ref = store.resolve("effect", "hit", s.ref.source_id).exact_ref
        with pytest.raises(ValueError):
            store.publish(s, report, {})
        with pytest.raises(ValueError):
            store.prepare(replace(s, exclusions=("mods","effects")), 1)
        q = Query("all", "english", source_filter=(s.ref.source_id,), page_request=PageRequest(1))
        cursor = index.query(q).data.next_cursor
        previous = {e.ref.path: e.ref for e in store.list_inventory(s.ref.source_id)}
        put(s.root, "effects/a.effects.darkest", b"invalid line")
        # An unfinished refresh (cancelled) keeps the last good snapshot, marked stale.
        failed, ok = index.refresh(s, expected_revision=0, generation=1, cancelled=lambda: True)
        assert not ok and store.revision == revision
        assert store.get(ref).metadata["stale"]
        old_file = index.file_snapshot(previous["effects/a.effects.darkest"])
        assert old_file.status is ResultStatus.PARTIAL and old_file.data.parsed.status is ParseStatus.OK
        assert index.query(replace(q, page_request=PageRequest(1, cursor))).errors[0].code is ErrorCode.STALE_REVISION
        with pytest.raises(ValueError):
            store.publish(s, failed, {})
        assert not index.refresh(s, expected_revision=0, generation=2, cancelled=lambda: True)[1]
        assert store.revision == revision
    finally:
        store.close()


def test_source_metadata_and_explicit_registration_removal(tmp_path):
    root = tmp_path / "mod-folder"
    p = put(root, "project.xml", b"<project><Title>Original</Title><PublishedFileId>123</PublishedFileId></project>")
    source = SourceService(MemoryRegistry())
    candidate = source.preview(root, SourceType.STEAM_MOD)
    assert candidate.project_title == "Original" and candidate.published_file_id == "123"
    assert "PublishedFileId differs from folder" in candidate.reasons
    p.write_bytes(b"<project><Title>Changed</Title><PublishedFileId>456</PublishedFileId></project>")
    with pytest.raises(ValueError):
        source.apply_selected(candidate, confirmed=True)
    scope = register(source, root, SourceType.STEAM_MOD)
    assert source.revalidate(scope.ref.source_id)[1]
    with pytest.raises(ValueError):
        source.unregister(scope.ref.source_id, expected_revision=0, confirmed=True, busy=True)
    before = manifest(root)
    assert source.unregister(scope.ref.source_id, expected_revision=0, confirmed=True, busy=False) == scope.ref
    assert source.list_scopes() == () and manifest(root) == before
    protected = SourceService(MemoryRegistry(), protected_roots=(root,))
    with pytest.raises(ValueError):
        register(protected, root, SourceType.USER_CUSTOM)
    lib = tmp_path / "Steam"
    put(lib, "steamapps/libraryfolders.vdf", b'"libraryfolders" { "0" { "path" "D:/Library" } }')
    assert read_steam_library_metadata(lib) == ("D:/Library",)


def test_scan_mutation_cannot_confirm_deletion(tmp_path, monkeypatch):
    from dd_viewer.backend.discovery import scanner
    root = tmp_path / "base"
    make_base(root)
    s = register(SourceService(MemoryRegistry()), root, SourceType.BASE_GAME)
    first = scan(s, generation=0)
    old = root / "shared/other.json"
    old.unlink()
    original = scanner.digest_checked
    touched = False
    def changed(*args, **kwargs):
        nonlocal touched
        value = original(*args, **kwargs)
        if not touched:
            touched = True
            before = root.stat().st_mtime_ns
            put(root, "new-during-scan.txt", b"x")
            os.utime(root, ns=(root.stat().st_atime_ns, before + 2_000_000_000))
        return value
    monkeypatch.setattr(scanner, "digest_checked", changed)
    result = scan(s, generation=1, previous=first.entries)
    assert result.status is ScanStatus.PARTIAL and not result.complete
    assert next(d.kind for d in result.delta if d.path == "shared/other.json") is DeltaKind.UNKNOWN


def test_manifest_case_variant_and_raw_parser(tmp_path):
    s, store, index, report = setup(tmp_path / "base")
    try:
        obs = compare_manifest((("SHARED/other.json", 1),), report.entries, coverage_complete=True)
        assert obs[0].status is ManifestStatus.UNVERIFIED
        file = next(e for e in report.entries if e.kind is FileKind.HERO_INFO)
        raw = b'combat_skill: .id "a" .level 0 .atk 85% .enabled True .target @4321 .empty\n'
        ref = replace(file.ref, fingerprint=Fingerprint(hashlib.sha256(raw).hexdigest()))
        parsed = parse_bytes(ref, FileKind.HERO_INFO, raw)
        assert parsed.status is ParseStatus.OK
        fields = {f.name:f for f in parsed.nodes[0].fields}
        assert scalar_candidate(fields["atk"].values[0]) == ("PERCENT","85%")
        assert scalar_candidate(fields["enabled"].values[0]) == ("BOOLEAN",True)
        assert scalar_candidate(fields["target"].values[0]) == ("SYMBOL","@4321")
        assert fields["empty"].values == ()
        bad = b'combat_skill: .id "a"adjacent .level 0'
        assert parse_bytes(replace(ref, fingerprint=Fingerprint(hashlib.sha256(bad).hexdigest())),
            FileKind.HERO_INFO, bad).status is ParseStatus.ERROR
    finally:
        store.close()


def test_exact_localization_occurrence_and_conflicting_snapshot(tmp_path):
    s, store, index, report = setup(tmp_path / "base")
    try:
        entry = next(e for e in report.entries if e.kind is FileKind.LOCALIZATION)
        loc = LocalizationService()
        a = loc.read(s, entry)
        selected = loc.get_entry(a, language="ENGLISH", key="dialog", occurrence=1, expected_fingerprint=entry.ref.fingerprint)
        assert selected.status is LocalizationStatus.OK and selected.entries[0].text == ""
        assert loc.get_entry(a, language="english", key="dialog", occurrence=1,
            expected_fingerprint=Fingerprint("a"*64)).status is LocalizationStatus.STALE
        same = loc.resolve((a,a), source_id=s.ref.source_id, key="dialog", selected="english", coverage_complete=True)
        assert len(same.entries) == 2
        raw = b'<root><language id="english"><entry id="dialog">changed</entry></language></root>'
        b = read_localization(replace(entry.ref, fingerprint=Fingerprint(hashlib.sha256(raw).hexdigest())), raw)
        conflict = loc.resolve((a,b), source_id=s.ref.source_id, key="dialog", selected="english", coverage_complete=True)
        assert conflict.status is LocalizationStatus.UNKNOWN
    finally:
        store.close()


def test_resource_dimension_mismatch_preserves_evidence(tmp_path):
    s, store, index, report = setup(tmp_path / "base")
    try:
        put(s.root, "heroes/a/anim/page.png", png_header(15,8))
        assert index.refresh(s, expected_revision=0, generation=1)[1]
        files = {e.ref.path:e.ref for e in store.list_inventory(s.ref.source_id)}
        resource = ResourceService().inspect(s, files["heroes/a/anim/a.skel"], files["heroes/a/anim/a.atlas"],
            (files["heroes/a/anim/page.png"],))
        assert resource.status is ResourceStatus.INCOMPLETE
        item = resource.texture_observations[0]
        assert item.declared_size == (16,8) and item.actual_size == (15,8) and not item.size_matches
        assert item.region_bounds[0].status == "IN_BOUNDS"
        assert any("engine compatibility unknown" in text for text in resource.diagnostics)
    finally:
        store.close()
