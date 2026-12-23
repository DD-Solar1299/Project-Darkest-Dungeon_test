"""I07 strict role selection and bounded exact PNG read. No renderer or writes."""
import hashlib,re,struct
from dataclasses import replace
from dd_viewer.backend.io_readonly import read_scope
from dd_viewer.backend.resources.metadata import png_size,atlas_pages,spine_header_version,inspect_set,ResourceStatus
from dd_viewer.shared.models.hero_images import HeroImage,HeroImages,MAX_IMAGE_BYTES,MAX_DIMENSION,MAX_PIXELS,observed_roster_default
from dd_viewer.shared.models.resource_metadata import MetadataStatus
from dd_viewer.shared.models.identity import RecordRef

def resolve(scope,record,inventory,*,complete,budget,roster_mode='metadata'):
    """Inventory rows supplied by trusted A04. Standing naming is a candidate
    convention (not an observed base asset); roster never serves as fallback.
    """
    ref=record.ref
    if not isinstance(ref,RecordRef) or ref.entity_type!="hero_class" or len(record.related_files)!=1:
        raise ValueError("exact class record required")
    info=record.related_files[0]
    key=ref.data_id
    parent=info.path.rsplit("/",1)[0]
    if (scope.ref.source_id,scope.ref.source_type)!=(ref.source_id,ref.source) or info.source_id!=ref.source_id:
        raise ValueError("image source mismatch")
    if not parent.endswith("/heroes/"+key) and parent!="heroes/"+key:
        raise ValueError("class path mismatch")
    rows={}
    for entry,observation in inventory:
        f=entry.ref
        if f.source_id!=ref.source_id or f.source!=ref.source or not f.path.startswith(parent+"/") or f.path in rows:
            raise ValueError("invalid resource inventory scope")
        rows[f.path]=(entry,observation)

    def image(role,path,*,palette=None,load=False):
        if path not in rows:
            return HeroImage(role,"MISSING" if complete else "UNKNOWN",reason="not in committed inventory",palette=palette)
        entry,obs=rows[path]
        file=entry.ref
        if obs is None or obs.ref!=file or obs.status is not MetadataStatus.READY or not complete:
            return HeroImage(role,"UNAVAILABLE",file,reason="metadata or source coverage incomplete",palette=palette)
        return exact_png(scope,file,obs,role=role,palette=palette,load=load,budget=budget,size_bytes=entry.size_bytes)

    standing=image("STANDING",parent+"/"+key+"_standing.png",load=roster_mode!="default")
    header=image("GUILD_HEADER",parent+"/"+key+"_guild_header.png",load=roster_mode!="default")
    pattern=re.compile(re.escape(parent+"/"+key+"_")+r"([A-Z])/"+re.escape(key+"_portrait_roster.png"))
    if roster_mode not in ("metadata","default","all"):
        raise ValueError("invalid roster mode")
    candidates=[(path,m.group(1)) for path in sorted(rows) if (m:=pattern.fullmatch(path))]
    # No approved explicit metadata/Workspace override reader yet.
    # Default is the first exact observed roster-folder candidate, not a game engine default.
    default=observed_roster_default(key,(palette for _,palette in candidates),complete)
    roster=tuple(image("ROSTER_PORTRAIT",path,palette=palette,
        load=roster_mode=="all" or (roster_mode=="default" and key+"_"+palette==default))
        for path,palette in candidates)
    return HeroImages(standing,header,roster,complete,default_skin_id=default,
        default_reason="SORTED_OBSERVED_ROSTER" if default else "UNKNOWN")


MAX_SHEET_BYTES=16*1024*1024
ROSTER_AS_STANDING="ROSTER_PORTRAIT"
STILL_POSE="IDLE_FIRST_FRAME"


def compose_standing(layers,*,cache=None):
    """Standing picture from the idle animation, else the first skin's roster portrait, else None.

    ``layers`` = (scope, hero folder, inventory) from the hero's own source to the base game. A file is
    taken from the first layer that has it: a mod that replaces only a skin sheet uses the game's skeleton.
    ``cache`` keeps finished pictures by the fingerprints of the files they were made from.
    """
    from dd_viewer.backend.resources.hero_pose import standing_png
    files={}
    for scope,folder,inventory in layers:
        for entry,obs in inventory:
            files.setdefault(entry.ref.path[len(folder)+1:],(scope,entry,obs))
    if not layers:return None
    key=layers[0][1].rsplit("/",1)[-1]
    letters={m.group(1):scope is layers[0][0] for name,(scope,_,_) in reversed(files.items())
        if (m:=re.fullmatch(re.escape(key)+r"_([A-Z])/.+",name))}
    letters=sorted(letters,key=lambda letter:(not letters[letter],letter))      # the hero's own skins first

    def read(name,limit):
        scope,entry,_=files[name]
        raw=read_scope(scope,entry.ref,max_bytes=limit)
        if entry.ref.fingerprint is None or hashlib.sha256(raw).hexdigest()!=entry.ref.fingerprint.digest:
            raise ValueError("fingerprint changed")
        return raw

    for pose in ("idle","combat"):
        stem="anim/"+key+".sprite."+pose
        for folder in (*(key+"_"+letter+"/" for letter in letters),""):
            sheet=folder+stem+".png"
            # The skeleton lies in the shared anim folder; some skins bring their own.
            own=[next((f+stem+suffix for f in dict.fromkeys((folder,"")) if f+stem+suffix in files),None) for suffix in (".skel",".atlas")]
            if sheet not in files or None in own:continue
            ref=files[sheet][1].ref
            token=tuple(files[name][1].ref.fingerprint and files[name][1].ref.fingerprint.digest for name in (*own,sheet))
            made=cache.get(token) if cache is not None and None not in token else None
            if made is None:
                try:
                    made=standing_png(read(own[0],4*1024*1024),read(own[1],2*1024*1024),
                        {sheet.rsplit("/",1)[-1]:read(sheet,MAX_SHEET_BYTES)},pose)
                except (ValueError,OSError):
                    made=()
                if cache is not None and None not in token:
                    cache[token]=made
                    while len(cache)>256:cache.pop(next(iter(cache)))
            if made:
                return HeroImage("STANDING","PNG_READY",ref,made[1],made[0],reason=STILL_POSE)
    for letter in letters:
        found=files.get(key+"_"+letter+"/"+key+"_portrait_roster.png")
        if found is None:continue
        image=exact_png(found[0],found[1].ref,found[2],role="STANDING",palette=letter,budget=[MAX_IMAGE_BYTES],size_bytes=found[1].size_bytes)
        if image.status=="PNG_READY":return replace(image,reason=ROSTER_AS_STANDING)
    return None


def exact_png(scope,file,obs,*,role,palette=None,load=True,budget,size_bytes=None):
    """Shared Viewer/Skin bounded PNG bytes and exact metadata verification."""
    if obs is None or obs.ref!=file or obs.status is not MetadataStatus.READY:
        return HeroImage(role,"UNAVAILABLE",file,reason="metadata unavailable",palette=palette)
    dims=obs.metadata.get("dimensions")
    if not isinstance(dims,tuple) or len(dims)!=2 or any(type(v) is not int or v<1 for v in dims):
        return HeroImage(role,"INVALID",file,reason="invalid PNG dimensions",palette=palette)
    if max(dims)>MAX_DIMENSION or dims[0]*dims[1]>MAX_PIXELS or (size_bytes is not None and size_bytes>MAX_IMAGE_BYTES):
        return HeroImage(role,"LIMIT",file,dims,reason="preview limit",palette=palette)
    if not load:return HeroImage(role,"METADATA_READY",file,dims,palette=palette)
    if budget[0]<=0 or (size_bytes is not None and size_bytes>budget[0]):
        return HeroImage(role,"LIMIT",file,dims,reason="page byte budget",palette=palette)
    try:
        raw=read_scope(scope,file,max_bytes=min(MAX_IMAGE_BYTES,budget[0]))
        if file.fingerprint is None or hashlib.sha256(raw).hexdigest()!=file.fingerprint.digest or (size_bytes is not None and len(raw)!=size_bytes):
            return HeroImage(role,"STALE",file,dims,reason="fingerprint changed",palette=palette)
        if png_size(raw)!=dims:return HeroImage(role,"STALE",file,dims,reason="PNG dimensions changed",palette=palette)
    except (ValueError,OSError):
        return HeroImage(role,"UNAVAILABLE",file,dims,reason="bounded read or PNG check failed",palette=palette)
    budget[0]-=len(raw)
    return HeroImage(role,"PNG_READY",file,dims,raw,palette=palette)


def preview_skin_asset(scope,candidate,file,obs):
    """Original candidate assets only. Atlas pages are observed declarations,
    not a resolved Spine set. No fallback outside exact candidate membership.
    """
    if candidate.source!=scope.ref or not any(r.ref==file for r in candidate.files):
        raise ValueError("skin resource membership required")
    if file.path.casefold().endswith(".png"):
        role="ROSTER_PORTRAIT" if file==candidate.portrait_ref else "RAW_TEXTURE"
        image=exact_png(scope,file,obs,role=role,palette=candidate.original_slot,budget=[MAX_IMAGE_BYTES])
        return image,(),image.status,image.reason
    if not file.path.casefold().endswith(".atlas") or obs is None or obs.ref!=file or obs.status is not MetadataStatus.READY:
        return None,(),"UNAVAILABLE","atlas metadata unavailable"
    try:
        raw=read_scope(scope,file,max_bytes=2*1024*1024)
        if file.fingerprint is None or hashlib.sha256(raw).hexdigest()!=file.fingerprint.digest:
            return None,(),"STALE","atlas fingerprint changed"
        pages=atlas_pages(raw)
        if len(pages)>128:return None,(),"LIMIT","atlas page limit"
        parent=file.path.rsplit("/",1)[0]
        observed={r.ref.path for r in candidate.files if r.role in ("PNG","FX_PNG")}
        rows=tuple((page.name,page.size,"EXACT_SIBLING_PATH_OBSERVED" if parent+"/"+page.name in observed else "NOT_IN_CANDIDATE_SIBLING_INVENTORY") for page in pages)
        return None,rows,"ATLAS_METADATA_READY","declared page dimensions only; no resolved or assembled texture"
    except (ValueError,OSError,UnicodeError):
        return None,(),"UNAVAILABLE","bounded atlas read or format check failed"


def inspect_skin_spine(scope,candidate,file,*,cancelled):
    """A12 static explicit candidate-local set; reuse I07, not a Spine decoder.
    Same-stem atlas and exact sibling pages only, no shared or cross-source binding.
    """
    from dd_viewer.shared.models.hero_skins import SkinSpineInspection,SkinTextureCheck
    if candidate.source!=scope.ref or not any(r.ref==file and r.role in ("SKEL","FX_SKEL") for r in candidate.files):
        raise ValueError("exact skeleton membership required")
    refs={r.ref.path:r.ref for r in candidate.files if r.ref.source_id==scope.ref.source_id
        and r.ref.source==scope.ref.source_type}
    version=None
    atlas_ref=None
    checks=[]
    budget=16*1024*1024
    def out(status,*notes):
        return SkinSpineInspection(file,version,atlas_ref,tuple(checks),status,tuple(notes))
    def read(ref,limit):
        nonlocal budget
        if cancelled():raise InterruptedError()
        if budget<=0:raise ValueError("set byte budget")
        raw=read_scope(scope,ref,max_bytes=min(limit,budget))
        if ref.fingerprint is None or hashlib.sha256(raw).hexdigest()!=ref.fingerprint.digest:
            raise StaleAsset("fingerprint changed")
        budget-=len(raw)
        return raw
    class StaleAsset(ValueError):pass
    try:
        skel=read(file,4*1024*1024)
        version=spine_header_version(skel)
        if version!="2.1.27":
            return out("UNSUPPORTED_VERSION","Header observed only; full decode and playback unverified")
        atlas_ref=refs.get(file.path[:-5]+".atlas") if file.path.endswith(".skel") else None
        if atlas_ref is None:return out("INCOMPLETE","Same-stem atlas not observed inside candidate; shared binding unverified")
        atlas=read(atlas_ref,2*1024*1024)
        pages=atlas_pages(atlas)
        if len(pages)>128:return out("LIMIT","Atlas page limit")
        parent=atlas_ref.path.rsplit("/",1)[0]
        pairs=[]
        missing=False
        for page in pages:
            if cancelled():raise InterruptedError()
            ref=refs.get(parent+"/"+page.name)
            checks.append(SkinTextureCheck(page.name,ref,page.size,status="SIBLING_OBSERVED" if ref else "NOT_OBSERVED"))
            if ref is None:missing=True
        if missing:return out("INCOMPLETE","Explicit sibling texture not observed; no fallback")
        for check in checks:pairs.append((check.file,read(check.file,4*1024*1024)))
        result=inspect_set(file,skel,atlas_ref,atlas,pairs)
        observations={o.page:o for o in result.texture_observations}
        checks=[SkinTextureCheck(check.page,check.file,check.declared_size,
            observations[check.page].actual_size,
            "SIZE_MATCH" if observations[check.page].size_matches else "SIZE_MISMATCH",
            tuple(sum(b.status==status for b in observations[check.page].region_bounds)
                for status in ("IN_BOUNDS","OUT_OF_BOUNDS","UNKNOWN")))
            if check.page in observations else check for check in checks]
        return out(result.status.value,*result.diagnostics)
    except InterruptedError:raise
    except StaleAsset:return out("STALE","Fingerprint changed; refresh source")
    except (ValueError,OSError,UnicodeError,struct.error):return out("UNAVAILABLE","Bounded resource read or metadata check rejected")
