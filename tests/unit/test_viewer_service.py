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
        # A broken file is published as read in part now; a refresh that does not finish
        # (cancelled) still leaves the last good snapshot stale.
        assert not index.refresh(scope,expected_revision=0,generation=1,cancelled=lambda:True)[1]
        stale=viewer.get_data(ref,allowed_sources=ids)
        assert stale.status is ResultStatus.PARTIAL and stale.data.record.metadata["stale"]
        assert all(i.other_ref is None for i in stale.data.related.items)
        assert stale.data.description.record.coverage=="STALE"
        assert stale.data.description.record.fields==() and stale.data.description.buffs==()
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


def test_r05_declarations_and_exact_buff_provenance(tmp_path):
    scope,effect=setup(tmp_path/"a")
    other,_=setup(tmp_path/"b",SourceType.LOCAL_MOD)
    original=b'effect: .name hit .chance 0% .duration 2 .duration 3 .buff_ids sharp ambiguous missing sharp'
    effect.write_bytes(original)
    buffs=b'{"buffs":[{"id":"sharp","amount":-0.25,"has_description":false,"stat_type":"<b>raw</b>","stat_sub_type":null,"rule_data":{"condition":"x","condition":"y"}},{"id":"ambiguous","amount":1},{"id":"duplicate","amount":0,"amount":2},{"id":"empty","amount":null,"rule_data":[]},{"id":"zero","amount":0}]}'
    bp=put(scope.root,"shared/buffs/a.buffs.json",buffs)
    put(scope.root,"shared/buffs/b.buffs.json",b'{"buffs":[{"id":"ambiguous","amount":2}]}')
    put(other.root,"shared/buffs/a.buffs.json",b'{"buffs":[{"id":"sharp","amount":99},{"id":"missing","amount":10}]}')
    store=IndexStore()
    index=IndexService(ScannerService(),ParserService(),store)
    viewer=ViewerService(index,RelationService(store))
    try:
        publish(index,scope);publish(index,other)
        ids=(scope.ref.source_id,other.ref.source_id)
        def describe(kind,key):
            ref=store.resolve(kind,key,ids[0]).exact_ref
            result=viewer.get_data(ref,allowed_sources=ids,expected_index_revision=store.revision)
            assert result.status is ResultStatus.PARTIAL
            assert result.data.description.record.ref==ref
            return result.data
        d=describe("effect","hit")
        desc=d.description
        fields={f.name:f for f in desc.record.fields}
        assert desc.record.value_form=="DARKEST_RAW_TOKENS"
        assert fields["chance"].values==('["0%"]',)
        assert fields["duration"].status=="AMBIGUOUS_DUPLICATE" and not fields["duration"].values
        assert desc.buff_coverage=="PARTIAL_OR_UNKNOWN"
        assert len(desc.buffs)==4
        sharp=[link for link in desc.buffs if link.relation.edge.target_data_id=="sharp"]
        assert len(sharp)==2 and sharp[0].declaration==sharp[1].declaration
        for link in sharp:
            assert link.declaration.ref.source_id==ids[0]
            assert link.declaration.evidence[0].file_ref.fingerprint is not None
            assert link.declaration.evidence[0].span=="buffs[0].id"
        missing=next(x for x in desc.buffs if x.relation.edge.target_data_id=="missing")
        ambiguous=next(x for x in desc.buffs if x.relation.edge.target_data_id=="ambiguous")
        assert missing.declaration is None and missing.relation.edge.resolution is RelationStatus.MISSING
        assert ambiguous.declaration is None and ambiguous.relation.edge.resolution is RelationStatus.AMBIGUOUS
        f={x.name:x for x in sharp[0].declaration.fields}
        assert f["amount"].values==("-0.25",)
        assert f["has_description"].values==("false",)
        assert f["stat_sub_type"].status=="NULL"
        assert f["rule_type"].status=="NOT_DECLARED"
        assert f["stat_type"].values==('"<b>raw</b>"',)
        assert f["rule_data"].values==('{"condition": "x", "condition": "y"}',)
        duplicate={x.name:x for x in describe("buff","duplicate").description.record.fields}
        assert duplicate["amount"].status=="AMBIGUOUS_DUPLICATE" and duplicate["amount"].values==()
        empty={x.name:x for x in describe("buff","empty").description.record.fields}
        assert empty["amount"].status=="NULL" and empty["rule_data"].status=="EMPTY"
        zero={x.name:x for x in describe("buff","zero").description.record.fields}
        assert zero["amount"].values==("0",) and zero["has_description"].status=="NOT_DECLARED"
        assert d.localization.status is LocalizationStatus.UNKNOWN
        assert effect.read_bytes()==original and bp.read_bytes()==buffs
    finally:store.close()


def test_r05_description_limits_and_no_inferred_coverage(tmp_path):
    scope,effect=setup(tmp_path/"a")
    effect.write_bytes(b'effect: .name hit .buff_ids '+b' '.join([b'sharp']*17))
    import json
    raw={"buffs":[{"id":"sharp","amount":1,"rule_data":["x"*600]*20},{"id":"wide",**{f"field{i}":i for i in range(130)},"amount":42}]}
    put(scope.root,"shared/buffs/a.buffs.json",json.dumps(raw).encode())
    store=IndexStore()
    index=IndexService(ScannerService(),ParserService(),store)
    viewer=ViewerService(index,RelationService(store))
    try:
        publish(index,scope)
        sid=scope.ref.source_id
        def desc(kind,key):
            ref=store.resolve(kind,key,sid).exact_ref
            return viewer.get_data(ref,allowed_sources=(sid,),expected_index_revision=store.revision).data.description
        d=desc("effect","hit")
        assert d.buff_coverage=="LIMITED" and len(d.buffs)==16
        assert all(x.declaration.coverage=="LIMITED" for x in d.buffs)
        wide=desc("buff","wide").record
        assert wide.coverage=="LIMITED"
        assert next(x for x in wide.fields if x.name=="amount").status=="UNKNOWN_LIMIT"
    finally:store.close()
