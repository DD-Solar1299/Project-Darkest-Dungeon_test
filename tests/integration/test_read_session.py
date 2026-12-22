"""T03 local session integration, synthetic roots only."""
from pathlib import Path
import hashlib
from dataclasses import replace
from uuid import uuid4

from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType,SourceStatus


def fixture(root,data_id="same"):
    (root/"effects").mkdir(parents=True)
    file=root/"effects/a.effects.darkest"
    file.write_bytes(f'effect: .name "{data_id}" .buff_ids "sharp"'.encode())
    return file


def execute(session,operation,**kwargs):
    return session.execute(ReadCommand(operation,**kwargs),lambda:False)


def preview(session,root,kind=SourceType.USER_CUSTOM):
    result=execute(session,ReadOperation.PREVIEW,path=str(root),source_type=kind)
    assert result.status is ResultStatus.OK and result.data.status is SourceStatus.CANDIDATE
    return result.data


def register(session,root,kind=SourceType.USER_CUSTOM):
    candidate=preview(session,root,kind)
    result=execute(session,ReadOperation.REGISTER,token=candidate.token,confirmed=True)
    assert result.status is ResultStatus.OK and result.data.refresh_ref is not None
    return result.data.refresh_ref


def refresh(session,ref):
    return execute(session,ReadOperation.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)


def search(session,types=SOURCE_TYPES,cursor=None):
    return execute(session,ReadOperation.SEARCH,query=Query("GLOBAL","koreana",text="same",page_request=PageRequest(1,cursor)),source_types=types)


def test_session_registration_explicit_refresh_search_and_removal(tmp_path):
    a,b=tmp_path/"a",tmp_path/"b"
    paths=(fixture(a),fixture(b))
    hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    session=create_read_session()
    try:
        assert execute(session,ReadOperation.LIST).data.rows==()
        first=register(session,a)
        assert search(session).status is ResultStatus.PARTIAL
        assert refresh(session,first).data.rows[0].scan_state=="READY"
        second=register(session,b,SourceType.LOCAL_MOD)
        assert refresh(session,second).status is ResultStatus.OK
        page=search(session).data
        assert page.total==2 and page.next_cursor
        following=search(session,cursor=page.next_cursor).data
        assert page.items[0].record_ref.source_id!=following.items[0].record_ref.source_id
        assert search(session,(SourceType.LOCAL_MOD,)).data.items[0].record_ref.source_id==second.source_id
        assert search(session,()).data.total==0
        removed=execute(session,ReadOperation.REMOVE,source_id=first.source_id,source_revision=0,confirmed=True)
        assert removed.status is ResultStatus.OK and len(removed.data.rows)==1
        assert search(session).data.total==1
        assert search(session,cursor=page.next_cursor).status is ResultStatus.ERROR
        assert refresh(session,first).status is ResultStatus.ERROR
        assert hashes=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    finally:
        session.close()
    fresh=create_read_session()
    try:
        assert execute(fresh,ReadOperation.LIST).data.rows==()
    finally:
        fresh.close()


def test_preview_token_and_protected_scope(tmp_path):
    safe=tmp_path/"selected"
    other=tmp_path/"other"
    protected=tmp_path/"protected"
    fixture(safe);fixture(other);fixture(protected)
    session=create_read_session(protected_roots=(protected,))
    try:
        one=preview(session,safe)
        two=preview(session,other)
        assert execute(session,ReadOperation.REGISTER,token=one.token,confirmed=True).status is ResultStatus.ERROR
        assert execute(session,ReadOperation.REGISTER,token=two.token,confirmed=True).status is ResultStatus.ERROR
        assert execute(session,ReadOperation.PREVIEW,path=str(protected),source_type=SourceType.USER_CUSTOM).status is ResultStatus.ERROR
        assert execute(session,ReadOperation.PREVIEW,path="relative",source_type=SourceType.USER_CUSTOM).status is ResultStatus.ERROR
        assert execute(session,ReadOperation.LIST).data.rows==()
    finally:
        session.close()


def test_failed_refresh_and_cancel_preserve_last_good(tmp_path):
    root=tmp_path/"selected"
    path=fixture(root)
    session=create_read_session()
    try:
        ref=register(session,root)
        assert refresh(session,ref).status is ResultStatus.OK
        first=search(session).data.items[0].record_ref
        path.write_bytes(b"invalid header")
        result=refresh(session,ref)
        # Published as read in part: the source stays READY and the file is named in a warning.
        assert result.status is ResultStatus.PARTIAL and result.data.rows[0].scan_state=="READY"
        assert [w.safe_context["path"] for w in result.warnings if w.message_key=="source.file_partial"]==[path.relative_to(root).as_posix()]
        assert search(session).data.items[0].record_ref==first   # the file keeps its last good records
        cancelled=session.execute(ReadCommand(ReadOperation.REFRESH,source_id=ref.source_id,source_revision=0,confirmed=True),lambda:True)
        assert cancelled.status is ResultStatus.CANCELLED
        path.write_bytes(b'effect: .name "same" .buff_ids "sharp"')
        assert refresh(session,ref).status is ResultStatus.OK
        assert search(session).data.items[0].record_ref==first
        missing=tmp_path/"moved"
        root.rename(missing)
        blocked=refresh(session,ref)
        assert blocked.status is ResultStatus.PARTIAL and blocked.data.rows[0].scan_state=="UNAVAILABLE"
        assert search(session).status is ResultStatus.PARTIAL and search(session).data.total is None
        assert not search(session).data.items
    finally:
        session.close()


def test_localization_diagnostic_session_scope_revision_and_binary(tmp_path):
    import pytest
    from dd_viewer.shared.errors import ErrorCode
    root=tmp_path/"a"
    fixture(root)
    loc=root/"localization"
    loc.mkdir()
    xml=loc/"a.string_table.xml"
    raw=b'<root><language id="english"><entry id="k">%s</entry></language><language id="koreana"><entry id="k">%d</entry></language></root>'
    xml.write_bytes(raw)
    (loc/"a.loc2").write_bytes(b"unsupported")
    session=create_read_session()
    try:
        source=register(session,root)
        args=dict(source_id=source.source_id,source_types=(SourceType.USER_CUSTOM,))
        assert execute(session,ReadOperation.LOC_FILES,**args).status is ResultStatus.ERROR
        assert refresh(session,source).status is ResultStatus.OK
        files=execute(session,ReadOperation.LOC_FILES,**args)
        assert files.status is ResultStatus.PARTIAL
        assert not files.data.coverage_complete and len(files.data.items)==2
        choice=next(x for x in files.data.items if x.file_ref.path.endswith(".xml"))
        binary=next(x for x in files.data.items if x.file_ref.path.endswith(".loc2"))
        assert choice.observed_languages==("english","koreana")
        assert binary.status.value=="UNSUPPORTED"
        params=dict(**args,loc_file=choice.file_ref,expected_index_revision=files.data.index_revision,
            loc_source_language="english",loc_target_language="koreana")
        diagnosis=execute(session,ReadOperation.LOC_DIAGNOSE,**params)
        assert diagnosis.status is ResultStatus.PARTIAL
        assert diagnosis.data.status=="ISSUES_OBSERVED"
        assert diagnosis.data.issues[0].code=="PROTECTED_SIGNATURE_MISMATCH"
        assert diagnosis.data.source_entries==diagnosis.data.target_entries==1
        assert execute(session,ReadOperation.LOC_FILES,source_id=source.source_id,source_types=(SourceType.LOCAL_MOD,)).errors[0].code is ErrorCode.ACCESS_DENIED
        with pytest.raises(ValueError):ReadCommand(ReadOperation.LOC_DIAGNOSE,**dict(params,loc_target_language="ENGLISH"))
        with pytest.raises(ValueError):ReadCommand(ReadOperation.LOC_DIAGNOSE,**dict(params,loc_file=replace(choice.file_ref,absolute_path=str(xml))))
        assert session.execute(ReadCommand(ReadOperation.LOC_DIAGNOSE,**params),lambda:True).status is ResultStatus.CANCELLED
        assert xml.read_bytes()==raw
        xml.write_bytes(raw.replace(b"%d",b"%s"))
        assert refresh(session,source).status is ResultStatus.OK
        assert execute(session,ReadOperation.LOC_DIAGNOSE,**params).data.status=="STALE"
        assert execute(session,ReadOperation.REMOVE,source_id=source.source_id,source_revision=0,confirmed=True).status is ResultStatus.OK
        assert execute(session,ReadOperation.LOC_DIAGNOSE,**params).errors[0].code is ErrorCode.ACCESS_DENIED
    finally:session.close()

def test_external_import_status_preserves_registered_copy_preview(tmp_path):
    from dd_viewer.shared.contracts.workspace_copy import CopyIntent, CopyOperation as Op

    root = tmp_path / "mod"
    (root / "heroes").mkdir(parents=True)
    original = root / "a.json"
    original.write_bytes(b'{"name":"original"}')
    before = hashlib.sha256(original.read_bytes()).hexdigest()
    session = create_read_session()
    try:
        ref = register(session, root, SourceType.LOCAL_MOD)
        assert refresh(session, ref).status is ResultStatus.OK

        def run(op, **kwargs):
            result = execute(session, ReadOperation.WORKSPACE,
                             workspace=CopyIntent(op, **kwargs))
            assert result.status is ResultStatus.OK
            return result.data

        listed = run(Op.LIST)
        selected = next(row for row in listed.sources if row.path == "a.json")
        pending = run(Op.PREVIEW, selections=(selected.selection_id,))
        assert pending.plan_id is not None and pending.outcome == "PREVIEW"
        for _ in range(2):
            blocked = run(Op.IMPORT_STATUS)
            assert blocked == replace(pending, outcome="IMPORT_BLOCKED")
            assert blocked.import_blocker.startswith("A01_UNVERIFIED")
        staged = run(Op.APPLY, plan_id=pending.plan_id, confirmed=True)
        assert staged.outcome == "STAGED" and len(staged.drafts) == 1
        assert not staged.registered
        assert run(Op.IMPORT_STATUS) == replace(staged, outcome="IMPORT_BLOCKED")
        assert hashlib.sha256(original.read_bytes()).hexdigest() == before
    finally:
        session.close()
