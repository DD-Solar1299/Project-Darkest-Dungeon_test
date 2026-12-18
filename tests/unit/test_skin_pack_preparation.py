"""HS-19 synthetic pack preparation only; no actual build."""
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


from dd_viewer.shared.models.skin_pack_preparation import inspect_pack_name,prepare_pack,HeroBuildEvidence
from dd_viewer.shared.models.skin_config import capture_skin_config
from dd_viewer.shared.models.workspace import WorkspaceDraft
from dd_viewer.shared.models.skin_integrity import make_integrity_request,ResourceProbe
from dd_viewer.shared.models.skin_merge_destinations import DestinationRule,ExplicitDestination

def test_pack_name_and_blocked_preparation():
    for name in ("","   ","../escape","A/B","CON","a.","a\\b"," a","x"*257,"x\x00"):
        assert inspect_pack_name(name).status=="INVALID"
    assert inspect_pack_name("나의 스킨 팩").status=="LOCAL_NAME_CHECK_ONLY"
    inp=fixture()
    pack=prepare_pack("My pack",(inp,))
    assert len(pack.heroes)==1 and pack.heroes[0].draft.review.selected==inp.selected
    assert pack.claims and all(c.observation.path is None for c in pack.claims)
    assert pack.sources and pack.sources[0].dependency_status=="BASE_GAME_SOURCE_ONLY"
    assert pack.reference_formats==("project.xml","modfiles.txt","manifest.json","build_log.txt")
    assert "WORKSPACE_CONFIGURATION_UNBOUND" in pack.blockers
    assert not pack.staging_allowed and not pack.export_allowed
    assert prepare_pack("",(inp,)).name.status=="INVALID"

def test_workspace_binding_and_nonbase_provenance_not_dependency():
    src=SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),1,SourceStatus.VALID,"mod")
    inp=fixture(source=src)
    workspace=WorkspaceDraft(uuid4(),None,None,0,())
    config=capture_skin_config(workspace.workspace_id,uuid4(),None,0,"Pack",(inp,))
    pack=prepare_pack("Pack",(inp,),config=config,workspace=workspace)
    assert pack.config==config and pack.workspace==workspace
    assert pack.sources[0].source==src and pack.sources[0].dependency_status=="REQUIRED_DEPENDENCY_UNVERIFIED"
    assert "REQUIRED_MOD_DEPENDENCIES_UNVERIFIED" in pack.blockers and not pack.staging_allowed
    with pytest.raises(ValueError):prepare_pack("Changed",(inp,),config=config,workspace=workspace)
    with pytest.raises(ValueError):prepare_pack("Pack",(inp,),config=config,workspace=replace(workspace,generation=1))
    with pytest.raises(ValueError):prepare_pack("Pack",(inp,),config=config)

def test_cross_hero_hypothetical_overlap_and_stale_evidence():
    def setup(name):
        inp=fixture(name)
        c=inp.selected[0]
        policy=SlotPolicy(inp.report.hero_ref,9,("A","B"),(),(),"pack_",("A","B"),("synthetic",),"VERIFIED")
        manual=start_manual(project_palette(inp.report,inp.selected,policy=policy),(SlotIntent(c,9,"B"),),full_scope=True)
        inp=replace(inp,manual=manual)
        draft=project_hero_merge(inp)
        rule=DestinationRule(draft,"heroes/output","pack_",("synthetic",),True)
        shared=next(o for o in draft.observations if o.scope=="SHARED_OBSERVATION")
        fx=next(o for o in draft.observations if o.scope=="SHARED_FX_OBSERVATION")
        maps=(ExplicitDestination(shared.source,shared.resource,"heroes/output/anim/body.skel"),
            ExplicitDestination(fx.source,fx.resource,"heroes/output/fx/hit.png"))
        return inp,HeroBuildEvidence(make_integrity_request(draft,rule=rule,mappings=maps))
    a,ae=setup("alpha")
    b,be=setup("beta")
    pack=prepare_pack("Pack",(a,b),evidence=(ae,be))
    assert pack==prepare_pack("Pack",(b,a),evidence=(be,ae))
    assert any(c.path=="heroes/output/pack_b/body.png" for c in pack.cross_hero_conflicts)
    assert "CROSS_HERO_DESTINATION_OVERLAP" in pack.blockers and not pack.staging_allowed
    with pytest.raises(ValueError):prepare_pack("Pack",(a,),evidence=(ae,be))
    with pytest.raises(ValueError):prepare_pack("Pack",(a,),evidence=(ae,ae))

def test_integrity_error_keeps_build_blocked_and_exclusion_not_copy():
    inp=fixture()
    draft=project_hero_merge(inp)
    request=make_integrity_request(draft)
    target=next(t for t in request.targets if t.file.path.endswith("/body.png"))
    probe=ResourceProbe(request,target,"READ_CHECKED",Fingerprint("b"*64))
    result=prepare_pack("Pack",(inp,),evidence=(HeroBuildEvidence(request,(probe,)),))
    assert result.heroes[0].integrity.baseline_invalidated
    assert any("ORIGINAL_DIGEST_CHANGED" in b for b in result.blockers)
    assert not result.staging_allowed
    excluded=replace(inp,intents=(request_exclusion(inp.report,inp.selected,inp.selected[0]),))
    result=prepare_pack("Pack",(excluded,))
    assert result.heroes[0].draft.review.considered==()
    assert all(c.observation.scope=="FX" for c in result.claims)
    assert not result.export_allowed

from dd_viewer.shared.models.skin_pack_file_plan import FileDecision,MetadataFormatProposal,review_file_plan,review_metadata_generation

def mapped_pack():
    inp=fixture()
    c=inp.selected[0]
    policy=SlotPolicy(inp.report.hero_ref,9,("A","B"),(),(),"alpha_",("A","B"),("synthetic",),"VERIFIED")
    manual=start_manual(project_palette(inp.report,inp.selected,policy=policy),(SlotIntent(c,9,"B"),),full_scope=True)
    inp=replace(inp,manual=manual)
    draft=project_hero_merge(inp)
    rule=DestinationRule(draft,"heroes/alpha","alpha_",("synthetic",),True)
    request=make_integrity_request(draft,rule=rule)
    return prepare_pack("Pack",(inp,),evidence=(HeroBuildEvidence(request),))

def test_file_plan_explicit_copy_and_omission_never_execute():
    pack=mapped_pack()
    review=review_file_plan(pack)
    assert all(r.decision=="UNDECIDED" and r.origin is None for r in review.rows)
    c=next(c for c in pack.claims if c.observation.scope=="SLOT")
    other=next(x for x in pack.claims if x!=c)
    decisions=(FileDecision(c,"COPY_UNCHANGED","Synthetic explicit choice"),FileDecision(other,"OMIT","Review only"))
    review=review_file_plan(pack,decisions)
    copied=next(r for r in review.rows if r.decision=="COPY_UNCHANGED")
    assert copied.origin.file_ref==c.observation.resource.ref and copied.expected_digest==Fingerprint("a"*64)
    assert copied.status=="COPY_REQUEST_REQUIRES_VALIDATION"
    assert "OMISSION_REVIEW_REQUIRED" in review.blockers and not review.execution_allowed
    assert review==review_file_plan(pack,tuple(reversed(decisions)))
    with pytest.raises(ValueError):review_file_plan(pack,(decisions[0],decisions[0]))
    with pytest.raises(ValueError):review_file_plan(replace(pack,blockers=()),decisions)

def test_unmapped_claim_and_required_coverage_are_not_copy_operations():
    inp=fixture()
    draft=project_hero_merge(inp)
    from dd_viewer.shared.models.skin_integrity import IntegrityTarget
    source=draft.sources[0]
    missing=IntegrityTarget(source,FileRef("heroes/alpha/required.skel",source=source.source_type,source_id=source.source_id),True)
    request=make_integrity_request(draft,required=(missing,))
    pack=prepare_pack("Pack",(inp,),evidence=(HeroBuildEvidence(request),))
    review=review_file_plan(pack)
    assert review.required_coverage[0].status=="REQUIRED_TARGET_NOT_MAPPED"
    assert "NO_COPY_REQUESTS" in review.blockers
    with pytest.raises(ValueError):review_file_plan(pack,(FileDecision(pack.claims[0],"COPY_UNCHANGED","invalid unmapped"),))
    with pytest.raises(ValueError):review_file_plan(prepare_pack("Other",(fixture(),)),(FileDecision(pack.claims[0],"OMIT","stale"),))

def test_metadata_generation_contract_is_not_schema_approval_or_output():
    pack=mapped_pack()
    plan=review_file_plan(pack)
    metadata=review_metadata_generation(plan)
    assert len(metadata.requirements)==4 and all(r.status=="FORMAT_RULES_UNAVAILABLE" for r in metadata.requirements)
    fmt=MetadataFormatProposal("project.xml","synthetic-v0",("illustrative-field",),("synthetic only",))
    metadata=review_metadata_generation(plan,(fmt,))
    assert metadata.requirements[0].status=="SUPPLIED_FORMAT_UNVERIFIED"
    assert metadata.requirements[0].supplied_format==fmt
    assert not metadata.generation_allowed and not metadata.staging_allowed and not metadata.export_allowed
    assert "METADATA_BYTES_NOT_GENERATED" in metadata.blockers
    with pytest.raises(ValueError):review_metadata_generation(plan,(fmt,fmt))
    with pytest.raises(ValueError):review_metadata_generation(plan,(replace(fmt,filename="../project.xml"),))
    with pytest.raises(ValueError):review_metadata_generation(replace(plan,blockers=()),(fmt,))

import json
from dd_viewer.shared.models.skin_config import encode_config,decode_config
from dd_viewer.shared.models.skin_pack_artifacts import prepare_artifact_preview,require_artifact_preview

def test_unbound_manifest_and_review_log_never_claim_execution():
    pack=mapped_pack()
    claim=next(c for c in pack.claims if c.observation.scope=="SLOT")
    plan=review_file_plan(pack,(FileDecision(claim,"COPY_UNCHANGED","Private review reason"),))
    preview=prepare_artifact_preview(review_metadata_generation(plan))
    assert preview.manifest_preview is None and "MANIFEST_CONFIGURATION_UNBOUND" in preview.blockers
    lines=[json.loads(line) for line in preview.log_preview.splitlines()]
    assert lines[0]["kind"]=="SKIN_PACK_REVIEW_LOG"
    requests=[r for r in lines[1:] if r["kind"]=="FILE_REQUEST"]
    assert len(requests)==len(plan.rows)
    assert any(r["decision"]=="COPY_UNCHANGED" and r["execution_status"]=="NOT_RUN" for r in requests)
    assert all(r["execution_status"]=="NOT_RUN" for r in requests)
    assert lines[-1]["staging"]==lines[-1]["export"]==lines[-1]["game_recognition"]=="NOT_RUN"
    assert b"Private review reason" not in preview.log_preview
    assert not preview.materialized and not preview.staging_allowed and not preview.export_allowed
    require_artifact_preview(preview)

def test_bound_manifest_embeds_existing_configuration_and_matches_log():
    inp=fixture()
    workspace=WorkspaceDraft(uuid4(),None,None,0,())
    config=capture_skin_config(workspace.workspace_id,uuid4(),None,0,"Pack",(inp,))
    pack=prepare_pack("Pack",(inp,),config=config,workspace=workspace)
    metadata=review_metadata_generation(review_file_plan(pack))
    preview=prepare_artifact_preview(metadata)
    assert preview==prepare_artifact_preview(metadata)
    obj=json.loads(preview.manifest_preview)
    canonical=json.dumps(obj["configuration"],ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    assert canonical==encode_config(config) and decode_config(canonical).config==config
    assert obj["context"]["workspace_draft_sha256"]==workspace.fingerprint.digest
    assert obj["context"]["plan_id"]==str(config.plan_id)
    assert obj["materialization"]==obj["actual_application"]=="NOT_RUN"
    last=json.loads(preview.log_preview.splitlines()[-1])
    assert last["manifest_preview_sha256"]==preview.manifest_fingerprint.digest
    assert "ARTIFACT_SCHEMA_AUTHORITY_UNVERIFIED" in preview.blockers
    with pytest.raises(ValueError):require_artifact_preview(replace(preview,manifest_preview=b"tampered"))
    with pytest.raises(ValueError):prepare_artifact_preview(replace(metadata,blockers=()))

def test_changed_probe_evidence_is_logged_not_a_success():
    inp=fixture()
    req=make_integrity_request(project_hero_merge(inp))
    target=req.targets[0]
    probe=ResourceProbe(req,target,"READ_CHECKED",Fingerprint("b"*64))
    pack=prepare_pack("Pack",(inp,),evidence=(HeroBuildEvidence(req,(probe,)),))
    preview=prepare_artifact_preview(review_metadata_generation(review_file_plan(pack)))
    lines=[json.loads(line) for line in preview.log_preview.splitlines()]
    assert any(r.get("code")=="ORIGINAL_DIGEST_CHANGED" and r["severity"]=="ERROR" for r in lines)
    assert any(r.get("observed_sha256")=="b"*64 for r in lines)
    assert lines[-1]["commit"]=="NOT_RUN" and not preview.export_allowed

def test_artifact_size_limit_does_not_return_truncated_documents(monkeypatch):
    from dd_viewer.shared.models import skin_pack_artifacts as artifacts
    inp=fixture()
    workspace=WorkspaceDraft(uuid4(),None,None,0,())
    config=capture_skin_config(workspace.workspace_id,uuid4(),None,0,"Pack",(inp,))
    metadata=review_metadata_generation(review_file_plan(prepare_pack("Pack",(inp,),config=config,workspace=workspace)))
    monkeypatch.setattr(artifacts,"MAX_PREVIEW_BYTES",32)
    preview=artifacts.prepare_artifact_preview(metadata)
    assert preview.manifest_preview is None and preview.log_preview is None
    assert preview.manifest_fingerprint is None and preview.log_fingerprint is None
    assert "MANIFEST_PREVIEW_SIZE_LIMIT" in preview.blockers and "LOG_PREVIEW_SIZE_LIMIT" in preview.blockers

from dd_viewer.shared.models.skin_pack_staging import review_staging, review_staged_copies
from dd_viewer.shared.models.workspace import WorkspaceFile


def bound_staging_preview():
    pack=mapped_pack()
    inputs=tuple(h.inputs for h in pack.draft.heroes)
    workspace=WorkspaceDraft(uuid4(),None,None,0,())
    config=capture_skin_config(workspace.workspace_id,uuid4(),None,0,"Pack",inputs)
    pack=prepare_pack("Pack",inputs,config=config,workspace=workspace,evidence=pack.evidence)
    claim=next(c for c in pack.claims if c.observation.scope=="SLOT")
    plan=review_file_plan(pack,(FileDecision(claim,"COPY_UNCHANGED","Synthetic copy"),))
    return prepare_artifact_preview(review_metadata_generation(plan)),workspace


def test_staging_review_binds_exact_context_and_never_authorizes_effect():
    preview,workspace=bound_staging_preview()
    rev=preview.metadata.file_plan.preparation.draft.index_revision
    review=review_staging(preview,workspace,rev)
    assert review.review_fingerprint is not None and len(review.expected_copies)==1
    assert review==review_staging(preview,workspace,rev)
    assert not review.staging_allowed and not review.commit_allowed and not review.export_allowed
    assert review.execution_status=="NOT_RUN"
    assert "STAGING_A01_WRITE_GATE" in review.blockers
    assert review_staging(preview,replace(workspace,generation=1),rev).review_fingerprint is None
    assert review_staging(preview,workspace,rev+1).review_fingerprint is None
    with pytest.raises(ValueError):
        review_staging(replace(preview,log_preview=b"tampered"),workspace,rev)


def test_staged_copy_review_detects_missing_unexpected_and_changed_bytes():
    preview,workspace=bound_staging_preview()
    rev=preview.metadata.file_plan.preparation.draft.index_revision
    review=review_staging(preview,workspace,rev)
    expected=review.expected_copies[0]
    empty=review_staged_copies(review,(),current_workspace=workspace,current_index_revision=rev)
    assert empty.missing==(expected.path,) and not empty.commit_allowed
    changed=WorkspaceFile(uuid4(),expected.path,b"changed",expected.origin)
    extra=WorkspaceFile(uuid4(),"extra.png",b"extra")
    result=review_staged_copies(review,(changed,extra),current_workspace=workspace,current_index_revision=rev)
    assert result.mismatched==(expected.path,) and result.unexpected==("extra.png",)
    assert result.execution_status=="NOT_RUN" and not result.commit_allowed
    with pytest.raises(ValueError):
        review_staged_copies(review,(changed,replace(changed,file_id=uuid4())),current_workspace=workspace,current_index_revision=rev)


def test_staging_rejects_stale_and_tampered_reviews():
    preview,workspace=bound_staging_preview()
    rev=preview.metadata.file_plan.preparation.draft.index_revision
    review=review_staging(preview,workspace,rev)
    with pytest.raises(ValueError):
        review_staged_copies(review,(),current_workspace=replace(workspace,generation=1),current_index_revision=rev)
    with pytest.raises(ValueError):
        review_staged_copies(replace(review,blockers=()),(),current_workspace=workspace,current_index_revision=rev)
    with pytest.raises(ValueError):
        review_staged_copies(review,(),current_workspace=workspace,current_index_revision=rev+1)

from dd_viewer.shared.models.skin_pack_comparison import (
    PriorPackFile, PriorPackInventory, compare_prior_pack,
)


def prior_comparison_fixture():
    preview, workspace = bound_staging_preview()
    rev = preview.metadata.file_plan.preparation.draft.index_revision
    review = review_staging(preview, workspace, rev)
    config = preview.metadata.file_plan.preparation.config
    prior = PriorPackInventory(uuid4(), workspace.workspace_id, config.plan_id, ())
    return review, workspace, rev, prior


def test_prior_comparison_missing_is_not_empty_and_never_removes():
    review, workspace, rev, prior = prior_comparison_fixture()
    def compare(p):
        return compare_prior_pack(review, p, expected_prior_fingerprint=p.fingerprint if p else None,
            current_workspace=workspace, current_index_revision=rev)
    unavailable = compare(None)
    assert unavailable.status == "UNAVAILABLE" and not unavailable.differences
    assert compare(prior).differences[0].content_status == "REQUEST_ONLY_NOT_OBSERVED"
    result = compare(replace(prior, files=(PriorPackFile("old.png", Fingerprint("b"*64)),)))
    assert {row.content_status for row in result.differences} == {
        "REQUEST_ONLY_NOT_OBSERVED", "PRIOR_ONLY_NOT_IN_REQUEST_SET"}
    assert not result.replacement_allowed and not result.export_allowed
    assert "PRIOR_PACK_COMPLETENESS_UNVERIFIED" in result.blockers


def test_prior_comparison_content_and_origin_independent():
    review, workspace, rev, prior = prior_comparison_fixture()
    expected = review.expected_copies[0]
    def compare(file):
        p = replace(prior, files=(file,))
        return compare_prior_pack(review, p, expected_prior_fingerprint=p.fingerprint,
            current_workspace=workspace, current_index_revision=rev).differences[0]
    same = PriorPackFile(expected.path, expected.fingerprint, expected.origin)
    row = compare(same)
    assert row.content_status == "SAME_CONTENT" and row.origin_status == "SAME_ORIGIN"
    row = compare(replace(same, fingerprint=Fingerprint("b"*64), origin=None))
    assert row.content_status == "CONTENT_CHANGE_CANDIDATE" and row.origin_status == "ORIGIN_UNKNOWN"
    row = compare(replace(same, fingerprint=None))
    assert row.content_status == "CONTENT_UNKNOWN" and row.origin_status == "SAME_ORIGIN"
    source = expected.origin.source_ref
    different = replace(expected.origin, source_ref=replace(source, source_revision=source.source_revision+1))
    row = compare(replace(same, origin=different))
    assert row.content_status == "SAME_CONTENT" and row.origin_status == "ORIGIN_CHANGE_CANDIDATE"


def test_prior_comparison_case_and_directory_conflicts():
    review, workspace, rev, prior = prior_comparison_fixture()
    expected = review.expected_copies[0]
    def compare(path):
        p = replace(prior, files=(PriorPackFile(path, expected.fingerprint),))
        return compare_prior_pack(review, p, expected_prior_fingerprint=p.fingerprint,
            current_workspace=workspace, current_index_revision=rev)
    alias = compare(expected.path.upper())
    assert alias.differences[0].content_status == "CASE_PATH_DIFFERENCE"
    assert alias.path_conflicts and "PRIOR_REQUEST_PATH_CONFLICT" in alias.blockers
    assert compare(expected.path.rsplit("/",1)[0]).path_conflicts
    with pytest.raises(ValueError):
        replace(prior, files=(PriorPackFile("A/file.png", None), PriorPackFile("a/other.png", None)))
    with pytest.raises(ValueError):
        PriorPackFile("../escape", None)


def test_prior_comparison_rejects_changed_inventory_context_and_scope():
    review, workspace, rev, prior = prior_comparison_fixture()
    def compare(p, *, current=workspace, expected=prior.fingerprint):
        return compare_prior_pack(review, p, expected_prior_fingerprint=expected,
            current_workspace=current, current_index_revision=rev)
    with pytest.raises(ValueError):
        compare(replace(prior, files=(PriorPackFile("different.png", None),)))
    unrelated = replace(prior, plan_id=uuid4())
    with pytest.raises(ValueError):
        compare(unrelated, expected=unrelated.fingerprint)
    with pytest.raises(ValueError):
        compare(prior, current=replace(workspace, generation=1))
    with pytest.raises(ValueError):
        compare_prior_pack(replace(review, blockers=()), prior,
            expected_prior_fingerprint=prior.fingerprint,
            current_workspace=workspace, current_index_revision=rev)


def test_pack_audit_conflicted_required_copy_excluded_from_staging():
    # Reuse the known cross-hero collision pattern with a required slot target
    # on both heroes, neither allowed to count as eligible coverage.
    from dd_viewer.shared.models.skin_integrity import IntegrityTarget
    def setup(name):
        inp=fixture(name)
        candidate=inp.selected[0]
        policy=SlotPolicy(inp.report.hero_ref,9,("A","B"),(),(),"pack_",("A","B"),("synthetic",),"VERIFIED")
        manual=start_manual(project_palette(inp.report,inp.selected,policy=policy),(SlotIntent(candidate,9,"B"),),full_scope=True)
        inp=replace(inp,manual=manual)
        draft=project_hero_merge(inp)
        rule=DestinationRule(draft,"heroes/output","pack_",("synthetic",),True)
        slot=next(o for o in draft.observations if o.scope=="SLOT" and o.resource.ref.path.endswith("/body.png"))
        req=make_integrity_request(draft,rule=rule,required=(IntegrityTarget(slot.source,slot.resource.ref,True),))
        return inp,HeroBuildEvidence(req)
    a,ae=setup("alpha")
    b,be=setup("beta")
    workspace=WorkspaceDraft(uuid4(),None,None,0,())
    config=capture_skin_config(workspace.workspace_id,uuid4(),None,0,"Pack",(a,b))
    pack=prepare_pack("Pack",(a,b),workspace=workspace,config=config,evidence=(ae,be))
    claims=tuple(c for c in pack.claims if c.observation.scope=="SLOT" and c.observation.resource.ref.path.endswith("/body.png"))
    assert len(claims)==2
    plan=review_file_plan(pack,tuple(FileDecision(c,"COPY_UNCHANGED","Synthetic collision") for c in claims))
    assert all(r.status=="REQUIRED_COPY_DESTINATION_CONFLICT" for r in plan.required_coverage)
    assert len(plan.required_coverage)==2
    assert all(r.status=="COPY_DESTINATION_CONFLICT" for r in plan.rows if r.decision=="COPY_UNCHANGED")
    preview=prepare_artifact_preview(review_metadata_generation(plan))
    review=review_staging(preview,workspace,9)
    assert not review.expected_copies and not review.staging_allowed
    log=[json.loads(line) for line in preview.log_preview.splitlines()]
    assert any(r.get("kind")=="CROSS_HERO_COLLISION" and len(r["claims"])==2 for r in log)
    assert all(r["status"]=="REQUIRED_COPY_DESTINATION_CONFLICT" for r in log if r.get("kind")=="REQUIRED_COVERAGE")
    assert not preview.materialized


def test_pack_audit_log_records_name_validation_without_raw_invalid_name():
    inp=fixture()
    pack=prepare_pack("../private-invalid-name",(inp,))
    preview=prepare_artifact_preview(review_metadata_generation(review_file_plan(pack)))
    events=[json.loads(line) for line in preview.log_preview.splitlines()]
    prep=next(r for r in events if r.get("kind")=="PREPARATION")
    assert prep["pack_name_status"]=="INVALID"
    assert "PACK_NAME_UNSAFE_COMPONENT" in prep["pack_name_issues"]
    assert b"private-invalid-name" not in preview.log_preview
    assert events[-1]["staging"]=="NOT_RUN" and not preview.staging_allowed


def test_pack_session_explicit_independent_capture_and_revision_invalidation():
    from dd_viewer.frontend.app.skin_pack_session import PackSession
    session=PackSession()
    a=fixture("alpha")
    b=fixture("beta",source=a.report.sources[0].source)
    session.capture(a)
    session.capture(b)
    assert session.inputs==(a,b)
    session.capture(a)
    assert len(session.inputs)==2
    assert session.accept_report(b.report)
    session.remove(b.report.hero_ref.record_id)
    assert session.inputs==(a,)
    assert not session.accept_revision(a.report.index_revision+1)
    assert not session.inputs


def test_pack_session_rejects_changed_source_and_same_hero_observation():
    from dd_viewer.frontend.app.skin_pack_session import PackSession
    session=PackSession()
    a=fixture("alpha")
    session.capture(a)
    changed=fixture("beta",source=replace(a.report.sources[0].source,source_revision=2))
    assert not session.accept_report(changed.report)
    assert not session.inputs
    session.capture(a)
    assert not session.accept_report(replace(a.report,default_reason="changed"))
    assert not session.inputs
