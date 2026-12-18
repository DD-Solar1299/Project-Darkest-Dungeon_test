"""HS-16 synthetic and temporary-file read-only checks."""
from dataclasses import replace
import hashlib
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
        return SkinResourceCandidate(FileRef(root+"/"+path,source=src.source_type,source_id=src.source_id,exists=True,fingerprint=Fingerprint(hashlib.sha256(b"fixture").hexdigest())),role)
    c=SkinCandidate(uuid4(),hero,src,root,root+"/"+data_id+"_A","A",data_id+"_","EXACT_HERO_CONTEXT",
        (resource(data_id+"_A/body.png","PNG"),resource(data_id+"_A/fx/hit.png","FX_PNG")))
    report=SkinScanResult(hero,revision,(SkinSourceObservation(src,"COMMITTED_INVENTORY",True,(c,),
        (resource("anim/body.skel","SHARED_SKEL"),resource("fx/hit.png","SHARED_FX_PNG"))),),None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    state=FxSelection(discover_fx(report))
    state=set_fx_enabled(state,state.catalog.providers[0],True)
    return HeroPlanInput(report,(c,),start_manual(project_palette(report,(c,))),(),state,FxPriority(state.catalog))


from dd_viewer.shared.models.skin_integrity import IntegrityTarget,ResourceProbe,make_integrity_request,inspect_integrity
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.backend.validation.skin_integrity_probe import probe_skin_resource

def test_no_live_evidence_and_explicit_missing_required():
    inp=fixture()
    draft=project_hero_merge(inp)
    source=draft.sources[0]
    missing=IntegrityTarget(source,FileRef("heroes/alpha/required.skel",source=source.source_type,source_id=source.source_id),True)
    request=make_integrity_request(draft,required=(missing,))
    check=inspect_integrity(request)
    assert all(r.digest=="UNKNOWN" and r.existence=="UNKNOWN" for r in check.rows)
    assert "REQUIRED_SET_AUTHORITY_UNVERIFIED" in check.blockers and not check.export_allowed
    probe=ResourceProbe(request,missing,"MISSING_AT_PROBE")
    check=inspect_integrity(request,(probe,))
    assert "REQUIRED_FILE_MISSING" in check.blockers
    assert next(r for r in check.rows if r.target==missing).existence=="MISSING_AT_PROBE"
    with pytest.raises(ValueError):inspect_integrity(request,(probe,probe))
    with pytest.raises(ValueError):inspect_integrity(make_integrity_request(draft),(probe,))
    with pytest.raises(ValueError):make_integrity_request(draft,required=(missing,missing))

def test_read_probe_detects_actual_digest_change_and_preserves_bytes(tmp_path):
    request=make_integrity_request(project_hero_merge(fixture()))
    target=next(t for t in request.targets if t.file.path.endswith("/body.png"))
    root=tmp_path/"source"
    path=root.joinpath(*target.file.path.split("/"))
    path.parent.mkdir(parents=True)
    path.write_bytes(b"fixture")
    st=root.stat()
    scope=SourceScope(target.source,root,root_identity=(st.st_dev,st.st_ino))
    probe=probe_skin_resource(request,target,scope)
    result=inspect_integrity(request,(probe,))
    assert next(r for r in result.rows if r.target==target).digest=="MATCH_AT_PROBE"
    assert not result.staging_allowed and "PRE_OUTPUT_RECHECK_REQUIRED" in result.blockers
    path.write_bytes(b"changed")
    result=inspect_integrity(request,(probe_skin_resource(request,target,scope),))
    assert "ORIGINAL_DIGEST_CHANGED" in result.blockers
    assert path.read_bytes()==b"changed"
    path.unlink()
    assert probe_skin_resource(request,target,scope).status=="MISSING_AT_PROBE"
    assert probe_skin_resource(request,target,replace(scope,root_identity=None)).status=="SOURCE_UNAVAILABLE"
    assert probe_skin_resource(request,target,replace(scope,root_identity=(0,0))).status=="UNSAFE_OR_CHANGED"

def test_link_and_excluded_path_read_boundary(tmp_path):
    import os
    request=make_integrity_request(project_hero_merge(fixture()))
    target=next(t for t in request.targets if t.file.path.endswith("/body.png"))
    root=tmp_path/"source"
    path=root.joinpath(*target.file.path.split("/"))
    path.parent.mkdir(parents=True)
    outside=tmp_path/"original.png"
    outside.write_bytes(b"fixture")
    st=root.stat()
    scope=SourceScope(target.source,root,root_identity=(st.st_dev,st.st_ino))
    try:os.link(outside,path)
    except OSError:pytest.skip("temporary filesystem hard links unavailable")
    probe=probe_skin_resource(request,target,scope)
    assert probe.status=="UNSAFE_OR_CHANGED"
    assert "UNSAFE_OR_CHANGED" in inspect_integrity(request,(probe,)).blockers
    assert outside.read_bytes()==b"fixture"
    path.unlink()
    path.write_bytes(b"fixture")
    assert probe_skin_resource(request,target,replace(scope,exclusions=(target.file.path,))).status=="UNSAFE_OR_CHANGED"
    assert path.read_bytes()==b"fixture"

def test_forged_request_rejected_before_filesystem_probe(tmp_path,monkeypatch):
    from dd_viewer.backend.validation import skin_integrity_probe as adapter
    request=make_integrity_request(project_hero_merge(fixture()))
    source=request.draft.sources[0]
    injected=IntegrityTarget(source,FileRef("unrelated.png",source=source.source_type,source_id=source.source_id))
    forged=replace(request,targets=request.targets+(injected,))
    scope=SourceScope(source,tmp_path,root_identity=(0,0))
    def forbidden(*args,**kwargs):pytest.fail("invalid request reached filesystem")
    monkeypatch.setattr(adapter,"checked_path",forbidden)
    monkeypatch.setattr(adapter,"read_scope",forbidden)
    with pytest.raises(ValueError):adapter.probe_skin_resource(forged,injected,scope)
    with pytest.raises(ValueError):adapter.probe_skin_resource(request,injected,scope)

def test_same_size_mtime_change_and_missing_root(tmp_path):
    import os
    request=make_integrity_request(project_hero_merge(fixture()))
    target=next(t for t in request.targets if t.file.path.endswith("/body.png"))
    root=tmp_path/"source"
    path=root.joinpath(*target.file.path.split("/"))
    path.parent.mkdir(parents=True)
    path.write_bytes(b"fixture")
    st=root.stat()
    scope=SourceScope(target.source,root,root_identity=(st.st_dev,st.st_ino))
    initial=probe_skin_resource(request,target,scope)
    assert not inspect_integrity(request,(initial,)).baseline_invalidated
    old=path.stat()
    path.write_bytes(b"changed")
    os.utime(path,ns=(old.st_atime_ns,old.st_mtime_ns))
    assert path.stat().st_size==old.st_size
    assert path.stat().st_mtime_ns==old.st_mtime_ns
    result=inspect_integrity(request,(probe_skin_resource(request,target,scope),))
    assert result.baseline_invalidated and result.recheck_required
    assert "ORIGINAL_DIGEST_CHANGED" in result.blockers
    path.unlink()
    missing=inspect_integrity(request,(probe_skin_resource(request,target,scope),))
    assert missing.baseline_invalidated and "BASELINE_EXISTENCE_CHANGED" in missing.blockers
    assert not missing.export_allowed
    root.rename(tmp_path/"relocated")
    unavailable=probe_skin_resource(request,target,scope)
    assert unavailable.status=="SOURCE_UNAVAILABLE"
    assert "OBSERVED_FILE_MISSING" not in inspect_integrity(request,(unavailable,)).blockers

def test_previous_absence_now_present_invalidates_baseline(tmp_path):
    draft=project_hero_merge(fixture())
    source=draft.sources[0]
    target=IntegrityTarget(source,FileRef("required.skel",source=source.source_type,source_id=source.source_id,exists=False),True)
    request=make_integrity_request(draft,required=(target,))
    root=tmp_path/"source"
    root.mkdir()
    (root/"required.skel").write_bytes(b"new")
    st=root.stat()
    scope=SourceScope(source,root,root_identity=(st.st_dev,st.st_ino))
    check=inspect_integrity(request,(probe_skin_resource(request,target,scope),))
    assert check.baseline_invalidated and check.recheck_required
    assert "BASELINE_EXISTENCE_CHANGED" in check.blockers and "BASELINE_DIGEST_UNAVAILABLE" in check.blockers
    assert not check.merge_allowed and not check.export_allowed
