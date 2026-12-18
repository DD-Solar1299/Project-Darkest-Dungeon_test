"""Exact discard approval, acquisition/history and project switch in local worker."""
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.workspace_copy import CopyIntent,CopyOperation as C
from dd_viewer.shared.contracts.workspace_project import ProjectIntent,ProjectOperation as P
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

def test_switch_requires_exact_discard_and_preserves_destination(tmp_path):
    root=tmp_path/"mod"
    root.mkdir()
    (root/"heroes").mkdir()
    (root/"a.json").write_bytes(b'{"name":"first"}')
    (root/"b.json").write_bytes(b'{"name":"second"}')
    s=create_read_session()
    try:
        def run(cmd): return s.execute(cmd,lambda:False)
        def copy(op,**kw): return run(ReadCommand(R.WORKSPACE,workspace=CopyIntent(op,**kw)))
        def edit(t,op=P.OPEN,**kw): return run(ReadCommand(R.WORKSPACE,workspace=ProjectIntent(op,t.workspace_id,t.generation,t.file_id,**kw)))
        preview=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD))
        ref=run(ReadCommand(R.REGISTER,token=preview.data.token,confirmed=True)).data.refresh_ref
        assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
        rows=copy(C.LIST).data.sources
        def acquire(path):
            row=next(r for r in rows if r.path==path)
            plan=copy(C.PREVIEW,selections=(row.selection_id,)).data
            return copy(C.APPLY,plan_id=plan.plan_id,confirmed=True).data.targets[0]
        a,b=acquire("a.json"),acquire("b.json")
        assert edit(a).status is ResultStatus.OK
        assert edit(b).status is ResultStatus.ERROR
        assert edit(b,discard_from=(a.workspace_id,a.generation+1),confirmed=True).status is ResultStatus.ERROR
        assert len(copy(C.LIST).data.drafts)==2
        opened=edit(b,discard_from=(a.workspace_id,a.generation),confirmed=True).data
        assert opened.discarded_workspace==a.workspace_id
        assert opened.target.workspace_id==b.workspace_id and opened.tokens[0].raw=='"second"'
        assert [d.workspace_id for d in copy(C.LIST).data.drafts]==[b.workspace_id]
        assert edit(a).status is ResultStatus.ERROR
        assert (root/"a.json").read_bytes()==b'{"name":"first"}'
    finally:
        s.close()
