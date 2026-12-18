"""A06 reads bounded committed A04 inventories, not filesystem paths or game load order."""
from collections import defaultdict
import re
from uuid import uuid5,NAMESPACE_URL
from dd_viewer.shared.models.hero_skins import SkinScanResult,SkinSourceObservation,SkinCandidate,SkinResourceCandidate
from dd_viewer.shared.models.hero_images import observed_roster_default
from dd_viewer.shared.models.file_ref import ReadStatus

MAX_SOURCE_FILES=4096
MAX_TOTAL_FILES=16384
MAX_SOURCES=128
_SLOT=re.compile(r"(.+_)([A-Za-z])",re.ASCII)

def role(relative):
    suffix=relative.rsplit(".",1)[-1].lower()
    if suffix not in ("png","skel","atlas"):return "OTHER"
    if "fx" in relative.lower().split("/")[:-1]:return "FX_"+suffix.upper()
    return {"png":"PNG","skel":"SKEL","atlas":"ATLAS"}[suffix]

def inspect_skin_candidates(index,hero,scan_sources,ready_sources,revision,cancelled):
    ref=hero.ref
    key=ref.data_id
    if ref.entity_type!="hero_class" or ref.record_revision is None or len(hero.related_files)!=1 or "/" in key or "\\" in key:
        raise ValueError("exact hero required")
    info=hero.related_files[0]
    parent=info.path.rsplit("/",1)[0]
    marker="/heroes/"+key+"/"
    if not ("/"+parent+"/").endswith(marker) or info.source_id!=ref.source_id or info.source!=ref.source:
        raise ValueError("hero context mismatch")
    def check():
        if cancelled():raise InterruptedError()
    check()
    inventory,complete,current=index.hero_image_inventory(info)
    if current!=revision:raise ValueError("skin default revision changed")
    roster=re.compile(re.escape(parent+"/"+key+"_")+r"([A-Z])/"+re.escape(key+"_portrait_roster.png"))
    default=observed_roster_default(key,(m.group(1) for entry,_ in inventory if (m:=roster.fullmatch(entry.ref.path))),complete)
    result=[]
    budget=MAX_TOTAL_FILES
    for i,source in enumerate(sorted(scan_sources,key=lambda s:(s.source_type.value,str(s.source_id)))):
        check()
        if source.source_id not in ready_sources:
            result.append(SkinSourceObservation(source,"SOURCE_NOT_CURRENT",False,diagnostics=("SOURCE_NOT_READY",)))
            continue
        if i>=MAX_SOURCES or budget==0:
            result.append(SkinSourceObservation(source,"SCAN_BUDGET",False,diagnostics=("INVENTORY_LIMIT",)))
            continue
        files,complete,status,current=index.hero_skin_inventory(source,key,min(MAX_SOURCE_FILES,budget))
        if current!=revision:raise ValueError("skin inventory revision changed")
        budget-=len(files)
        groups=defaultdict(list)
        shared=[]
        diagnostics=[]
        for file in files:
            check()
            if (file.source_id!=source.source_id or file.source!=source.source_type or file.absolute_path is not None
                or file.fingerprint is None or file.read_status is not ReadStatus.PRESENT):
                diagnostics.append("INVALID_INVENTORY_REFERENCE")
                complete=False
                continue
            path="/"+file.path
            if path.count(marker)!=1:
                diagnostics.append("AMBIGUOUS_HERO_PATH")
                complete=False
                continue
            before,_,after=path.partition(marker)
            hero_folder=(before+marker).strip("/")
            pieces=after.split("/")
            if len(pieces)>=2 and _SLOT.fullmatch(pieces[0]):
                folder=hero_folder+"/"+pieces[0]
                groups[(hero_folder,folder)].append(SkinResourceCandidate(file,role("/".join(pieces[1:]))))
            elif role(after)!="OTHER":
                shared.append(SkinResourceCandidate(file,"SHARED_"+role(after)))
        rows=[]
        for (hero_folder,folder),resources in sorted(groups.items()):
            check()
            if all(r.role=="OTHER" for r in resources):continue
            leaf=folder.rsplit("/",1)[-1]
            match=_SLOT.fullmatch(leaf)
            portrait=next((r.ref for r in resources if r.ref.path==folder+"/"+key+"_portrait_roster.png"),None)
            association="EXACT_HERO_CONTEXT" if source.source_id==ref.source_id and hero_folder==parent else "HERO_ID_PATH_CANDIDATE"
            # Target record identity + source UUID + path; stable across revisions
            # within the current registered source identity, not portable storage.
            identity=uuid5(NAMESPACE_URL,f"dd-viewer:skin:{ref.record_id}:{source.source_id}:{folder}")
            rows.append(SkinCandidate(identity,ref,source,hero_folder,folder,match.group(2),match.group(1),
                association,tuple(resources),portrait,"PATH_OBSERVED" if portrait else "NOT_OBSERVED_IN_INVENTORY" if complete else "UNKNOWN",
                association=="EXACT_HERO_CONTEXT" and default is not None and leaf==default))
        if not complete and status=="COMMITTED_INVENTORY":status="PARTIAL_INVENTORY"
        result.append(SkinSourceObservation(source,status,complete,tuple(rows),tuple(shared),
            tuple(dict.fromkeys(diagnostics+["EFFECTIVE_MODFILES_SCOPE_UNVERIFIED","SLOT_POLICY_UNVERIFIED","BASELINE_COMPATIBILITY_UNVERIFIED"]))))
    check()
    coverage="NO_REGISTERED_SOURCES_IN_SCOPE" if not result else "COMMITTED_PATH_CANDIDATES_ONLY" if all(s.complete for s in result) else "PARTIAL_INVENTORY"
    return SkinScanResult(ref,revision,tuple(result),default,"SORTED_OBSERVED_ROSTER" if default else "UNKNOWN",coverage)
