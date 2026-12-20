"""GR static reference candidates; synthetic integration, not engine rules."""
import hashlib
import json
from uuid import uuid4

import pytest

from dd_viewer.backend.index.store import IndexStore, StaleCursor
from dd_viewer.backend.index.persistence import (
    InvalidIndexBackup, capture_index_backup, verify_index_backup,
)
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.relations import RelationService
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus, Fingerprint
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.contracts.query import ResolutionKind
from dd_viewer.shared.models.related import RelationStatus


def _source(root):
    root.mkdir()
    st = root.stat()
    return SourceScope(SourceRef(uuid4(), SourceType.LOCAL_MOD, uuid4(), 0, SourceStatus.CANDIDATE),
                       root, root_identity=(st.st_dev, st.st_ino))


def _put(scope, path, value):
    file = scope.root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
    return file


def _refresh(store, scope, generation):
    assert IndexService(ScannerService(), ParserService(), store).refresh(
        scope, expected_revision=0, generation=generation)[1]


def _ref(store, scope, kind, data_id):
    ref = store.resolve(kind, data_id, scope.ref.source_id).exact_ref
    assert ref is not None
    return ref


def test_mode_context_effect_chain_and_reverse_delta(tmp_path):
    scope = _source(tmp_path / "one")
    other = _source(tmp_path / "other")
    hero = _put(scope, "heroes/alpha/alpha.info.darkest",
        'id_index: .index 1\nmode: .id human\nmode: .id beast\n'
        'combat_skill: .id transform .level 0 .valid_modes human beast '
        '.human_effects shift shift .beast_effects return_effect\n')
    _put(scope, "heroes/beta/beta.info.darkest", 'id_index: .index 2\nmode: .id human\n')
    _put(scope, "effects/a.effects.darkest",
         'effect: .name shift .riposte_effect counter\n'
         'effect: .name return_effect\neffect: .name counter .buff_ids b\n')
    _put(scope, "shared/a.buffs.json", {"buffs":[{"id":"b"}]})
    _put(other, "effects/b.effects.darkest", 'effect: .name shift')
    store = IndexStore()
    relations = RelationService(store)
    try:
        _refresh(store, scope, 0)
        _refresh(store, other, 0)
        skill = _ref(store, scope, "combat_skill", "transform")
        assert store.resolve("hero_mode","human",scope.ref.source_id).kind is ResolutionKind.AMBIGUOUS
        mode = store.resolve_hero_mode(skill,"human",expected_index_revision=store.revision)
        assert mode.kind is ResolutionKind.EXACT
        assert store.get(mode.exact_ref).related_files[0].path == "heroes/alpha/alpha.info.darkest"
        assert store.resolve_hero_mode(skill,"unlisted",expected_index_revision=store.revision).kind is ResolutionKind.UNKNOWN
        shift = _ref(store,scope,"effect","shift")
        counter = _ref(store,scope,"effect","counter")
        buff = _ref(store,scope,"buff","b")
        edges = relations.outgoing(skill)
        assert [e.target_data_id for e in edges] == ["shift","shift","return_effect"]
        assert all(e.resolution is RelationStatus.RESOLVED for e in edges)
        incoming = relations.incoming(shift)
        assert len(incoming) == 2 and all(e.from_ref == skill for e in incoming)
        assert incoming[0].evidence.span != incoming[1].evidence.span
        assert relations.outgoing(shift)[0].target_ref == counter
        assert relations.outgoing(counter)[0].target_ref == buff
        rev = store.revision
        hero.write_text(hero.read_text(encoding="utf-8").replace(".human_effects shift shift", ".human_effects absent"),
                        encoding="utf-8")
        _refresh(store, scope, 1)
        new_skill = _ref(store,scope,"combat_skill","transform")
        assert new_skill.record_id == skill.record_id and new_skill.record_revision > skill.record_revision
        assert not relations.incoming(shift)
        assert relations.outgoing(new_skill)[0].resolution is RelationStatus.MISSING
        with pytest.raises(StaleCursor):
            store.resolve_hero_mode(new_skill,"human",expected_index_revision=rev)
        assert store.resolve_hero_mode(skill,"human",expected_index_revision=store.revision).kind is ResolutionKind.UNKNOWN
        store.prepare(scope,2)
        try:
            assert store.resolve_hero_mode(new_skill,"human",expected_index_revision=store.revision).kind is ResolutionKind.UNKNOWN
        finally:
            store.abort(scope,2)
    finally:
        store.close()


def test_class_claim_and_polymorphic_exclusion_no_cross_source_guess(tmp_path):
    scope = _source(tmp_path / "one")
    other = _source(tmp_path / "other")
    _put(scope, "heroes/alpha/alpha.info.darkest", "id_index: .index 1")
    _put(other, "heroes/beta/beta.info.darkest", "id_index: .index 2")
    _put(scope, "trinkets/a.entries.trinkets.json", {"entries":[
        {"id":"t","hero_class_requirements":["alpha","beta"],"buffs":[]}]})
    _put(scope, "shared/a.quirk_library.json", {"quirks":[
        {"id":"origin","is_disease":False,"incompatible_quirks":["target","missing","ambiguous"],"buffs":[]},
        {"id":"target","is_disease":True,"buffs":[]},
        {"id":"ambiguous","is_disease":False,"buffs":[]}]})
    _put(scope, "shared/b.quirk_library.json", {"quirks":[
        {"id":"ambiguous","is_disease":True,"buffs":[]}]})
    _put(other, "shared/c.quirk_library.json", {"quirks":[{"id":"missing","is_disease":False,"buffs":[]}]})
    store = IndexStore()
    try:
        _refresh(store,scope,0)
        _refresh(store,other,0)
        relations = RelationService(store)
        trinket = _ref(store,scope,"trinket","t")
        alpha = _ref(store,scope,"hero_class","alpha")
        def class_lookup(key):
            return store.resolve_trinket_class(trinket,key,expected_index_revision=store.revision)
        assert class_lookup("alpha").exact_ref == alpha
        assert class_lookup("beta").kind is ResolutionKind.MISSING
        assert class_lookup("unlisted").kind is ResolutionKind.UNKNOWN
        # Class conditions remain separate from generic graph edges; Codex owns classification.
        assert not relations.outgoing(trinket) and not relations.incoming(alpha)
        origin = _ref(store,scope,"quirk","origin")
        def lookup(target):
            return store.resolve_quirk_exclusion(origin,target,expected_index_revision=store.revision)
        assert lookup("target").exact_ref.entity_type == "disease"
        assert lookup("missing").kind is ResolutionKind.MISSING
        assert lookup("ambiguous").kind is ResolutionKind.AMBIGUOUS
        assert {r.entity_type for r in lookup("ambiguous").candidates} == {"quirk","disease"}
        assert lookup("undeclared").kind is ResolutionKind.UNKNOWN
        # Polymorphic declarations are candidates, not published exclusion edges.
        assert not relations.outgoing(origin)
    finally:
        store.close()


@pytest.mark.parametrize("mutation", ["DELETE FROM claim_targets",
    "UPDATE claim_targets SET target_data_id='forged'"])
def test_backup_rejects_reverse_index_drift_even_with_valid_digest(tmp_path, mutation):
    scope = _source(tmp_path / "one")
    _put(scope,"a.effects.darkest","effect: .name hit .buff_ids b")
    _put(scope,"a.buffs.json",{"buffs":[{"id":"b"}]})
    store, modified = IndexStore(), IndexStore()
    try:
        _refresh(store,scope,0)
        backup = capture_index_backup(store)
        modified._db.deserialize(backup.image)
        modified._db.execute(mutation)
        modified._db.commit()
        changed = modified._db.serialize()
        with pytest.raises(InvalidIndexBackup,match="reverse claim index mismatch"):
            verify_index_backup(changed,expected_image_fingerprint=Fingerprint(hashlib.sha256(changed).hexdigest()),
                checkpoint=backup.checkpoint,expected_checkpoint_fingerprint=backup.checkpoint_fingerprint,
                minimum_index_revision=backup.index_revision)
        assert verify_index_backup(backup.image,expected_image_fingerprint=backup.image_fingerprint,
            checkpoint=backup.checkpoint,expected_checkpoint_fingerprint=backup.checkpoint_fingerprint,
            minimum_index_revision=backup.index_revision)==backup.table_counts
    finally:
        modified.close()
        store.close()
