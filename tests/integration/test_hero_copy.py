"""Exact registered hero copy scope, group staging, no physical writes."""
from dataclasses import replace
import pytest
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.workspace_copy import CopyIntent,CopyOperation as C
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

def test_hero_copy_scope_preview_cancel_stage_conflict_and_stale(tmp_path):
    s=create_read_session()
    try:
        def run(cmd): return s.execute(cmd,lambda:False)
        def copy(op,**kw): return run(ReadCommand(R.WORKSPACE,workspace=CopyIntent(op,**kw)))
        def register(name,binary=False):
            root=tmp_path/name
            folder=root/"heroes"/"alpha"
            folder.mkdir(parents=True)
            info=folder/"alpha.info.darkest"
            info.write_text("id_index: .index 0",encoding="utf-8")
            (folder/"alpha.art.darkest").write_text("combat_skill: .id hit",encoding="utf-8")
            (root/"other.json").write_text('{"x":"value"}',encoding="utf-8")
            if binary:
                (folder/"asset.png").write_bytes(b"not a png")
            p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
            ref=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
            return ref,info
        first,info=register("first")
        second,_=register("second",True)
        result=run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),source_types=(SourceType.LOCAL_MOD,)))
        rev=result.data.index_revision
        refs={row.record_ref.source_id:row.record_ref for row in result.data.items}
        a,b=refs[first.source_id],refs[second.source_id]
        def scope(ref=a,kind="RELATED",revision=rev):
            return copy(C.LIST,hero_ref=ref,hero_scope=kind,expected_index_revision=revision)
        def preview(v,**kw):
            return copy(C.PREVIEW,selections=tuple(r.selection_id for r in v.sources),**kw)
        with pytest.raises(ValueError):
            CopyIntent(C.LIST,hero_ref=replace(a,source=SourceType.BASE_GAME),hero_scope="WHOLE_MOD",expected_index_revision=rev)
        assert scope(revision=rev+1).status is ResultStatus.ERROR
        blocked=scope(b,"WHOLE_MOD").data
        assert blocked.scope_blocked and any("asset.png" in n for n in blocked.scope_notes)
        assert preview(blocked).status is ResultStatus.ERROR
        whole=scope(a,"WHOLE_MOD").data
        assert not whole.scope_blocked and len(whole.sources)==3
        w=preview(whole).data
        assert w.plan_id and w.preview_target_id and len(w.results)==3
        assert copy(C.CANCEL,plan_id=w.plan_id).data.outcome=="CANCELLED"
        related=scope().data
        assert not related.scope_blocked and len(related.sources)==2
        assert all(row.source.source_id==first.source_id for row in related.sources)
        assert copy(C.PREVIEW,selections=(related.sources[0].selection_id,)).status is ResultStatus.ERROR
        plan=preview(related).data
        assert copy(C.APPLY,plan_id=plan.plan_id,confirmed=True).data.outcome=="STAGED"
        recovered=copy(C.CANCEL,plan_id=plan.plan_id).data
        assert recovered.outcome=="STAGED" and len(recovered.drafts)==1 and not recovered.registered
        draft=recovered.drafts[0]
        assert len(draft.files)==2 and all(f.source.source_id==first.source_id for f in draft.files)
        assert info.read_text(encoding="utf-8")=="id_index: .index 0"
        conflict=preview(scope().data,target_id=draft.workspace_id,target_generation=draft.generation).data
        assert all(r.status=="CONFLICT" for r in conflict.results)
        no_copy=copy(C.APPLY,plan_id=conflict.plan_id,confirmed=True).data
        assert no_copy.outcome=="NO_COPY" and no_copy.drafts==(draft,)
        plan=preview(scope().data).data
        info.write_text("id_index: .index 1",encoding="utf-8")
        changed=copy(C.APPLY,plan_id=plan.plan_id,confirmed=True).data
        assert changed.outcome=="NO_COPY" and changed.drafts==(draft,)
        assert any(r.status=="ERROR" for r in changed.results) and not any(r.status=="STAGED" for r in changed.results)
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert scope().status is ResultStatus.ERROR
    finally:
        s.close()
