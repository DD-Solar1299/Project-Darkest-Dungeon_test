"""Independent synthetic acceptance checks for DATA-001's approved RO policy.

Verification-only, not a product patch. Run explicitly with pytest against a
candidate containing the owner implementation. Initial duplicate publication is
required; ambiguous subsequent rearrangement may fail closed. The pre-policy
baseline is expected to fail the new positive cases. No actual game files used.
"""
from collections import Counter
from hashlib import sha256
import json
from uuid import uuid4

import pytest

from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.relations import RelationService
from dd_viewer.shared.contracts.query import ResolutionKind
from dd_viewer.shared.models.identity import SourceRef, SourceStatus, SourceType
from dd_viewer.shared.models.related import RelationStatus
from dd_viewer.shared.models.source_scope import SourceScope


def make_scope(tmp_path):
    root = (tmp_path / "synthetic").resolve()
    root.mkdir()
    st = root.stat()
    return SourceScope(SourceRef(uuid4(), SourceType.BASE_GAME, uuid4(), 0,
                                 SourceStatus.CANDIDATE),
                       root, root_identity=(st.st_dev, st.st_ino))


def write(scope, path, data):
    file = scope.root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)
    return file


def source_bytes(scope, kind, amounts):
    if kind == "buff":
        path = "shared/buffs/policy.buffs.json"
        data = json.dumps({"buffs": [
            *({"id": "repeat", "amount": value} for value in amounts),
            {"id": "unique", "amount": 9},
        ]}, separators=(",", ":")).encode()
        origin = b"effect: .name origin .buff_ids repeat\n"
    else:
        path = "effects/policy.effects.darkest"
        data = ("\n".join(f"effect: .name repeat .chance {value}" for value in amounts)
                + "\neffect: .name unique .chance 9\n").encode()
        origin = b"effect: .name origin .riposte_effect repeat\n"
    write(scope, path, data)
    write(scope, "effects/origin.effects.darkest", origin)
    return path, data


def hashes(scope):
    return {p.relative_to(scope.root).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in scope.root.rglob("*") if p.is_file()}


def service(store):
    return IndexService(ScannerService(), ParserService(), store)


def refresh(index, scope, generation):
    before = hashes(scope)
    try:
        report, published = index.refresh(scope, expected_revision=0, generation=generation)
    finally:
        assert hashes(scope) == before, "original fixture mutated"
    assert report.complete
    return published


def snapshots(store, scope, kind, count):
    resolved = store.resolve(kind, "repeat", scope.ref.source_id)
    assert resolved.kind is (ResolutionKind.EXACT if count == 1 else ResolutionKind.AMBIGUOUS)
    assert len(resolved.candidates) == count
    assert len({r.record_id for r in resolved.candidates}) == count
    assert (resolved.exact_ref is None) == (count > 1)
    out = {r.record_id: store.get(r) for r in resolved.candidates}
    assert all(v is not None and not v.metadata["stale"] for v in out.values())
    assert all(v.ref.data_id == "repeat" and v.ref.source_id == scope.ref.source_id
               for v in out.values())
    return out


def payloads(observations):
    return {key: repr(value.raw_data) for key, value in observations.items()}


@pytest.mark.parametrize("kind", ["buff", "effect"])
def test_occurrences_publish_without_winner_and_survive_rebuild(tmp_path, kind):
    scope = make_scope(tmp_path)
    path, raw = source_bytes(scope, kind, [1, 1, 2])
    store = IndexStore()
    restored = None
    try:
        index = service(store)
        assert refresh(index, scope, 0), "initial supported duplicate source must publish"
        first = snapshots(store, scope, kind, 3)
        assert sorted(Counter(payloads(first).values()).values()) == [1, 2]
        spans = []
        for snapshot in first.values():
            assert snapshot.evidence
            assert all(e.file_ref.path == path and e.fingerprint.digest == sha256(raw).hexdigest()
                       for e in snapshot.evidence)
            spans.append(tuple(e.span for e in snapshot.evidence))
        assert len(set(spans)) == 3
        entry = next(e for e in store.list_inventory(scope.ref.source_id) if e.ref.path == path)
        assert store.file_snapshot(entry.ref).parsed.raw == raw
        assert store.resolve(kind, "unique", scope.ref.source_id).kind is ResolutionKind.EXACT
        origin = store.resolve("effect", "origin", scope.ref.source_id).exact_ref
        edges = RelationService(store).outgoing(origin)
        assert len(edges) == 1 and edges[0].resolution is RelationStatus.AMBIGUOUS
        assert edges[0].target_ref is None and len(edges[0].candidates) == 3
        assert refresh(index, scope, 1)
        assert snapshots(store, scope, kind, 3) == first or (
            payloads(snapshots(store, scope, kind, 3)) == payloads(first)
            and {v.ref for v in snapshots(store, scope, kind, 3).values()}
            == {v.ref for v in first.values()})
        store.clear_derived()
        assert refresh(index, scope, 2)
        rebuilt = snapshots(store, scope, kind, 3)
        assert payloads(rebuilt) == payloads(first)
        assert {v.ref for v in rebuilt.values()} == {v.ref for v in first.values()}
        restored = IndexStore(checkpoint=store.identity_checkpoint())
        assert refresh(service(restored), scope, 0)
        restored_rows = snapshots(restored, scope, kind, 3)
        assert payloads(restored_rows) == payloads(first)
        assert {v.ref for v in restored_rows.values()} == {v.ref for v in first.values()}
    finally:
        if restored is not None:
            restored.close()
        store.close()


@pytest.mark.parametrize("kind", ["buff", "effect"])
@pytest.mark.parametrize("initial,changed", [([1, 2], [2, 3, 1]), ([1], [2, 1])])
def test_rearrangement_never_redirects_old_id_to_different_definition(tmp_path, kind, initial, changed):
    scope = make_scope(tmp_path)
    source_bytes(scope, kind, initial)
    store = IndexStore()
    try:
        index = service(store)
        assert refresh(index, scope, 0)
        old = snapshots(store, scope, kind, len(initial))
        old_revision = store.revision
        source_bytes(scope, kind, changed)
        # The contract permits safe refusal when identity reconciliation is
        # ambiguous. It never permits silent re-use of an old ID for new content.
        try:
            published = refresh(index, scope, 1)
        except ValueError:
            published = False
        if published:
            assert store.revision > old_revision
            current = snapshots(store, scope, kind, len(changed))
            for key in old.keys() & current.keys():
                assert current[key].raw_data == old[key].raw_data
            for key, previous in old.items():
                status, observed = store.exact_record_state(previous.ref)
                if status == "EXACT":
                    assert observed.raw_data == previous.raw_data
        else:
            assert store.revision == old_revision
            for previous in old.values():
                retained = store.get(previous.ref)
                assert retained is not None and retained.metadata["stale"]
                assert retained.raw_data == previous.raw_data
    finally:
        store.close()


@pytest.mark.parametrize("kind,invalid", [
    ("buff", b'{"buffs":[{"id":"repeat"'),
    ("effect", b'effect: .name repeat .chance 20.on_hit true'),
])
def test_supported_parse_error_is_not_unsupported_success(tmp_path, kind, invalid):
    scope = make_scope(tmp_path)
    path, _ = source_bytes(scope, kind, [1])
    store = IndexStore()
    try:
        index = service(store)
        assert refresh(index, scope, 0)
        old = snapshots(store, scope, kind, 1)
        revision = store.revision
        write(scope, path, invalid)
        assert not refresh(index, scope, 1)
        assert store.revision == revision
        for previous in old.values():
            retained = store.get(previous.ref)
            assert retained is not None and retained.metadata["stale"]
            assert retained.raw_data == previous.raw_data
    finally:
        store.close()

# Arena/unsupported classification, coverage and actual CoM grammar tests need
# the owner's approved concrete adapter plus exact file evidence. They are not
# fabricated from synthetic bytes or counted as covered by the cases above.
