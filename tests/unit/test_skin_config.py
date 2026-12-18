"""HS-18 synthetic document, Workspace projections and restore review."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RecordRef,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinResourceCandidate,SkinSourceObservation,SkinScanResult
from dd_viewer.shared.models.skin_palette import project_palette,SlotPolicy
from dd_viewer.shared.models.skin_slot_edit import start_manual
from dd_viewer.shared.models.skin_slot_allocation import SlotIntent
from dd_viewer.shared.models.skin_merge_review import request_exclusion
from dd_viewer.shared.models.skin_fx import FxSelection,discover_fx,set_fx_enabled
from dd_viewer.shared.models.skin_fx_priority import FxPriority
from dd_viewer.shared.models.skin_merge_plan import HeroPlanInput,project_hero_merge,project_skin_pack

def fixture(data_id="alpha",revision=9,source=None):
    src=source or SourceRef(uuid4(),SourceType.BASE_GAME,uuid4(),1,SourceStatus.VALID)
    hero=RecordRef("hero_class",uuid4(),data_id,src.source_type,src.source_id,record_revision=1)
    root="heroes/"+data_id
    def resource(path,role):
        return SkinResourceCandidate(FileRef(root+"/"+path,source=src.source_type,source_id=src.source_id,exists=True,fingerprint=Fingerprint("a"*64)),role)
    c=SkinCandidate(uuid4(),hero,src,root,root+"/"+data_id+"_A","A",data_id+"_","EXACT_HERO_CONTEXT",
        (resource(data_id+"_A/body.png","PNG"),resource(data_id+"_A/fx/hit.png","FX_PNG")))
    report=SkinScanResult(hero,revision,(SkinSourceObservation(src,"COMMITTED_INVENTORY",True,(c,),
        (resource("anim/body.skel","SHARED_SKEL"),resource("fx/hit.png","SHARED_FX_PNG"))),),None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    state=FxSelection(discover_fx(report))
    state=set_fx_enabled(state,state.catalog.providers[0],True)
    return HeroPlanInput(report,(c,),start_manual(project_palette(report,(c,))),(),state,FxPriority(state.catalog))


import json
from dd_viewer.shared.models.workspace import WorkspaceDraft,WorkspaceRef,WorkspaceSnapshot
from dd_viewer.shared.models.skin_fx_priority import set_priority
from dd_viewer.shared.models.skin_config import (capture_skin_config,encode_config,decode_config,prepare_config_file,
    read_committed_config,config_dirty,inspect_restore,prepare_load,accept_load)

def saved_fixture():
    inp=fixture()
    c=inp.selected[0]
    policy=SlotPolicy(inp.report.hero_ref,9,("A","B"),(),(),"alpha_",("A","B"),("synthetic only",),"VERIFIED")
    manual=start_manual(project_palette(inp.report,inp.selected,policy=policy),(SlotIntent(c,9,"B",True),),full_scope=True)
    inp=replace(inp,manual=manual,intents=(request_exclusion(inp.report,inp.selected,c),),
        fx_priority=set_priority(inp.fx_selection,inp.fx_priority,inp.fx_selection.enabled[0],7))
    doc=capture_skin_config(uuid4(),uuid4(),None,0,"My draft",(inp,))
    return inp,doc

def test_document_roundtrip_preserves_incomplete_intents_and_version():
    inp,doc=saved_fixture()
    data=encode_config(doc)
    decoded=decode_config(data)
    assert decoded.status=="PARSED_RECHECK_REQUIRED" and decoded.config==doc
    h=doc.heroes[0]
    assert h.candidates[0].selected and h.candidates[0].locked and h.candidates[0].requested_slot=="B"
    assert h.candidates[0].review=="EXCLUDE" and h.fx[0].enabled and h.fx[0].priority==7
    assert not doc.staging_allowed and not doc.export_allowed
    obj=json.loads(data)
    obj["schema_version"]=0
    assert decode_config(json.dumps(obj).encode()).status=="UNSUPPORTED_SCHEMA"
    obj["schema_version"]=1
    obj["extra"]="ignored?"
    assert decode_config(json.dumps(obj).encode()).status=="INVALID_DOCUMENT"
    assert decode_config(b'{"schema_version":1,"schema_version":1}').status=="INVALID_DOCUMENT"
    assert decode_config(b"not json").status=="INVALID_DOCUMENT"

def test_workspace_file_proposal_and_committed_projection_no_mutation():
    inp,doc=saved_fixture()
    draft=WorkspaceDraft(doc.workspace_id,None,None,0,())
    file_id=uuid4()
    proposed=prepare_config_file(draft,doc,file_id)
    assert not draft.files and proposed.origin is None
    snapshot=WorkspaceSnapshot(WorkspaceRef(doc.workspace_id,0),None,uuid4(),(proposed,))
    assert read_committed_config(snapshot,doc.plan_id).config==doc
    assert read_committed_config(snapshot,uuid4()).status=="NOT_FOUND"
    foreign=WorkspaceSnapshot(WorkspaceRef(uuid4(),0),None,uuid4(),(proposed,))
    assert read_committed_config(foreign,doc.plan_id).status=="WORKSPACE_CONTEXT_MISMATCH"
    with pytest.raises(ValueError):prepare_config_file(replace(draft,workspace_id=uuid4()),doc,file_id)
    with pytest.raises(ValueError):prepare_config_file(replace(draft,generation=1),doc,file_id)
    existing=replace(draft,files=(proposed,))
    edited=replace(doc,pack_name="Changed")
    with pytest.raises(ValueError):prepare_config_file(existing,edited,file_id)
    updated=prepare_config_file(existing,edited,file_id,expected_existing=proposed.fingerprint)
    assert decode_config(updated.content).config==edited and existing.files==(proposed,)
    assert read_committed_config(snapshot,doc.plan_id).config==doc

def test_restore_exact_changed_missing_and_no_automatic_replacement():
    inp,doc=saved_fixture()
    check=inspect_restore(doc,doc.workspace_id,(inp.report,))
    assert any(f.kind=="CANDIDATE" and f.status=="EXACT_OBSERVATION_MATCH_RECHECK" for f in check.findings)
    assert any(f.status=="LOCK_RECHECK_REQUIRED" for f in check.findings)
    assert not check.export_allowed
    c=inp.selected[0]
    row=inp.report.sources[0]
    changed=replace(c,files=(replace(c.files[0],ref=replace(c.files[0].ref,fingerprint=Fingerprint("b"*64))),)+c.files[1:])
    report=replace(inp.report,sources=(replace(row,candidates=(changed,)),))
    check=inspect_restore(doc,doc.workspace_id,(report,))
    assert any(f.kind=="CANDIDATE" and f.status=="OBSERVATION_CHANGED" for f in check.findings)
    missing=replace(inp.report,sources=(replace(row,candidates=()),))
    check=inspect_restore(doc,doc.workspace_id,(missing,))
    assert any(f.kind=="CANDIDATE" and f.status=="NOT_OBSERVED_IN_COMPLETE_SCAN" for f in check.findings)
    partial=replace(missing,sources=(replace(missing.sources[0],complete=False),))
    assert any(f.kind=="CANDIDATE" and f.status=="SOURCE_PARTIAL" for f in inspect_restore(doc,doc.workspace_id,(partial,)).findings)
    same_name=replace(inp.report,hero_ref=replace(inp.report.hero_ref,record_id=uuid4()))
    assert any(f.status=="HERO_NOT_IN_SCAN" for f in inspect_restore(doc,doc.workspace_id,(same_name,)).findings)
    with pytest.raises(ValueError):inspect_restore(doc,uuid4(),(inp.report,))

def test_dirty_load_confirmation_and_stale_proposal():
    inp,doc=saved_fixture()
    assert not config_dirty(replace(doc,base_revision=1,draft_generation=3),doc)
    edited=replace(doc,pack_name="Unsaved")
    assert config_dirty(edited,doc)
    proposal=prepare_load(edited,doc,doc,(inp.report,))
    assert proposal.confirmation_required
    with pytest.raises(ValueError):accept_load(proposal,edited,doc,(inp.report,))
    with pytest.raises(ValueError):accept_load(proposal,replace(edited,pack_name="Newer"),doc,(inp.report,),confirmed=True)
    with pytest.raises(ValueError):accept_load(proposal,edited,doc,(replace(inp.report,index_revision=10),),confirmed=True)
    result=accept_load(proposal,edited,doc,(inp.report,),confirmed=True)
    assert result.config==doc and not result.staging_allowed
    assert edited.pack_name=="Unsaved"

def test_force_consent_not_restored_and_slot_conflicts_retained():
    from dd_viewer.shared.models.skin_merge_review import request_force,slot_request_files
    inp,doc=saved_fixture()
    c=inp.selected[0]
    inp=replace(inp,intents=(request_force(inp.report,inp.selected,c,slot_request_files(c),confirmed=True),))
    doc=capture_skin_config(doc.workspace_id,doc.plan_id,None,0,doc.pack_name,(inp,))
    assert doc.heroes[0].candidates[0].review=="FORCE_REQUEST"
    assert doc.heroes[0].candidates[0].force_paths
    assert b"risk_confirmed" not in encode_config(doc)
    assert any(f.status=="FORCE_RECONFIRM_REQUIRED" for f in inspect_restore(doc,doc.workspace_id,(inp.report,)).findings)
    h=doc.heroes[0]
    other=replace(h.candidates[0],candidate_id=uuid4(),review="AUTO",force_paths=())
    collision=replace(doc,heroes=(replace(h,candidates=h.candidates+(other,)),))
    result=inspect_restore(collision,doc.workspace_id,(inp.report,))
    assert sum(f.status=="SAVED_SLOT_CONFLICT" for f in result.findings)==2
    assert not result.export_allowed

from dd_viewer.shared.models.skin_config_restore import project_restored_intents
from dd_viewer.shared.models.skin_config_save import prepare_config_save,inspect_config_save,pointer_of
from dd_viewer.shared.models.workspace import files_fingerprint
from dd_viewer.shared.models.transaction import CommitPlan,CommitReceipt,JournalState

def test_restore_projection_preserves_exact_intents_without_policy_or_authority():
    inp,doc=saved_fixture()
    proposal=prepare_load(doc,doc,doc,(inp.report,))
    restored=project_restored_intents(proposal,doc,doc,(inp.report,))
    assert restored.status=="SESSION_DRAFT_RECHECK_REQUIRED" and not restored.export_allowed
    draft=restored.draft.heroes[0]
    assert draft.review.selected==inp.selected and draft.review.rows[0].intent=="EXCLUDE"
    assert draft.candidates[0].locked and draft.candidates[0].requested_slot=="B"
    assert draft.candidates[0].checked_slot is None and draft.slots.draft.policy.verification=="UNKNOWN"
    assert draft.fx.priority_result.selection.enabled==inp.fx_selection.enabled
    assert dict(draft.fx.priority_result.priority.values)==dict(inp.fx_priority.values)
    assert not draft.staging_allowed
    assert not draft.inputs.manual.full_scope

def test_restore_all_or_nothing_on_change_or_force_history():
    from dd_viewer.shared.models.skin_merge_review import request_force,slot_request_files
    inp,doc=saved_fixture()
    newer=replace(inp.report,index_revision=10)
    proposal=prepare_load(doc,doc,doc,(newer,))
    result=project_restored_intents(proposal,doc,doc,(newer,))
    assert result.draft is None and "INDEX_CHANGED" in result.blockers
    c=inp.selected[0]
    force=replace(inp,intents=(request_force(inp.report,inp.selected,c,slot_request_files(c),confirmed=True),))
    target=capture_skin_config(doc.workspace_id,doc.plan_id,None,0,doc.pack_name,(force,))
    result=project_restored_intents(prepare_load(doc,doc,target,(inp.report,)),doc,doc,(inp.report,))
    assert result.draft is None and "FORCE_RECONFIRM_REQUIRED" in result.blockers
    assert result.review.config==target
    h=doc.heroes[0]
    malformed=replace(doc,heroes=(replace(h,candidates=(replace(h.candidates[0],folder="heroes/alpha/other_A"),)),))
    result=project_restored_intents(prepare_load(doc,doc,malformed,(inp.report,)),doc,doc,(inp.report,))
    assert result.draft is None and "SAVED_IDENTITY_MISMATCH" in result.blockers

def save_fixture():
    inp,doc=saved_fixture()
    first=WorkspaceDraft(doc.workspace_id,None,None,0,())
    file_id=uuid4()
    original=prepare_config_file(first,doc,file_id)
    prev=WorkspaceSnapshot(WorkspaceRef(doc.workspace_id,0),None,uuid4(),(original,))
    draft=WorkspaceDraft(doc.workspace_id,prev.ref,files_fingerprint(prev.files),1,prev.files)
    edited=replace(doc,base_revision=0,draft_generation=1,pack_name="Edited")
    proposal=prepare_config_save(draft,edited,file_id,uuid4(),previous=prev,expected_existing=original.fingerprint)
    frozen=proposal.frozen
    snap=WorkspaceSnapshot(WorkspaceRef(doc.workspace_id,1),0,uuid4(),frozen.files)
    plan=CommitPlan(proposal.operation_id,snap.transaction_id,doc.workspace_id,pointer_of(prev),frozen.generation,
        frozen.fingerprint,pointer_of(snap),9,"synthetic")
    return doc,edited,proposal,prev,snap,plan

def test_save_precommit_failure_preserves_previous_and_dirty():
    original,edited,p,prev,snap,plan=save_fixture()
    receipt=CommitReceipt(plan,JournalState.ABORTED,None,"precommit_failed")
    result=inspect_config_save(p,edited,receipt,observed_pointer=pointer_of(prev),observed_snapshot=prev)
    assert result.status=="PRECOMMIT_ABORTED_PREVIOUS_PROJECTION_UNCHANGED"
    assert result.previous_config==original and result.previous_projection_verified and result.dirty
    assert result.committed_config is None and result.retry_blocked and not result.registry_write_allowed
    assert read_committed_config(prev,original.plan_id).config==original
    assert inspect_config_save(p,edited,receipt).status=="RECOVERY_REQUIRED"
    assert inspect_config_save(p,edited,None).status=="SAVE_OUTCOME_UNKNOWN"
    with pytest.raises(ValueError):inspect_config_save(p,edited,replace(receipt,plan=replace(plan,operation_id=uuid4())))

def test_save_pointer_uncertainty_and_index_failure_do_not_rewrite_baseline():
    original,edited,p,prev,snap,plan=save_fixture()
    unknown=CommitReceipt(plan,JournalState.RECOVERY_REQUIRED,None,"pointer_confirmation_unknown")
    result=inspect_config_save(p,edited,unknown,observed_pointer=pointer_of(snap),observed_snapshot=snap)
    assert result.status=="RECOVERY_REQUIRED" and result.dirty and not result.commit_projection_verified
    committed=CommitReceipt(plan,JournalState.INDEX_PENDING,pointer_of(snap),"index_refresh_pending")
    result=inspect_config_save(p,edited,committed,observed_pointer=pointer_of(snap),observed_snapshot=snap)
    assert result.status=="COMMIT_PROJECTION_INDEX_PENDING" and result.commit_projection_verified
    assert result.committed_config==edited and not result.dirty and not result.registry_write_allowed
    newer=replace(edited,draft_generation=2,pack_name="Newer")
    result=inspect_config_save(p,newer,committed,observed_pointer=pointer_of(snap),observed_snapshot=snap)
    assert result.dirty and result.committed_config==edited and newer.pack_name=="Newer"
    assert inspect_config_save(p,edited,committed,observed_pointer=pointer_of(prev),observed_snapshot=prev).status=="RECOVERY_REQUIRED"
    assert read_committed_config(prev,original.plan_id).config==original
    with pytest.raises(ValueError):inspect_config_save(p,replace(edited,pack_name="Untracked"),committed)


def test_worker_skin_plan_draft_roundtrip_and_replay():
    from dd_viewer.backend.runtime.skin_plan_session import SkinPlanDraftSession
    from dd_viewer.shared.contracts.skin_plan_session import SkinPlanIntent
    inp=fixture()
    drafts={}
    service=SkinPlanDraftSession(drafts,{},revision=lambda:9,clock=lambda:1,max_drafts=2,max_bytes=8*1024*1024,ttl=10)
    def scan(ref,ids,rev):return inp.report if ref==inp.report.hero_ref and rev==9 else None
    def run(intent):return service.execute(intent,scan=scan,cancelled=lambda:False)
    preview=run(SkinPlanIntent("PREVIEW_SAVE",pack_name="Pack",inputs=(inp,)))
    assert preview.status=="SAVE_PREVIEW_ONLY" and not drafts
    saved=run(SkinPlanIntent("APPLY_SAVE",preview_id=preview.preview_id,confirmed=True))
    assert saved.status=="VOLATILE_DRAFT_UPDATED" and len(drafts)==1 and not saved.durable_saved
    assert saved.selected.generation==1 and drafts[saved.selected.workspace_id].dirty
    with pytest.raises(ValueError):run(SkinPlanIntent("APPLY_SAVE",preview_id=preview.preview_id,confirmed=True))
    loaded=run(SkinPlanIntent("LOAD",target=saved.selected,confirmed=True))
    assert loaded.restored.status=="SESSION_DRAFT_RECHECK_REQUIRED"
    assert loaded.restored.draft.heroes[0].review.selected==inp.selected
    # Exercise the actual immutable response boundary, not only the service.
    from dd_viewer.shared.contracts.result import Result,ResultStatus
    assert Result(ResultStatus.OK,loaded).data.restored.draft.heroes[0].inputs.fx_selection.enabled_ids==inp.fx_selection.enabled_ids
    assert not loaded.export_allowed
    update=run(SkinPlanIntent("PREVIEW_SAVE",target=saved.selected,pack_name="Renamed",inputs=(inp,)))
    result=run(SkinPlanIntent("APPLY_SAVE",preview_id=update.preview_id,confirmed=True))
    assert result.selected.generation==2 and len(drafts)==1
    with pytest.raises(ValueError):run(SkinPlanIntent("LOAD",target=saved.selected,confirmed=True))


def test_worker_skin_plan_rejects_changed_observation_and_preserves_previous():
    from dd_viewer.backend.runtime.skin_plan_session import SkinPlanDraftSession
    from dd_viewer.shared.contracts.skin_plan_session import SkinPlanIntent
    inp=fixture()
    drafts={}
    current=[inp.report]
    service=SkinPlanDraftSession(drafts,{},revision=lambda:9,clock=lambda:1,max_drafts=2,max_bytes=8*1024*1024,ttl=10)
    def run(intent):return service.execute(intent,scan=lambda *_:current[0],cancelled=lambda:False)
    p=run(SkinPlanIntent("PREVIEW_SAVE",pack_name="Pack",inputs=(inp,)))
    saved=run(SkinPlanIntent("APPLY_SAVE",preview_id=p.preview_id,confirmed=True))
    before=drafts.copy()
    p=run(SkinPlanIntent("PREVIEW_SAVE",target=saved.selected,pack_name="Changed",inputs=(inp,)))
    current[0]=replace(inp.report,default_reason="different")
    with pytest.raises(ValueError):run(SkinPlanIntent("APPLY_SAVE",preview_id=p.preview_id,confirmed=True))
    assert drafts==before
    current[0]=None
    restored=run(SkinPlanIntent("LOAD",target=saved.selected,confirmed=True))
    assert restored.restored.status=="HISTORICAL_ONLY" and restored.restored.draft is None
    assert drafts==before


def test_worker_config_expiry_after_rescan_and_lineage_guard():
    from dd_viewer.backend.runtime.skin_plan_session import SkinPlanDraftSession
    from dd_viewer.shared.contracts.skin_plan_session import SkinPlanIntent
    inp=fixture()
    drafts={}
    clock=[1]
    service=SkinPlanDraftSession(drafts,{},revision=lambda:9,clock=lambda:clock[0],max_drafts=2,max_bytes=8*1024*1024,ttl=10)
    def run(intent,scan=None):
        return service.execute(intent,scan=scan or (lambda *_:inp.report),cancelled=lambda:False)
    p=run(SkinPlanIntent("PREVIEW_SAVE",pack_name="Pack",inputs=(inp,)))
    saved=run(SkinPlanIntent("APPLY_SAVE",preview_id=p.preview_id,confirmed=True))
    before=drafts.copy()
    p=run(SkinPlanIntent("PREVIEW_SAVE",target=saved.selected,pack_name="Next",inputs=(inp,)))
    def slow_scan(*_):
        clock[0]=12
        return inp.report
    with pytest.raises(ValueError):run(SkinPlanIntent("APPLY_SAVE",preview_id=p.preview_id,confirmed=True),slow_scan)
    assert drafts==before
    # A document claiming a generation not yet written is not a valid draft row.
    d=before[saved.selected.workspace_id]
    f=d.files[0]
    malformed=replace(saved.config,draft_generation=d.generation)
    drafts[d.workspace_id]=replace(d,files=(replace(f,content=encode_config(malformed)),))
    assert service.rows()[0].read_status=="WORKSPACE_CONTEXT_MISMATCH"
    with pytest.raises(ValueError):run(SkinPlanIntent("LOAD",target=service.rows()[0],confirmed=True))


def test_attach_config_to_existing_copy_draft_preserves_every_file_and_identity():
    from dd_viewer.backend.runtime.skin_plan_session import SkinPlanDraftSession
    from dd_viewer.shared.contracts.skin_plan_session import SkinPlanIntent
    from dd_viewer.shared.models.workspace import WorkspaceOrigin,WorkspaceFile
    inp=fixture()
    source=inp.report.sources[0].source
    origin=WorkspaceOrigin(source,inp.selected[0].files[0].ref)
    copied=WorkspaceFile(uuid4(),"heroes/alpha/alpha.info.darkest",b"existing draft bytes",origin)
    draft=WorkspaceDraft(uuid4(),None,None,4,(copied,))
    drafts={draft.workspace_id:draft}
    service=SkinPlanDraftSession(drafts,{},revision=lambda:9,clock=lambda:1,max_drafts=1,max_bytes=8*1024*1024,ttl=10)
    def run(intent):return service.execute(intent,scan=lambda *_:inp.report,cancelled=lambda:False)
    target=run(SkinPlanIntent("LIST")).workspace_targets[0]
    assert target.fingerprint==draft.fingerprint and target.original_copy_count==1
    p=run(SkinPlanIntent("PREVIEW_SAVE",target=target,pack_name="Attached",inputs=(inp,)))
    assert drafts[draft.workspace_id]==draft and p.config.workspace_id==draft.workspace_id
    saved=run(SkinPlanIntent("APPLY_SAVE",preview_id=p.preview_id,confirmed=True))
    after=drafts[draft.workspace_id]
    assert len(drafts)==1 and after.generation==5 and len(after.files)==2
    assert next(f for f in after.files if f.file_id==copied.file_id)==copied
    assert saved.selected.workspace_id==draft.workspace_id and not saved.workspace_targets
    assert run(SkinPlanIntent("LOAD",target=saved.selected,confirmed=True)).restored.draft is not None
    p=run(SkinPlanIntent("PREVIEW_SAVE",target=saved.selected,pack_name="Updated",inputs=(inp,)))
    saved=run(SkinPlanIntent("APPLY_SAVE",preview_id=p.preview_id,confirmed=True))
    assert next(f for f in drafts[draft.workspace_id].files if f.file_id==copied.file_id)==copied
    assert saved.selected.generation==6 and not saved.durable_saved and not saved.export_allowed
    with pytest.raises(ValueError):run(SkinPlanIntent("PREVIEW_SAVE",target=target,pack_name="Duplicate",inputs=(inp,)))


def test_attach_config_rejects_stale_open_and_reserved_namespace_targets():
    from dd_viewer.backend.runtime.skin_plan_session import SkinPlanDraftSession
    from dd_viewer.shared.contracts.skin_plan_session import SkinPlanIntent
    from dd_viewer.shared.models.workspace import WorkspaceOrigin,WorkspaceFile
    inp=fixture()
    origin=WorkspaceOrigin(inp.report.sources[0].source,inp.selected[0].files[0].ref)
    copied=WorkspaceFile(uuid4(),"existing.txt",b"copy",origin)
    draft=WorkspaceDraft(uuid4(),None,None,1,(copied,))
    drafts={draft.workspace_id:draft}
    editors={}
    service=SkinPlanDraftSession(drafts,editors,revision=lambda:9,clock=lambda:1,max_drafts=2,max_bytes=8*1024*1024,ttl=10)
    def run(intent):return service.execute(intent,scan=lambda *_:inp.report,cancelled=lambda:False)
    target=run(SkinPlanIntent("LIST")).workspace_targets[0]
    p=run(SkinPlanIntent("PREVIEW_SAVE",target=target,pack_name="Attach",inputs=(inp,)))
    changed=replace(draft,files=(replace(copied,content=b"changed"),))
    drafts[draft.workspace_id]=changed
    with pytest.raises(ValueError):run(SkinPlanIntent("APPLY_SAVE",preview_id=p.preview_id,confirmed=True))
    assert drafts[draft.workspace_id]==changed
    drafts[draft.workspace_id]=draft
    p=run(SkinPlanIntent("PREVIEW_SAVE",target=target,pack_name="Attach",inputs=(inp,)))
    editors[draft.workspace_id]=object()
    with pytest.raises(ValueError):run(SkinPlanIntent("APPLY_SAVE",preview_id=p.preview_id,confirmed=True))
    assert drafts[draft.workspace_id]==draft and not service.workspace_targets()
    editors.clear()
    drafts[draft.workspace_id]=replace(draft,files=(copied,WorkspaceFile(uuid4(),"Skin-Plans/foreign.json",b"foreign")))
    assert not service.workspace_targets()
    with pytest.raises(ValueError):run(SkinPlanIntent("PREVIEW_SAVE",target=target,pack_name="Attach",inputs=(inp,)))
