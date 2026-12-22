"""T02 additional synthetic checks. Never writes to real game or Save roots."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from uuid import uuid4
import struct
import zlib

import pytest

from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint, decode_checkpoint
from dd_viewer.backend.services.common.source import SourceService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.localization import LocalizationService
from dd_viewer.shared.models.identity import SourceType, Fingerprint
from dd_viewer.shared.models.localization import LocalizationStatus
from dd_viewer.shared.models.resource_metadata import MetadataStatus
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.contracts.query import ResolutionKind


class Registry:
    def __init__(self):
        self.items = ()

    def list_scopes(self):
        return self.items

    def replace(self, expected, updated):
        assert self.items == expected
        self.items = updated


def put(root, path, raw):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    return target


def fixture(root):
    put(root, "project.xml", b"<project><Title>Fixture</Title></project>")
    put(root, "heroes/a/a.info.darkest", b'weapon: .name "a_weapon_0" .dmg 1 2\narmour: .name "a_armour_0" .hp 10\ncombat_skill: .id a .level 0\ncombat_skill: .id a .level 1\nriposte_skill: .id r .level 0\nresistances: .stun 0%\nmode: .id b')
    put(root, "heroes/a/a.art.darkest", b'weapon: .name "a_weapon_0" .icon "w.png"\narmour: .name "a_armour_0" .icon "a.png"\ncombat_skill: .id a .anim attack')
    put(root, "localization/a.string_table.xml", '<root><language id="koreana"><entry id="name">시험 영웅</entry><entry id="dialog">시험</entry><entry id="dialog"/></language></root>'.encode())
    chunk = b"IHDR" + struct.pack(">IIBBBBB", 16, 8, 8, 6, 0, 0, 0)
    put(root, "heroes/a/page.png", b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + chunk + struct.pack(">I", zlib.crc32(chunk) & 0xffffffff))
    put(root, "heroes/a/a.skel", b"\x00\x07" + b"2.1.27")
    put(root, "heroes/a/a.atlas", b"page.png\nsize: 16,8\nregion\n  rotate: false\n  xy: 0,0\n  size: 2,2\n")


def register(source, root):
    return source.apply_selected(source.preview(root, SourceType.USER_CUSTOM), confirmed=True)[0]


def setup(root):
    fixture(root)
    service = SourceService(Registry())
    scope = register(service, root)
    store = IndexStore()
    index = IndexService(ScannerService(), ParserService(), store)
    assert index.refresh(scope, expected_revision=0, generation=0)[1]
    return service, scope, store, index


def refs(store, scope):
    return {e.ref.path: e.ref for e in store.list_inventory(scope.ref.source_id)}


def test_sample_schema_equipment_riposte_and_explicit_projection(tmp_path):
    source, scope, store, index = setup(tmp_path / "mod")
    try:
        for kind, data_id in (("weapon","a_weapon_0"), ("armour","a_armour_0"),
            ("weapon_art","a_weapon_0"), ("armour_art","a_armour_0"),
            ("riposte_skill","r"), ("hero_mode","b")):
            assert store.resolve(kind, data_id, scope.ref.source_id).kind is ResolutionKind.EXACT
        files = refs(store, scope)
        info, art = files["heroes/a/a.info.darkest"], files["heroes/a/a.art.darkest"]
        r = index.hero_projection(info, art)
        assert r.status is ResultStatus.PARTIAL
        assert {c.kind:c.status for c in r.data.components} == {"weapon":"EXACT_COMPONENT","armour":"EXACT_COMPONENT","combat_skill":"EXACT_COMPONENT","riposte_skill":"MISSING_ART"}
        assert len(next(c.info_nodes for c in r.data.components if c.kind == "combat_skill")) == 2
        assert next(n for n in r.data.info_nodes if n.name == "resistances").fields[0].values[0].value == "0%"
        assert index.hero_projection(info).status is ResultStatus.PARTIAL
        assert index.hero_projection(info, info).status is ResultStatus.ERROR
        assert store.resolve("hero","a",scope.ref.source_id).kind is ResolutionKind.UNKNOWN
    finally:
        store.close()


def test_checkpoint_codec_roundtrip_corruption_and_restart(tmp_path):
    _, scope, store, index = setup(tmp_path / "mod")
    checkpoint = store.identity_checkpoint()
    ref = store.resolve("weapon","a_weapon_0",scope.ref.source_id).exact_ref
    raw, digest = encode_checkpoint(checkpoint)
    decoded = decode_checkpoint(raw, expected_fingerprint=digest)
    assert decoded == checkpoint
    with pytest.raises(ValueError):
        decode_checkpoint(raw+b" ", expected_fingerprint=digest)
    def fp(value):
        return Fingerprint(hashlib.sha256(value).hexdigest())
    invalid = json.loads(raw)
    invalid["schema_version"] = 2
    altered = json.dumps(invalid, sort_keys=True,separators=(",",":")).encode()
    with pytest.raises(ValueError):
        decode_checkpoint(altered, expected_fingerprint=fp(altered))
    duplicate = b'{"schema_version":1,"schema_version":1,"index_revision":0,"entries":[]}'
    with pytest.raises(ValueError):
        decode_checkpoint(duplicate, expected_fingerprint=fp(duplicate))
    store.close()
    restored = IndexStore(checkpoint=decoded)
    try:
        assert IndexService(ScannerService(), ParserService(), restored).refresh(scope, expected_revision=0, generation=0)[1]
        assert restored.resolve("weapon","a_weapon_0",scope.ref.source_id).exact_ref == ref
    finally:
        restored.close()


def test_explicit_source_replacement_is_new_identity_and_never_writes(tmp_path):
    first, second = tmp_path/"old", tmp_path/"new"
    fixture(first)
    fixture(second)
    source = SourceService(Registry())
    original = register(source,first)
    candidate = source.preview(second,SourceType.USER_CUSTOM)
    with pytest.raises(ValueError):
        source.replace_selected(original.ref.source_id,candidate,expected_revision=0,confirmed=False,busy=False)
    with pytest.raises(ValueError):
        source.replace_selected(original.ref.source_id,candidate,expected_revision=0,confirmed=True,busy=True)
    with pytest.raises(ValueError):
        source.replace_selected(original.ref.source_id,candidate,expected_revision=1,confirmed=True,busy=False)
    with pytest.raises(ValueError):
        source.replace_selected(original.ref.source_id,source.preview(first,SourceType.USER_CUSTOM),expected_revision=0,confirmed=True,busy=False)
    before = {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in tmp_path.rglob("*") if p.is_file()}
    old, new, refresh = source.replace_selected(original.ref.source_id,candidate,expected_revision=0,confirmed=True,busy=False)
    assert old == original.ref and new.ref.source_id != old.source_id
    assert refresh.source_id == new.ref.source_id and source.list_scopes() == (new,)
    assert before == {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in before}


def test_indexed_localization_korean_exact_empty_and_stale(tmp_path):
    _, scope, store, index = setup(tmp_path/"mod")
    try:
        service = LocalizationService(store)
        value, revision = service.resolve_indexed(scope.ref.source_id,key="dialog",selected="koreana")
        assert revision == store.revision and value.status is LocalizationStatus.OK
        assert [e.text for e in value.entries] == ["시험",""]
        found = service.search_indexed(scope.ref.source_id,language="koreana",text="시험",limit=1)
        assert found.coverage_complete and found.truncated and len(found.entries) == 1
        put(scope.root,"localization/a.string_table.xml",b"<invalid")
        # An unfinished refresh keeps the last good entries.
        assert not index.refresh(scope,expected_revision=0,generation=1,cancelled=lambda:True)[1]
        old, still_revision = service.resolve_indexed(scope.ref.source_id,key="dialog",selected="koreana")
        assert old.status is LocalizationStatus.UNKNOWN and still_revision == revision
        assert [e.text for e in old.entries] == ["시험",""]
    finally:
        store.close()


def test_loc2_explicit_unknown_without_fabricated_entry(tmp_path):
    _, scope, store, index = setup(tmp_path/"mod")
    try:
        put(scope.root,"localization/unknown.loc2",b"synthetic-unsupported")
        assert index.refresh(scope,expected_revision=0,generation=1)[1]
        snap = store.localization_snapshot(scope.ref.source_id)
        assert not snap.coverage_complete
        assert any(r.status is LocalizationStatus.UNSUPPORTED and not r.entries for r in snap.reports)
        value,_ = LocalizationService(store).resolve_indexed(scope.ref.source_id,key="missing",selected="koreana",data_id="fallback")
        assert value.status is LocalizationStatus.UNKNOWN
    finally:
        store.close()


def test_resource_metadata_committed_revision_and_failed_refresh(tmp_path):
    _, scope, store, index = setup(tmp_path/"mod")
    try:
        files = refs(store, scope)
        image = index.resource_observation(files["heroes/a/page.png"])
        assert image.status is ResultStatus.OK and image.data.metadata["dimensions"] == (16,8)
        atlas = index.resource_observation(files["heroes/a/a.atlas"])
        assert atlas.data.metadata["pages"][0]["name"] == "page.png"
        skel = index.resource_observation(files["heroes/a/a.skel"])
        assert skel.data.metadata["header_version"] == "2.1.27"
        put(scope.root,"heroes/a/a.info.darkest",b"bad line")
        assert not index.refresh(scope,expected_revision=0,generation=1,cancelled=lambda:True)[1]
        stale = index.resource_observation(files["heroes/a/page.png"])
        assert stale.status is ResultStatus.PARTIAL and stale.data.status is MetadataStatus.READY
    finally:
        store.close()
