"""T02 independent incremental reparse regressions; full fingerprint scan retained."""
from dataclasses import replace
import os
from pathlib import Path
from uuid import uuid4

import pytest

from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.inventory import FileKind, HashStatus, DeltaKind
from dd_viewer.shared.models.parsed import ParseStatus


class CountingParser(ParserService):
    def __init__(self):
        self.calls=[]
        self.version=super().cache_version

    @property
    def cache_version(self):
        return self.version

    def parse(self,scope,entry):
        self.calls.append(entry.ref.path)
        result=super().parse(scope,entry)
        return replace(result,parser_version=self.version)


def setup(tmp_path):
    root=tmp_path/"source"
    (root/"effects").mkdir(parents=True)
    for name in ("a","b"):
        (root/f"effects/{name}.effects.darkest").write_bytes(f"effect: .name {name} .buff_ids one".encode())
    st=root.stat()
    scope=SourceScope(SourceRef(uuid4(),SourceType.USER_CUSTOM,uuid4(),0,SourceStatus.CANDIDATE),
        root,root_identity=(st.st_dev,st.st_ino))
    parser=CountingParser()
    store=IndexStore()
    index=IndexService(ScannerService(),parser,store)
    return scope,parser,store,index


def test_verified_unchanged_parse_reuse_and_same_size_mutation(tmp_path):
    scope,parser,store,index=setup(tmp_path)
    try:
        assert index.refresh(scope,expected_revision=0,generation=0)[1]
        assert len(parser.calls)==2
        old=store.resolve("effect","a",scope.ref.source_id).exact_ref
        parser.calls.clear()
        report,ok=index.refresh(scope,expected_revision=0,generation=1)
        assert ok and not parser.calls
        assert all(e.hash_status is HashStatus.VERIFIED for e in report.entries)
        assert store.resolve("effect","a",scope.ref.source_id).exact_ref==old
        path=scope.root/"effects/a.effects.darkest"
        stat=path.stat()
        path.write_bytes(b"effect: .name a .buff_ids two")
        os.utime(path,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        report,ok=index.refresh(scope,expected_revision=0,generation=2)
        assert ok and parser.calls==["effects/a.effects.darkest"]
        assert next(d.kind for d in report.delta if d.path.endswith("/a.effects.darkest")) is DeltaKind.MODIFIED
        now=store.resolve("effect","a",scope.ref.source_id).exact_ref
        assert now.record_id==old.record_id and now.record_revision==old.record_revision+1
    finally:
        store.close()


def test_parser_version_change_and_failed_refresh_last_good(tmp_path):
    scope,parser,store,index=setup(tmp_path)
    try:
        assert index.refresh(scope,expected_revision=0,generation=0)[1]
        parser.calls.clear()
        parser.version="synthetic-next-version"
        assert index.refresh(scope,expected_revision=0,generation=1)[1]
        assert len(parser.calls)==2
        revision=store.revision
        ref=store.resolve("effect","a",scope.ref.source_id).exact_ref
        parser.calls.clear()
        (scope.root/"effects/b.effects.darkest").write_bytes(b"bad header")
        report,ok=index.refresh(scope,expected_revision=0,generation=2)
        # Only the changed file is parsed again; it is published as read in part.
        assert ok and parser.calls==["effects/b.effects.darkest"]
        assert "effects/b.effects.darkest" in dict(store.partial_files(scope.ref.source_id))
        assert store.resolve("effect","a",scope.ref.source_id).exact_ref is not None
        parser.calls.clear()
        (scope.root/"effects/b.effects.darkest").write_bytes(b"effect: .name b .buff_ids one")
        assert index.refresh(scope,expected_revision=0,generation=3)[1]
        assert parser.calls==["effects/b.effects.darkest"]     # the stored copy was the broken one
        assert not store.partial_files(scope.ref.source_id)
        assert store.resolve("effect","a",scope.ref.source_id).exact_ref==ref
    finally:
        store.close()


def test_cache_rejects_unverified_previous_and_new_scope_revision(tmp_path):
    scope,parser,store,index=setup(tmp_path)
    try:
        assert index.refresh(scope,expected_revision=0,generation=0)[1]
        old=store.list_inventory(scope.ref.source_id)[0]
        assert index._reusable_parse(scope,old,replace(old,hash_status=HashStatus.METADATA_ONLY)) is None
        assert index._reusable_parse(scope,replace(old,classifier_version="other"),old) is None
        assert index._reusable_parse(replace(scope,ref=replace(scope.ref,source_revision=1)),old,old) is None
        assert index._reusable_parse(scope,old,old).status is ParseStatus.OK
    finally:
        store.close()


def test_refresh_plan_restart_pending_failure_and_retirement(tmp_path):
    from dd_viewer.shared.models.refresh_plan import RefreshNeed
    scope,parser,store,index=setup(tmp_path)
    try:
        first=index.plan_refresh((scope,))
        assert first.items[0].need is RefreshNeed.NEEDS_REFRESH and first.items[0].next_generation==0
        assert index.refresh(scope,expected_revision=0,generation=0)[1]
        assert index.plan_refresh((scope,)).items[0].need is RefreshNeed.READY
        store.prepare(scope,1)
        assert index.plan_refresh((scope,)).items[0].need is RefreshNeed.BUSY
        store.abort(scope,1)
        retry=index.plan_refresh((scope,)).items[0]
        assert retry.need is RefreshNeed.NEEDS_REFRESH and retry.next_generation==2
        conflict=index.plan_refresh((replace(scope,exclusions=("effects",)),)).items[0]
        assert conflict.need is RefreshNeed.CONFLICT
        with pytest.raises(ValueError):
            index.plan_refresh((scope,scope))
        checkpoint=store.identity_checkpoint()
        revision=store.revision
        index.reconcile_retired_sources((scope.ref.source_id,),expected_index_revision=revision)
        assert index.plan_refresh((scope,)).items[0].need is RefreshNeed.RETIRED
        retired=store.identity_checkpoint()
    finally:
        store.close()
    for saved,expected in ((checkpoint,RefreshNeed.NEEDS_REFRESH),(retired,RefreshNeed.RETIRED)):
        recovered=IndexStore(checkpoint=saved)
        try:
            plan=IndexService(ScannerService(),ParserService(),recovered).plan_refresh((scope,))
            assert plan.index_instance_id!=first.index_instance_id
            assert plan.items[0].need is expected
        finally:
            recovered.close()
