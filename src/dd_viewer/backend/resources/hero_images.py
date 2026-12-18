"""I07 strict role selection and bounded exact PNG read. No renderer or writes."""
import hashlib,re
from dd_viewer.backend.io_readonly import read_scope
from dd_viewer.backend.resources.metadata import png_size
from dd_viewer.shared.models.hero_images import HeroImage,HeroImages,MAX_IMAGE_BYTES,MAX_DIMENSION,MAX_PIXELS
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
        dims=obs.metadata.get("dimensions")
        if not isinstance(dims,tuple) or len(dims)!=2 or any(type(v) is not int or v<1 for v in dims):
            return HeroImage(role,"INVALID",file,reason="invalid PNG dimensions",palette=palette)
        if max(dims)>MAX_DIMENSION or dims[0]*dims[1]>MAX_PIXELS or entry.size_bytes>MAX_IMAGE_BYTES:
            return HeroImage(role,"LIMIT",file,dims,reason="preview limit",palette=palette)
        if not load:
            return HeroImage(role,"METADATA_READY",file,dims,palette=palette)
        if entry.size_bytes>budget[0]:
            return HeroImage(role,"LIMIT",file,dims,reason="page byte budget",palette=palette)
        try:
            raw=read_scope(scope,file,max_bytes=min(MAX_IMAGE_BYTES,budget[0]))
            if file.fingerprint is None or hashlib.sha256(raw).hexdigest()!=file.fingerprint.digest or len(raw)!=entry.size_bytes:
                return HeroImage(role,"STALE",file,dims,reason="fingerprint changed",palette=palette)
            if png_size(raw)!=dims:
                return HeroImage(role,"STALE",file,dims,reason="PNG dimensions changed",palette=palette)
        except (ValueError,OSError):
            return HeroImage(role,"UNAVAILABLE",file,dims,reason="bounded read or PNG check failed",palette=palette)
        budget[0]-=len(raw)
        return HeroImage(role,"PNG_READY",file,dims,raw,palette=palette)

    standing=image("STANDING",parent+"/"+key+"_standing.png",load=roster_mode!="default")
    header=image("GUILD_HEADER",parent+"/"+key+"_guild_header.png",load=roster_mode!="default")
    pattern=re.compile(re.escape(parent+"/"+key+"_")+r"([A-Z])/"+re.escape(key+"_portrait_roster.png"))
    if roster_mode not in ("metadata","default","all"):
        raise ValueError("invalid roster mode")
    candidates=[(path,m.group(1)) for path in sorted(rows) if (m:=pattern.fullmatch(path))]
    # No approved explicit metadata/Workspace override reader yet.
    # Default is the first exact observed roster-folder candidate, not a game engine default.
    default=key+"_"+candidates[0][1] if candidates and complete else None
    roster=tuple(image("ROSTER_PORTRAIT",path,palette=palette,
        load=roster_mode=="all" or (roster_mode=="default" and key+"_"+palette==default))
        for path,palette in candidates)
    return HeroImages(standing,header,roster,complete,default_skin_id=default,
        default_reason="SORTED_OBSERVED_ROSTER" if default else "UNKNOWN")
