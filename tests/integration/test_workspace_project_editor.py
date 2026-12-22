"""Actual copied-project A13/A14 service; temp fixture only, no game writes."""
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.workspace_copy import CopyIntent,CopyOperation as C
from dd_viewer.shared.contracts.workspace_project import ProjectIntent,ProjectOperation as P
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

def test_project_edit_validation_and_copy_list(tmp_path):
    root=tmp_path/"mod"
    root.mkdir()
    (root/"heroes").mkdir()
    raw=b'{"name":"original","keep":"yes"}'
    (root/"a.json").write_bytes(raw)
    (root/"b.json").write_bytes(b'{"name":"second"}')
    session=create_read_session()
    try:
        def run(cmd):
            return session.execute(cmd,lambda:False)
        def copy(op,**kw):
            return run(ReadCommand(R.WORKSPACE,workspace=CopyIntent(op,**kw)))
        preview=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD))
        ref=run(ReadCommand(R.REGISTER,token=preview.data.token,confirmed=True)).data.refresh_ref
        assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
        listing=copy(C.LIST).data
        row=next(r for r in listing.sources if r.path=="a.json")
        plan=copy(C.PREVIEW,selections=(row.selection_id,)).data
        staged=copy(C.APPLY,plan_id=plan.plan_id,confirmed=True).data
        assert len(staged.targets)==1 and staged.targets[0].supported
        t=staged.targets[0]
        def edit(op,g,**kw):
            return run(ReadCommand(R.WORKSPACE,workspace=ProjectIntent(op,t.workspace_id,g,t.file_id,**kw)))
        v=edit(P.OPEN,t.generation).data
        token=next(x for x in v.tokens if x.raw=='"original"')
        assert all(x.raw!='"name"' for x in v.tokens)
        p=edit(P.PREVIEW,t.generation,token=token,fingerprint=v.fingerprint,replacement='"changed"').data
        assert p.proposed==('"original"','"changed"')
        assert edit(P.APPLY,t.generation+1,preview_id=p.state.preview.preview_id,confirmed=True).status is ResultStatus.ERROR
        a=edit(P.APPLY,t.generation,preview_id=p.state.preview.preview_id,confirmed=True).data
        assert a.state.generation==t.generation+1
        assert any(x.raw=='"changed"' for x in a.tokens)
        validation=edit(P.VALIDATE,a.state.generation).data.state.validation
        assert not validation.save_allowed and not validation.export_allowed
        assert any(x.spec.rule_id.startswith("candidate.serialize.") and x.verification.value=="PASS" for x in validation.results)
        u=edit(P.UNDO,a.state.generation).data
        assert any(x.raw=='"original"' for x in u.tokens) and u.state.validation_stale
        redo=edit(P.REDO,u.state.generation).data
        assert any(x.raw=='"changed"' for x in redo.tokens)
        listing=copy(C.LIST).data
        assert listing.drafts[0].generation==redo.state.generation and listing.drafts[0].editing_opened
        assert not listing.registered and (root/"a.json").read_bytes()==raw
        second=next(r for r in listing.sources if r.path=="b.json")
        plan=copy(C.PREVIEW,selections=(second.selection_id,),target_id=t.workspace_id,
            target_generation=redo.state.generation).data
        appended=copy(C.APPLY,plan_id=plan.plan_id,confirmed=True).data
        assert len(appended.drafts[0].files)==2 and appended.drafts[0].generation==redo.state.generation+1
        after=edit(P.OPEN,appended.drafts[0].generation).data
        assert after.state.can_undo and after.state.validation_stale
        reverted=edit(P.UNDO,after.state.generation).data
        assert any(x.raw=='"original"' for x in reverted.tokens)
        redo=edit(P.REDO,reverted.state.generation).data
        assert any(x.raw=='"changed"' for x in redo.tokens)
        assert len(copy(C.LIST).data.drafts[0].files)==2
        (root/"a.json").write_bytes(b'{"name":"changed on disk"}')
        report=edit(P.VALIDATE,redo.state.generation).data.state.validation
        assert any(x.spec.rule_id.startswith("candidate.serialize.") and x.verification.value!="PASS" for x in report.results)
    finally:
        session.close()


def test_translation_edit_in_workspace_copy_by_key(tmp_path):
    """REQ-LOC-001: copy a string table, open one entry by key past the token-list bound, edit it."""
    from tests.unit.test_workspace_localization import TABLE
    root=tmp_path/"mod"
    (root/"localization").mkdir(parents=True)
    filler="".join(f'<entry id="k{i}"><![CDATA[text {i}]]></entry>' for i in range(300)).encode()
    raw=TABLE.replace(b'<language id="koreana">',b'<language id="koreana">'+filler)
    (root/"localization"/"t.string_table.xml").write_bytes(raw)
    (root/"localization"/"koreana.loc2").write_bytes(b"\x00\x01binary")
    session=create_read_session()
    try:
        run=lambda cmd:session.execute(cmd,lambda:False)
        copy=lambda op,**kw:run(ReadCommand(R.WORKSPACE,workspace=CopyIntent(op,**kw)))
        preview=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD))
        ref=run(ReadCommand(R.REGISTER,token=preview.data.token,confirmed=True)).data.refresh_ref
        assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
        listing=copy(C.LIST).data
        assert [r.path for r in listing.sources]==["localization/t.string_table.xml"]   # .loc2 is not copied
        plan=copy(C.PREVIEW,selections=(listing.sources[0].selection_id,)).data
        t=copy(C.APPLY,plan_id=plan.plan_id,confirmed=True).data.targets[0]
        assert t.supported
        edit=lambda op,g,**kw:run(ReadCommand(R.WORKSPACE,workspace=ProjectIntent(op,t.workspace_id,g,t.file_id,**kw)))
        plain=edit(P.OPEN,t.generation).data
        assert plain.truncated and all(x.raw!="안녕 %" for x in plain.tokens)
        v=edit(P.OPEN,t.generation,locate=("koreana","hello",0)).data
        token=v.tokens[0]
        assert token.raw=="안녕 %"
        p=edit(P.PREVIEW,t.generation,token=token,fingerprint=v.fingerprint,replacement="안녕 %s").data
        assert p.proposed==("안녕 %","안녕 %s")
        a=edit(P.APPLY,t.generation,preview_id=p.state.preview.preview_id,confirmed=True).data
        again=edit(P.OPEN,a.state.generation,locate=("koreana","hello",0)).data
        assert again.tokens[0].raw=="안녕 %s"
        validation=edit(P.VALIDATE,a.state.generation).data.state.validation
        assert any(x.spec.rule_id.startswith("candidate.serialize.") and x.verification.value=="PASS" for x in validation.results)
        assert (root/"localization"/"t.string_table.xml").read_bytes()==raw      # source untouched
    finally:
        session.close()
