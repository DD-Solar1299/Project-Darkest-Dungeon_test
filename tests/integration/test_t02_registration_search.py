"""T02 registry recovery and search contracts, synthetic roots and byte storage only."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from uuid import uuid4

import pytest

from dd_viewer.backend.settings.registration import RegistrationRepository, RegistrationBytes, encode_registration, decode_registration
from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint, decode_checkpoint
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.source import SourceService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.search import SearchService
from dd_viewer.shared.models.registration import RegistrationSnapshot
from dd_viewer.shared.models.index_state import IdentityCheckpoint
from dd_viewer.shared.models.identity import SourceType, SourceStatus, Fingerprint
from dd_viewer.shared.contracts.query import Query, PageRequest, ResolutionKind
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.errors import ErrorCode


class BytesStorage:
    """Fixture implements the atomic storage contract; not a disk adapter."""
    def __init__(self):
        self.data = encode_registration(RegistrationSnapshot(0,()))
        self.fail = False

    def load(self):
        return self.data

    def compare_and_swap(self,expected,updated):
        if self.fail or self.data.fingerprint != expected:
            raise ValueError("simulated storage rejection")
        self.data=updated


def put(root,path,raw):
    f=root/path
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_bytes(raw)
    return f


def mod(root):
    put(root,"project.xml",b"<project><Title>Fixture</Title></project>")
    put(root,"effects/a.effects.darkest",'effect: .name "hit" .buff_ids "sharp" .note "한글"\neffect: .name "Straße" .buff_ids "cold"\neffect: .name "a%_" .buff_ids "sharp"'.encode())
    put(root,"localization/a.string_table.xml",'<root><language id="koreana"><entry id="dialog">비밀 번역</entry><entry id="dialog">다른 번역</entry><entry id="empty"/></language><language id="english"><entry id="dialog">English</entry></language></root>'.encode())


def setup_index():
    store=IndexStore()
    return store,IndexService(ScannerService(),ParserService(),store)


def register(service,root):
    return service.apply_selected(service.preview(root,SourceType.USER_CUSTOM),confirmed=True)[0]


def digest(raw):
    return Fingerprint(hashlib.sha256(raw).hexdigest())


def test_registry_restart_compare_and_swap_and_corrupt_input(tmp_path):
    storage=BytesStorage()
    registry=RegistrationRepository(storage)
    source=SourceService(registry)
    root=tmp_path/"한글 mod"
    mod(root)
    scope=register(source,root)
    initial=registry.snapshot()
    assert initial.revision==1 and initial.scopes==(scope,)
    restored=RegistrationRepository(storage)
    assert restored.snapshot()==initial
    assert SourceService(restored).apply_selected(source.preview(root,SourceType.USER_CUSTOM),confirmed=True)==(scope,None)
    assert restored.snapshot().revision==1
    storage.fail=True
    with pytest.raises(ValueError):
        source.unregister(scope.ref.source_id,expected_revision=0,confirmed=True,busy=False)
    assert restored.snapshot()==initial
    storage.fail=False
    with pytest.raises(ValueError):
        registry.replace((),())
    raw=storage.data.raw+b" "
    with pytest.raises(ValueError):
        decode_registration(RegistrationBytes(raw,digest(raw)))
    with pytest.raises(ValueError):
        RegistrationBytes(raw,storage.data.fingerprint)
    payload=json.loads(storage.data.raw)
    payload["platform"]="other"
    raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    with pytest.raises(ValueError):
        decode_registration(RegistrationBytes(raw,digest(raw)))
    assert restored.snapshot()==initial


def test_registration_replacement_and_retirement_recovery(tmp_path):
    a,b=tmp_path/"a",tmp_path/"b"
    mod(a);mod(b)
    storage=BytesStorage()
    registry=RegistrationRepository(storage)
    source=SourceService(registry)
    scope=register(source,a)
    store,index=setup_index()
    try:
        assert index.refresh(scope,expected_revision=0,generation=0)[1]
        old=store.resolve("effect","hit",scope.ref.source_id).exact_ref
        identity=store.identity_checkpoint()
        assert identity.schema_version==1
        raw,fp=encode_checkpoint(identity)
        assert decode_checkpoint(raw,expected_fingerprint=fp)==identity
        oldref,new,request=source.replace_selected(scope.ref.source_id,source.preview(b,SourceType.USER_CUSTOM),expected_revision=0,confirmed=True,busy=False)
        snapshot=RegistrationRepository(storage).snapshot()
        assert oldref==scope.ref and request.source_id==new.ref.source_id
        assert snapshot.retired_source_ids==(scope.ref.source_id,) and snapshot.scopes==(new,)
        with pytest.raises(ValueError):
            registry.replace(snapshot.scopes,(scope,))
        before=store.revision
        store.prepare(scope,1)
        with pytest.raises(ValueError):
            index.reconcile_retired_sources(snapshot.retired_source_ids,expected_index_revision=before)
        store.abort(scope,1)
        assert index.reconcile_retired_sources(snapshot.retired_source_ids,expected_index_revision=before)==before+1
        assert store.get(old) is None
        assert index.reconcile_retired_sources(snapshot.retired_source_ids,expected_index_revision=store.revision)==store.revision
        checkpoint=store.identity_checkpoint()
        assert checkpoint.schema_version==2 and checkpoint.retired_source_ids==(scope.ref.source_id,)
        assert checkpoint.entries==identity.entries
        raw,fp=encode_checkpoint(checkpoint)
        recovered=decode_checkpoint(raw,expected_fingerprint=fp)
        assert recovered==checkpoint
    finally:
        store.close()
    second=IndexStore(checkpoint=recovered)
    index=IndexService(ScannerService(),ParserService(),second)
    try:
        with pytest.raises(ValueError):
            index.refresh(scope,expected_revision=0,generation=2)
        assert index.refresh(new,expected_revision=0,generation=0)[1]
        assert second.resolve("effect","hit",new.ref.source_id).exact_ref.record_id!=old.record_id
        assert second.resolve("effect","hit",scope.ref.source_id).kind is ResolutionKind.UNKNOWN
    finally:
        second.close()


def test_unscanned_retired_id_is_blocked_and_v1_checkpoint_still_supported(tmp_path):
    root=tmp_path/"never-scanned"
    mod(root)
    registry=RegistrationRepository(BytesStorage())
    source=SourceService(registry)
    scope=register(source,root)
    source.unregister(scope.ref.source_id,expected_revision=0,confirmed=True,busy=False)
    store,index=setup_index()
    try:
        assert index.reconcile_retired_sources(registry.snapshot().retired_source_ids,expected_index_revision=0)==1
        with pytest.raises(ValueError):
            index.refresh(scope,expected_revision=0,generation=0)
        raw,fp=encode_checkpoint(IdentityCheckpoint((),0))
        assert decode_checkpoint(raw,expected_fingerprint=fp).schema_version==1
    finally:
        store.close()


def test_discovery_and_relocation_preview_does_not_rebind(tmp_path):
    root=tmp_path/"original"
    mod(root)
    source=SourceService(RegistrationRepository(BytesStorage()))
    scope=register(source,root)
    found,issues=source.discover(manual=((root,SourceType.USER_CUSTOM),(root,SourceType.USER_CUSTOM)))
    assert len(found)==1 and not issues
    destination=tmp_path/"moved"
    root.rename(destination)
    observation=source.relocation_preview(scope.ref.source_id,destination,expected_revision=0)
    assert observation.previous_status is SourceStatus.MISSING
    assert observation.candidate.status is SourceStatus.CANDIDATE
    assert observation.same_identity_rebind_enabled is False
    assert source.list_scopes()==(scope,)
    with pytest.raises(ValueError):
        source.relocation_preview(scope.ref.source_id,destination,expected_revision=1)


def test_search_raw_id_unicode_scope_and_suggestion(tmp_path):
    root=tmp_path/"mod"
    mod(root)
    source=SourceService(RegistrationRepository(BytesStorage()))
    scope=register(source,root)
    store,index=setup_index()
    try:
        assert index.refresh(scope,expected_revision=0,generation=0)[1]
        search=SearchService(index)
        ids=(scope.ref.source_id,)
        def run(text,filters=None,kind="GLOBAL",language="koreana"):
            return search.search(Query(kind,language,text=text,filters=filters or {}),allowed_sources=ids)
        match=run("HIT sharp",{"field":"all"})
        assert match.status is ResultStatus.OK and match.data.total==1
        hit=match.data.items[0]
        assert hit.record_ref.data_id=="hit" and hit.fallback and hit.translation_entry is None
        assert {m.field for m in hit.matches}>={"data_id","raw:buff_ids"}
        raw=run("한글",{"field":"raw"})
        assert raw.data.total==1 and raw.data.items[0].matches[0].span.startswith("line:")
        assert raw.data.items[0].matches[0].raw=='"한글"'
        folded=run("SS",{"field":"data_id"})
        assert folded.data.items[0].matches[0].highlight_spans==((4,5),)
        assert run("%_").data.items[0].record_ref.data_id=="a%_"
        assert run("hit cold",{"field":"all","operator":"OR","exclude":"sharp"}).data.total==1
        assert run("비밀",{"field":"all"}).data.total==0
        tr=run("비밀",kind="TRANSLATION")
        assert tr.data.total==1 and tr.data.items[0].translation_entry.text=="비밀 번역"
        assert tr.data.items[0].record_ref is None and tr.data.items[0].language=="koreana"
        assert search.suggest("str",allowed_sources=ids).data.items[0].record_ref.data_id=="Straße"
        assert search.search(Query("GLOBAL","english",source_filter=(uuid4(),)),allowed_sources=ids).status is ResultStatus.ERROR
        empty=search.search(Query("GLOBAL","english",source_filter=()),allowed_sources=ids)
        assert empty.status is ResultStatus.OK and empty.data.total==0
    finally:
        store.close()


def test_translation_cursor_and_unknown_coverage(tmp_path):
    root=tmp_path/"mod"
    mod(root)
    source=SourceService(RegistrationRepository(BytesStorage()))
    scope=register(source,root)
    store,index=setup_index()
    try:
        assert index.refresh(scope,expected_revision=0,generation=0)[1]
        search=SearchService(index)
        ids=(scope.ref.source_id,)
        q=Query("TRANSLATION","koreana",text="번역",page_request=PageRequest(1))
        first=search.search(q,allowed_sources=ids)
        assert first.status is ResultStatus.OK and first.data.total==2
        cursor=first.data.next_cursor
        second=search.search(replace(q,page_request=PageRequest(1,cursor)),allowed_sources=ids)
        assert second.data.items[0].translation_entry.occurrence==1
        assert second.data.next_cursor is None
        wrong=search.search(replace(q,language="english",page_request=PageRequest(1,cursor)),allowed_sources=ids)
        assert wrong.errors[0].code is ErrorCode.STALE_REVISION
        put(root,"localization/a.loc2",b"unsupported")
        assert index.refresh(scope,expected_revision=0,generation=1)[1]
        stale=search.search(replace(q,page_request=PageRequest(1,cursor)),allowed_sources=ids)
        assert stale.errors[0].code is ErrorCode.STALE_REVISION
        partial=search.search(q,allowed_sources=ids)
        assert partial.status is ResultStatus.PARTIAL and partial.data.total is None
        assert partial.data.items[0].translation_entry.text
    finally:
        store.close()


def test_record_search_pages_and_json_raw_coverage(tmp_path):
    root=tmp_path/"mod"
    mod(root)
    put(root,"shared/buffs/a.buffs.json",b'{"buffs":[{"id":"one","amount":0}]}')
    source=SourceService(RegistrationRepository(BytesStorage()))
    scope=register(source,root)
    store,index=setup_index()
    try:
        assert index.refresh(scope,expected_revision=0,generation=0)[1]
        search=SearchService(index)
        ids=(scope.ref.source_id,)
        for sort in (("data_id",),("-data_id",)):
            q=Query("GLOBAL","english",sort=sort,page_request=PageRequest(1))
            r=search.search(q,allowed_sources=ids)
            seen=[]
            while True:
                assert r.status is ResultStatus.OK and r.data.total==4
                seen.append(r.data.items[0].record_ref.data_id)
                if not r.data.next_cursor:
                    break
                r=search.search(replace(q,page_request=PageRequest(1,r.data.next_cursor)),allowed_sources=ids)
            assert seen==sorted(("hit","Straße","a%_","one"),key=lambda x:(x.casefold(),x),reverse=sort==("-data_id",))
        raw=search.search(Query("GLOBAL","english",text="sharp",filters={"field":"raw"}),allowed_sources=ids)
        assert raw.status is ResultStatus.PARTIAL and raw.data.total is None
        effects=search.search(Query("EFFECT","english",text="sharp",filters={"field":"raw"}),allowed_sources=ids)
        assert effects.status is ResultStatus.OK and effects.data.total==2
    finally:
        store.close()
