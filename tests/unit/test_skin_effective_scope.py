"""Contract fixtures only; never native manifest or Spine acceptance."""
from dataclasses import replace
import pytest
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.skin_spine_comparison import compare_spine_inventory
from dd_viewer.shared.models.skin_effective_scope import (ManifestObservation,EffectiveScopeEvidence,
    StructureEvidence,assess_compatibility,CHECKS)
from uuid import uuid4
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RecordRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinResourceCandidate,SkinSourceObservation,SkinScanResult

def fixture():
    a=SourceRef(uuid4(),SourceType.BASE_GAME,uuid4(),1,SourceStatus.VALID)
    b=SourceRef(uuid4(),SourceType.STEAM_MOD,uuid4(),2,SourceStatus.VALID,"123")
    hero=RecordRef("hero_class",uuid4(),"alpha",a.source_type,a.source_id,record_revision=1)
    root="heroes/alpha"
    def res(src,path,role,digest):
        return SkinResourceCandidate(FileRef(root+"/"+path,source=src.source_type,source_id=src.source_id,exists=True,fingerprint=Fingerprint(digest*64)),role)
    def skin(src,association,files):
        return SkinCandidate(uuid4(),hero,src,root,root+"/alpha_A","A","alpha_",association,files)
    x=skin(a,"EXACT_HERO_CONTEXT",(res(a,"alpha_A/portrait.png","PNG","a"),res(a,"alpha_A/base.png","PNG","b")))
    y=skin(b,"HERO_ID_PATH_CANDIDATE",(res(b,"alpha_A/portrait.png","PNG","a"),res(b,"alpha_A/new.png","PNG","c")))
    left=SkinSourceObservation(a,"COMMITTED_INVENTORY",True,(x,),(res(a,"anim/body.skel","SHARED_SKEL","a"),res(a,"fx/hit.png","SHARED_FX_PNG","a")))
    right=SkinSourceObservation(b,"COMMITTED_INVENTORY",True,(y,),(res(b,"anim/body.skel","SHARED_SKEL","b"),res(b,"fx/hit.png","SHARED_FX_PNG","b")))
    report=SkinScanResult(hero,7,(left,right),None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    return report,x,y



def inputs():
    report,x,y=fixture()
    comparison=compare_spine_inventory(report,y)
    base=tuple(r for row in comparison.rows for r in row.baseline)
    resolved=tuple(r for row in comparison.rows for r in row.observed)
    manifest=ManifestObservation(y.source,FileRef("modfiles.txt",source=y.source.source_type,
        source_id=y.source.source_id,exists=True,fingerprint=Fingerprint("d"*64)),("synthetic declaration",),"VERIFIED_RULE_INPUT")
    scope=EffectiveScopeEvidence(comparison,base,resolved,tuple(r for r in base if r.ref.path.endswith("portrait.png")),
        (manifest,),("synthetic resolver rule evidence",),"VERIFIED")
    def structural(s,checks=None):return StructureEvidence(s,tuple((k,"PASS") for k in CHECKS) if checks is None else checks,("synthetic structure evidence",))
    return report,x,y,scope,structural

def test_effective_scope_requires_explicit_evidence_and_rejects_stale():
    report,x,y,s,structural=inputs()
    assert assess_compatibility(report,y).classification=="UNKNOWN"
    observed=replace(s,status="OBSERVED")
    assert assess_compatibility(report,y,scope=observed).scope_status=="OBSERVED"
    assert assess_compatibility(report,y,scope=replace(s,manifests=())).classification=="UNKNOWN"
    observed_manifest=replace(s,manifests=(replace(s.manifests[0],status="OBSERVED"),))
    assert "MANIFEST_RULE_OR_ABSENCE_UNVERIFIED" in assess_compatibility(report,y,scope=observed_manifest).reasons
    absent=replace(s,manifests=(ManifestObservation(y.source,None,status="VERIFIED_ABSENT"),))
    assert assess_compatibility(report,y,scope=absent,structure=structural(absent)).classification=="CUSTOM_SPINE"
    assert assess_compatibility(report,y,scope=s).structure_status=="UNVERIFIED"
    incomplete=structural(s,(("PARSER_VERSION","PASS"),))
    assert assess_compatibility(report,y,scope=s,structure=incomplete).classification=="UNKNOWN"
    with pytest.raises(ValueError):assess_compatibility(replace(report,index_revision=8),y,scope=s)
    with pytest.raises(ValueError):assess_compatibility(report,y,scope=replace(s,rule_evidence=()))
    with pytest.raises(ValueError):assess_compatibility(report,y,scope=replace(s,resolved_files=s.resolved_files+(s.resolved_files[0],)))
    with pytest.raises(ValueError):assess_compatibility(report,y,scope=replace(s,resolved_files=(replace(s.resolved_files[0],ref=replace(s.resolved_files[0].ref,fingerprint=Fingerprint("f"*64))),)))
    with pytest.raises(ValueError):assess_compatibility(report,y,scope=replace(s,manifests=(replace(s.manifests[0],source=x.source),)))
    with pytest.raises(ValueError):assess_compatibility(report,y,scope=s,structure=structural(replace(s,status="OBSERVED")))

def test_effective_classification_priority_inheritance_and_independent_gates():
    report,x,y,s,structural=inputs()
    def assess(scope,checks=None):return assess_compatibility(report,y,scope=scope,structure=structural(scope,checks))
    custom=assess(s)
    assert custom.classification=="CUSTOM_SPINE" and not custom.merge_allowed and not custom.export_allowed
    assert custom.runtime_status==custom.visual_correctness=="UNVERIFIED"
    # Explicit inherited baseline skeleton, not inferred from manifest absence.
    base_skel=next(r for r in s.baseline_files if r.role=="SHARED_SKEL")
    inherited=replace(s,resolved_files=tuple(base_skel if r.role=="SHARED_SKEL" else r for r in s.resolved_files))
    assert assess(inherited).classification=="SAFE_CUSTOM_FX"
    fail=tuple((k,"FAIL" if k=="RESOURCE_REFERENCES" else "PASS") for k in CHECKS)
    assert assess(inherited,fail).classification=="WARNING"
    assert assess(s,fail).classification=="CUSTOM_SPINE"
    safe=replace(s,resolved_files=s.baseline_files)
    assert assess(safe).classification=="SAFE" and not assess(safe).merge_allowed
    missing=replace(safe,resolved_files=tuple(r for r in safe.resolved_files if r not in safe.required_files))
    result=assess(missing)
    assert result.classification=="WARNING" and result.missing_required==safe.required_files
    assert "REQUIRED_RESOURCE_MISSING" in result.reasons
