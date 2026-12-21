"""Synthetic I05 hierarchy checks, not native DD1 acceptance."""
from dataclasses import replace
from uuid import uuid4

import pytest

from dd_viewer.backend.discovery.scanner import scan
from dd_viewer.backend.index.inventory_tree import InventoryTreeStatus
from dd_viewer.backend.index.store import IndexStore, StaleCursor
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.source_scope import SourceScope


def make_scope(root, files=(), exclusions=()):
    root.mkdir()
    for relative in files:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(relative.encode("utf-8"))
    stat = root.stat()
    return SourceScope(SourceRef(uuid4(), SourceType.LOCAL_MOD, uuid4(), 0, SourceStatus.CANDIDATE),
                       root, exclusions, root_identity=(stat.st_dev, stat.st_ino))


def publish(store, scope, generation):
    store.prepare(scope, generation)
    report = scan(scope, generation=generation)
    assert store.publish(scope, report, {}, parsed_by_path={})
    return report


def test_tree_exact_children_and_literal_prefix(tmp_path):
    scope = make_scope(tmp_path / "one", ("a%/nested/one.bin", "a%/two.bin", "aX/no.bin",
                       "root.bin", "한글/파일.bin", "excluded/no.bin"), ("excluded",))
    (scope.root / "empty").mkdir()
    store = IndexStore()
    try:
        report = publish(store, scope, 0)
        revision = store.revision
        original = {e.ref.path: (scope.root / e.ref.path).read_bytes() for e in report.entries}
        page = store.inventory_children(scope, expected_index_revision=revision, limit=2)
        assert page.status is InventoryTreeStatus.CURRENT
        assert [x.name for x in page.children] == ["a%", "aX"]
        assert all(x.is_directory and x.entry is None for x in page.children)
        next_page = store.inventory_children(scope, expected_index_revision=revision, limit=2, cursor=page.next_cursor)
        assert [x.name for x in next_page.children] == ["root.bin", "한글"]
        assert next_page.next_cursor is None
        assert next_page.children[0].entry.ref == next(e.ref for e in report.entries if e.ref.path == "root.bin")
        inner = store.inventory_children(scope, expected_index_revision=revision, directory="a%")
        assert [(x.name, x.is_directory) for x in inner.children] == [("nested", True), ("two.bin", False)]
        for missing in ("empty", "excluded", "no", "root.bin"):
            assert store.inventory_children(scope, expected_index_revision=revision, directory=missing).status is InventoryTreeStatus.NOT_INDEXED
        assert all((scope.root / path).read_bytes() == raw for path, raw in original.items())
    finally:
        store.close()


def test_tree_scope_revision_and_unavailable(tmp_path):
    one = make_scope(tmp_path / "one", ("a.bin", "b.bin"))
    two = make_scope(tmp_path / "two", ("a.bin",))
    store = IndexStore()
    other = IndexStore()
    try:
        assert store.inventory_children(one, expected_index_revision=0).status is InventoryTreeStatus.UNAVAILABLE
        publish(store, one, 0)
        publish(store, two, 0)
        rev = store.revision
        page = store.inventory_children(one, expected_index_revision=rev, limit=1)
        assert page.next_cursor is not None
        assert page.children[0].entry.ref.source_id == one.ref.source_id
        assert store.inventory_children(two, expected_index_revision=rev).children[0].entry.ref.source_id == two.ref.source_id
        for scope, directory in ((two, ""), (one, "other")):
            with pytest.raises(StaleCursor):
                store.inventory_children(scope, expected_index_revision=rev, directory=directory, cursor=page.next_cursor)
        with pytest.raises(StaleCursor):
            other.inventory_children(one, expected_index_revision=0, cursor=page.next_cursor)
        wrong = replace(one, ref=replace(one.ref, source_revision=1))
        assert store.inventory_children(wrong, expected_index_revision=rev).status is InventoryTreeStatus.UNAVAILABLE
        for invalid in ("../x", "/x", "a\\b", "a//b"):
            with pytest.raises(ValueError):
                store.inventory_children(one, expected_index_revision=rev, directory=invalid)
        store.prepare(one, 1)
        assert store.inventory_children(one, expected_index_revision=rev).status is InventoryTreeStatus.STALE
        store.abort(one, 1)
        assert store.inventory_children(one, expected_index_revision=rev).status is InventoryTreeStatus.STALE
        publish(store, one, 2)
        with pytest.raises(StaleCursor):
            store.inventory_children(one, expected_index_revision=rev, cursor=page.next_cursor)
        store.retire(one, expected_index_revision=store.revision, expected_generation=2)
        assert store.inventory_children(one, expected_index_revision=store.revision).status is InventoryTreeStatus.UNAVAILABLE
    finally:
        store.close()
        other.close()


def test_tree_empty_committed_inventory(tmp_path):
    scope = make_scope(tmp_path / "empty")
    store = IndexStore()
    try:
        publish(store, scope, 0)
        page = store.inventory_children(scope, expected_index_revision=store.revision)
        assert page.status is InventoryTreeStatus.CURRENT
        assert page.children == () and page.next_cursor is None
    finally:
        store.close()
