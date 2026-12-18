"""I04 explicit JSON definitions only; no engine admission or precedence."""
from dd_viewer.shared.models.identity import RecordKey
from dd_viewer.shared.models.evidence import Evidence,EvidenceType
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.normalized import RecordCandidate,ReferenceClaim,NormalizationReport
from dd_viewer.shared.models.parsed import JsonObject
from dd_viewer.shared.models.inventory import FileKind

def project(value):
    if isinstance(value,JsonObject):return {"object_pairs":tuple((k,project(v)) for k,v in value.pairs)}
    if isinstance(value,tuple):return tuple(project(v) for v in value)
    return value

def normalize_modifiers(result):
    array,kind={FileKind.TRINKET:("entries","trinket"),FileKind.TRINKET_SET:("sets","trinket_set"),FileKind.QUIRK_LIBRARY:("quirks","quirk")}[result.kind]
    def obj(value):
        if not isinstance(value,JsonObject) or len({k for k,v in value.pairs})!=len(value.pairs):
            raise ValueError("object or unique keys required")
        return dict(value.pairs)
    def evidence(value,span):
        return Evidence(result.ref.source_id,result.ref,span,value,EvidenceType.DIRECT_ID,
            Verification.UNVERIFIED,result.parser_version,fingerprint=result.fingerprint)
    def strings(value):
        if not isinstance(value,tuple) or any(not isinstance(x,str) or not x.strip() for x in value):
            return None
        return value
    out=[]
    seen=set()
    try:
        rows=obj(result.structured).get(array)
        if not isinstance(rows,tuple):raise ValueError("missing explicit definition array")
        for i,row in enumerate(rows):
            values=obj(row)
            key=values.get("id")
            if not isinstance(key,str) or not key.strip() or key in seen:raise ValueError("missing or duplicate definition identity")
            seen.add(key)
            entity=kind
            if kind=="quirk":
                flag=values.get("is_disease")
                if type(flag) is not bool:raise ValueError("explicit boolean is_disease required")
                entity="disease" if flag else "quirk"
            span=f"{array}[{i}]"
            buff_ids=strings(values.get("buffs"))
            class_ids=strings(values.get("hero_class_requirements")) if kind=="trinket" else None
            incompatible=strings(values.get("incompatible_quirks")) if kind=="quirk" else None
            set_id=values.get("set_id") if kind=="trinket" else None
            if not isinstance(set_id,str):set_id=None
            claims=[]
            if buff_ids is not None:
                claims.extend(ReferenceClaim("buff",v,evidence(v,f"{span}.buffs[{j}]")) for j,v in enumerate(buff_ids))
            if set_id and set_id.strip():claims.append(ReferenceClaim("trinket_set",set_id,evidence(set_id,span+".set_id")))
            parsed={"definition":project(row),"buff_ids":buff_ids,"class_ids":class_ids,"incompatible_ids":incompatible,
                "set_id":set_id,"span":span,"is_positive":values.get("is_positive") if type(values.get("is_positive")) is bool else None}
            out.append(RecordCandidate(RecordKey(result.ref.source_id,entity,key,result.ref.path),result.ref,
                project(row),parsed,(evidence(key,span+".id"),),tuple(claims)))
    except (TypeError,ValueError) as exc:
        return NormalizationReport((),(str(exc),),False)
    return NormalizationReport(tuple(out),(),True)
