"""A06/A08 exact read projections; synthetic fixtures, no game acceptance."""
from dataclasses import replace
from uuid import uuid4
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.relations import RelationService
from dd_viewer.backend.services.common.viewer import ViewerService
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.related import RelationDirection,RelationStatus
from dd_viewer.shared.models.localization import LocalizationStatus
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.errors import ErrorCode


def put(root,path,raw):
    p=root/path
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(raw)
    return p


def setup(root,kind=SourceType.USER_CUSTOM,*,duplicate=False):
    root.mkdir()
    stat=root.stat()
    scope=SourceScope(SourceRef(uuid4(),kind,uuid4(),0,SourceStatus.CANDIDATE),root,
        root_identity=(stat.st_dev,stat.st_ino))
    put(root,"heroes/a/a.info.darkest",b'combat_skill: .id attack .level 0 .effect hit .effect missing')
    effect=put(root,"effects/a.effects.darkest",b'effect: .name hit .buff_ids sharp')
    put(root,"shared/buffs/a.buffs.json",b'{"buffs":[{"id":"sharp","amount":0}]}')
    if duplicate:
        put(root,"effects/b.effects.darkest",b'effect: .name hit')
    return scope,effect


def publish(index,scope,generation=0):
    assert index.refresh(scope,expected_revision=0,generation=generation)[1]


def test_exact_detail_evidence_and_reverse(tmp_path):
    scope,effect=setup(tmp_path/"a")
    store=IndexStore()
    index=IndexService(ScannerService(),ParserService(),store)
    relations=RelationService(store)
    viewer=ViewerService(index,relations)
    try:
        publish(index,scope)
        ids=(scope.ref.source_id,)
        skill=store.resolve("combat_skill","attack",ids[0]).exact_ref
        target=store.resolve("effect","hit",ids[0]).exact_ref
        result=viewer.get_data(skill,allowed_sources=ids,expected_index_revision=store.revision)
        assert result.status is ResultStatus.PARTIAL
        d=result.data
        assert d.record.ref==skill and d.localization.status is LocalizationStatus.UNKNOWN
        assert d.raw_files[0].text.startswith("combat_skill:")
        assert d.raw_files[0].file_ref.fingerprint==d.record.related_files[0].fingerprint
        edges={i.edge.target_data_id:i for i in d.related.items}
        assert edges["hit"].other_ref==target
        assert edges["missing"].edge.resolution is RelationStatus.MISSING and edges["missing"].other_ref is None
        assert edges["hit"].edge.evidence.span.startswith("line:")
        assert d.related.total is None
        back=relations.get_relations(target,allowed_sources=ids,direction=RelationDirection.INCOMING)
        assert back.data.items[0].other_ref==skill and back.data.items[0].edge==edges["hit"].edge
        assert effect.read_bytes()==b'effect: .name hit .buff_ids sharp'
    finally:
        store.close()


def test_scope_revision_missing_and_stale_snapshot(tmp_path):
    scope,effect=setup(tmp_path/"a")
    other,_=setup(tmp_path/"b",SourceType.LOCAL_MOD)
    store=IndexStore()
    index=IndexService(ScannerService(),ParserService(),store)
    viewer=ViewerService(index,RelationService(store))
    try:
        publish(index,scope)
        publish(index,other)
        ids=(scope.ref.source_id,other.ref.source_id)
        ref=store.resolve("effect","hit",ids[0]).exact_ref
        assert viewer.get_data(ref,allowed_sources=(ids[1],)).errors[0].code is ErrorCode.ACCESS_DENIED
        assert viewer.get_data(replace(ref,source_id=ids[1]),allowed_sources=ids).errors[0].code is ErrorCode.INVALID_INPUT
        assert viewer.get_data(replace(ref,record_revision=None),allowed_sources=ids).errors[0].code is ErrorCode.INVALID_INPUT
        assert viewer.get_data(replace(ref,record_id=uuid4()),allowed_sources=ids).errors[0].code is ErrorCode.NOT_FOUND
        old_revision=store.revision
        effect.write_bytes(b"bad header")
        assert not index.refresh(scope,expected_revision=0,generation=1)[1]
        stale=viewer.get_data(ref,allowed_sources=ids)
        assert stale.status is ResultStatus.PARTIAL and stale.data.record.metadata["stale"]
        assert all(i.other_ref is None for i in stale.data.related.items)
        effect.write_bytes(b'effect: .name hit .buff_ids sharp .extra 1')
        publish(index,scope,2)
        assert viewer.get_data(ref,allowed_sources=ids).errors[0].code is ErrorCode.STALE_REVISION
        current=store.resolve("effect","hit",ids[0]).exact_ref
        assert current.record_id==ref.record_id
        assert viewer.get_data(current,allowed_sources=ids,expected_index_revision=old_revision).errors[0].code is ErrorCode.STALE_REVISION
    finally:
        store.close()


def test_ambiguous_claim_and_reverse_coverage(tmp_path):
    scope,_=setup(tmp_path/"a",duplicate=True)
    store=IndexStore()
    index=IndexService(ScannerService(),ParserService(),store)
    relations=RelationService(store)
    try:
        publish(index,scope)
        ids=(scope.ref.source_id,)
        ref=store.resolve("combat_skill","attack",ids[0]).exact_ref
        page=relations.get_relations(ref,allowed_sources=ids,direction=RelationDirection.OUTGOING,page_request=PageRequest(1))
        assert page.status is ResultStatus.PARTIAL and page.data.next_cursor
        second=relations.get_relations(ref,allowed_sources=ids,direction=RelationDirection.OUTGOING,
            page_request=PageRequest(1,page.data.next_cursor))
        items=page.data.items+second.data.items
        hit=next(i for i in items if i.edge.target_data_id=="hit")
        assert hit.edge.resolution is RelationStatus.AMBIGUOUS and len(hit.edge.candidates)==2 and hit.other_ref is None
        reverse=relations.get_relations(hit.edge.candidates[0],allowed_sources=ids,direction=RelationDirection.INCOMING)
        assert reverse.status is ResultStatus.PARTIAL and reverse.data.items==() and reverse.data.total is None
        wrong=relations.get_relations(ref,allowed_sources=ids,direction=RelationDirection.BOTH,
            page_request=PageRequest(1,page.data.next_cursor))
        assert wrong.errors[0].code is ErrorCode.STALE_REVISION
    finally:
        store.close()


def test_viewer_list_source_order_and_cursor(tmp_path):
    a,_=setup(tmp_path/"a")
    b,_=setup(tmp_path/"b",SourceType.LOCAL_MOD)
    store=IndexStore()
    index=IndexService(ScannerService(),ParserService(),store)
    viewer=ViewerService(index,RelationService(store))
    try:
        publish(index,a);publish(index,b)
        ids=(a.ref.source_id,b.ref.source_id)
        query=Query("effect","english",sort=("source_type",),page_request=PageRequest(1))
        first=viewer.get_data_list(query,allowed_sources=ids)
        assert first.status is ResultStatus.OK and first.data.total==2
        assert first.data.items[0].ref.source is SourceType.LOCAL_MOD
        second=viewer.get_data_list(replace(query,page_request=PageRequest(1,first.data.next_cursor)),allowed_sources=ids)
        assert second.data.items[0].ref.source is SourceType.USER_CUSTOM
        assert viewer.get_data_list(replace(query,source_filter=(b.ref.source_id,)),allowed_sources=(a.ref.source_id,)).errors[0].code is ErrorCode.ACCESS_DENIED
        assert viewer.get_data_list(query,allowed_sources=()).data.total==0
    finally:
        store.close()


def test_r02_explicit_blank_direct_claims_are_partial(tmp_path):
    scope,effect=setup(tmp_path/"a")
    original=b'effect: .name hit .buff_ids " " sharp sharp .buff_ids'
    effect.write_bytes(original)
    store=IndexStore()
    index=IndexService(ScannerService(),ParserService(),store)
    relations=RelationService(store)
    try:
        publish(index,scope)
        ids=(scope.ref.source_id,)
        ref=store.resolve("effect","hit",ids[0]).exact_ref
        page=relations.get_relations(ref,allowed_sources=ids,direction=RelationDirection.OUTGOING,
            target_type="buff",expected_index_revision=store.revision)
        assert page.status is ResultStatus.PARTIAL and page.data.total is None
        assert len(page.data.items)==2 and all(i.edge.resolution is RelationStatus.RESOLVED for i in page.data.items)
        assert len({i.edge.evidence.span for i in page.data.items})==2
        reverse=relations.get_relations(page.data.items[0].other_ref,allowed_sources=ids,direction=RelationDirection.INCOMING)
        assert len(reverse.data.items)==2 and all(any(i.edge==j.edge for j in page.data.items) for i in reverse.data.items)
        assert effect.read_bytes()==original
    finally:
        store.close()
