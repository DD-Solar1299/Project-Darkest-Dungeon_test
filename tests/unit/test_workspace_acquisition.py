"""Synthetic selected bytes, explicit groups and independent archive evidence."""
from dataclasses import replace
from hashlib import sha256
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import Fingerprint,SourceRef,SourceStatus,SourceType
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus
from dd_viewer.shared.models.workspace import WorkspaceFile,WorkspaceOrigin
from dd_viewer.shared.models.acquisition import (SelectedInput,CopyItem,CopyGroup,CopyRequest,CopyMode,CopyStatus,
    ConflictKind,ObservedInput,ArchiveReceipt)
from dd_viewer.backend.workspace.draft import new_draft
from dd_viewer.backend.workspace.acquisition import plan_copy,stage_copy,project_staged,MAX_INPUT_BYTES
from dd_viewer.backend.workspace.origin_state import OriginState,observe_origin

def fp(raw):
    return Fingerprint(sha256(raw).hexdigest())

def input_file(path,raw=b"original",*,external=False,kind=SourceType.LOCAL_MOD):
    origin=None
    if not external:
        source=SourceRef(uuid4(),kind,uuid4(),0,SourceStatus.VALID)
        ref=FileRef(path,source=kind,source_id=source.source_id,exists=True,fingerprint=fp(raw))
        origin=WorkspaceOrigin(source,ref)
    return SelectedInput(uuid4(),path,fp(raw),len(raw),origin)

def item(path,raw=b"original",*,dest=None,external=False):
    selected=input_file(path,raw,external=external)
    return CopyItem(selected,dest or path,uuid4())

def group(*items):
    return CopyGroup(uuid4(),items)

def request(draft,*groups,mode=CopyMode.REGISTERED):
    return CopyRequest(uuid4(),draft.workspace_id,draft.base_ref,draft.generation,draft.fingerprint,mode,groups)

def observed(selected):
    return ObservedInput(selected,b"original")


@pytest.mark.parametrize("dest,conflict",[("a/x",ConflictKind.PATH),("a/X",ConflictKind.CASE),
    ("A/y",ConflictKind.CASE),("a/x/child",ConflictKind.PREFIX),("a",ConflictKind.PREFIX)])
def test_existing_path_collision_atomic_skip_and_independent_success(dest,conflict):
    existing=WorkspaceFile(uuid4(),"a/x",b"keep")
    draft=new_draft(uuid4(),(existing,))
    a,b,c=item("one",dest=dest),item("two",dest="free"),item("three",dest="other")
    plan=plan_copy(draft,request(draft,group(a,b),group(c)))
    assert [d.status for d in plan.decisions]==[CopyStatus.CONFLICT,CopyStatus.SKIPPED,CopyStatus.READY]
    assert plan.decisions[0].conflict is conflict
    calls=[]
    def read(selected):
        calls.append(selected.input_id)
        return observed(selected)
    stage=stage_copy(draft,plan,observe=read)
    assert calls==[c.selected.input_id] and len(stage.files)==1
    candidate=project_staged(draft,stage)
    assert draft.files==(existing,) and candidate.generation==1
    assert candidate.files[0]==existing and candidate.files[1].origin==c.selected.origin


def test_competing_groups_no_order_winner_and_content_not_deduplicated():
    draft=new_draft(uuid4())
    a,b,c,d=item("a",dest="same"),item("b",dest="SAME"),item("c"),item("d")
    plan=plan_copy(draft,request(draft,group(a),group(b),group(c),group(d)))
    assert [r.status for r in plan.decisions]==[CopyStatus.CONFLICT,CopyStatus.CONFLICT,CopyStatus.READY,CopyStatus.READY]
    stage=stage_copy(draft,plan,observe=observed)
    assert len(stage.files)==2 and stage.files[0].fingerprint==stage.files[1].fingerprint
    assert stage.files[0].origin.source_ref.source_id!=stage.files[1].origin.source_ref.source_id


def test_atomic_group_observation_failure_and_independent_success():
    draft=new_draft(uuid4())
    a,b,c=item("a"),item("b"),item("c")
    plan=plan_copy(draft,request(draft,group(a,b),group(c)))
    def read(selected):
        return ObservedInput(selected,b"changed") if selected==b.selected else observed(selected)
    stage=stage_copy(draft,plan,observe=read)
    assert [r.status for r in stage.report.items]==[CopyStatus.SKIPPED,CopyStatus.ERROR,CopyStatus.STAGED]
    assert [f.path for f in stage.files]==["c"]
    assert project_staged(draft,stage).files==stage.files
    assert draft.files==()


def test_external_requires_archive_and_exact_registered_evidence():
    draft=new_draft(uuid4())
    a=item("drop.txt",external=True)
    plan=plan_copy(draft,request(draft,group(a),mode=CopyMode.EXTERNAL))
    blocked=stage_copy(draft,plan,observe=observed)
    assert blocked.report.items[0].status is CopyStatus.BLOCKED and blocked.files==()
    registered=input_file("archive/drop.txt",kind=SourceType.USER_CUSTOM)
    receipt=ArchiveReceipt(plan.request.operation_id,plan.fingerprint,a.selected,registered.origin)
    stage=stage_copy(draft,plan,observe=observed,attest_archive=lambda *_:(receipt,observed(registered)))
    assert stage.files[0].origin==registered.origin and stage.report.items[0].archive==receipt
    assert project_staged(draft,stage).dirty
    assert draft.files==()
    wrong=replace(receipt,operation_id=uuid4())
    failed=stage_copy(draft,plan,observe=observed,attest_archive=lambda *_:(wrong,observed(registered)))
    assert failed.report.items[0].status is CopyStatus.ERROR and failed.files==()
    with pytest.raises(ValueError):
        ArchiveReceipt(plan.request.operation_id,plan.fingerprint,a.selected,input_file("other").origin)


def test_archive_evidence_retained_when_atomic_group_fails():
    draft=new_draft(uuid4())
    a,b=item("a",external=True),item("b",external=True)
    plan=plan_copy(draft,request(draft,group(a,b),mode=CopyMode.EXTERNAL))
    registered={i.selected.input_id:input_file("archive/"+i.destination,kind=SourceType.USER_CUSTOM) for i in (a,b)}
    def attest(p,i):
        selected=registered[i.selected.input_id]
        receipt=ArchiveReceipt(p.request.operation_id,p.fingerprint,i.selected,selected.origin)
        return receipt,ObservedInput(selected,b"bad" if i==b else b"original")
    stage=stage_copy(draft,plan,observe=observed,attest_archive=attest)
    assert stage.files==() and all(r.archive is not None for r in stage.report.items)
    assert [r.status for r in stage.report.items]==[CopyStatus.SKIPPED,CopyStatus.ERROR]
    assert project_staged(draft,stage)==draft


def test_cancellation_never_projects_partial_stage():
    draft=new_draft(uuid4())
    a,b=item("a"),item("b")
    plan=plan_copy(draft,request(draft,group(a),group(b)))
    ticks=iter((False,False,True))
    stage=stage_copy(draft,plan,observe=observed,cancelled=lambda:next(ticks,True))
    assert stage.report.cancelled and [f.path for f in stage.files]==["a"]
    assert stage.report.items[-1].status is CopyStatus.CANCELLED
    with pytest.raises(ValueError):
        project_staged(draft,stage)
    assert draft.files==()


def test_stale_or_tampered_plan_and_stage_rejected():
    draft=new_draft(uuid4())
    a,b=item("a"),item("b")
    plan=plan_copy(draft,request(draft,group(a,b)))
    stage=stage_copy(draft,plan,observe=observed)
    with pytest.raises(ValueError):
        stage_copy(replace(draft,generation=1),plan,observe=observed)
    with pytest.raises(ValueError):
        stage_copy(draft,replace(plan,decisions=plan.decisions[:1]),observe=observed)
    with pytest.raises(ValueError):
        project_staged(draft,replace(stage,files=stage.files[:1]))
    from dd_viewer.shared.models.workspace import files_fingerprint
    forged=replace(stage.report,items=(stage.report.items[0],replace(stage.report.items[1],status=CopyStatus.SKIPPED)),
        staged_fingerprint=files_fingerprint(stage.files[:1]))
    with pytest.raises(ValueError):
        project_staged(draft,replace(stage,files=stage.files[:1],report=forged))


def test_request_identity_modes_limits_and_observation_mismatch():
    draft=new_draft(uuid4())
    a=item("a")
    with pytest.raises(ValueError):
        request(draft,group(a),group(a))
    with pytest.raises(ValueError):
        request(draft,group(a,item("drop",external=True)))
    huge=replace(a,selected=replace(a.selected,size=MAX_INPUT_BYTES+1))
    with pytest.raises(ValueError):
        plan_copy(draft,request(draft,group(huge)))
    plan=plan_copy(draft,request(draft,group(a)))
    stage=stage_copy(draft,plan,observe=lambda selected:ObservedInput(replace(selected,input_id=uuid4()),b"original"))
    assert stage.report.items[0].status is CopyStatus.ERROR and not stage.files


def test_origin_observation_never_rebinds_or_changes_copy():
    a=item("a")
    origin=a.selected.origin
    source,file=origin.source_ref,origin.file_ref
    assert observe_origin(origin,source,file) is OriginState.MATCH
    assert observe_origin(origin,replace(source,source_revision=1),file) is OriginState.CHANGED
    assert observe_origin(origin,source,replace(file,fingerprint=fp(b"changed"))) is OriginState.CHANGED
    assert observe_origin(origin,source,replace(file,exists=False,read_status=ReadStatus.MISSING,fingerprint=None)) is OriginState.MISSING
    assert observe_origin(origin,source,replace(file,exists=None,read_status=ReadStatus.UNKNOWN,fingerprint=None)) is OriginState.UNKNOWN
    assert observe_origin(origin,replace(source,source_id=uuid4()),file) is OriginState.UNKNOWN
    assert observe_origin(origin,None,None) is OriginState.UNKNOWN
    assert origin.file_ref.fingerprint==fp(b"original")


def test_duplicate_archive_reuse_not_automatically_accepted():
    draft=new_draft(uuid4())
    a,b=item("a",external=True),item("b",external=True)
    plan=plan_copy(draft,request(draft,group(a,b),mode=CopyMode.EXTERNAL))
    registered=input_file("archive/file",kind=SourceType.USER_CUSTOM)
    def attest(p,i):
        return ArchiveReceipt(p.request.operation_id,p.fingerprint,i.selected,registered.origin),observed(registered)
    stage=stage_copy(draft,plan,observe=observed,attest_archive=attest)
    assert stage.files==() and stage.report.items[1].status is CopyStatus.ERROR
