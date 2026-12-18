"""I04 documented/community-evidenced subset; exact declared references only."""
from dd_viewer.shared.models.identity import RecordKey
from dd_viewer.shared.models.evidence import Evidence,EvidenceType
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.normalized import RecordCandidate,ReferenceClaim,NormalizationReport
from dd_viewer.shared.models.parsed import JsonObject
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.backend.normalization.build_modifiers import project

def normalize_content(result):
    party=result.kind is FileKind.PARTY_LIBRARY
    array,kind=("party_names","party_definition") if party else ("events","town_event")
    def obj(value):
        if not isinstance(value,JsonObject) or len({k for k,v in value.pairs})!=len(value.pairs):
            raise ValueError("unique JSON object required")
        return dict(value.pairs)
    def ev(value,span):
        return Evidence(result.ref.source_id,result.ref,span,value,EvidenceType.DIRECT_ID,
            Verification.UNVERIFIED,result.parser_version,fingerprint=result.fingerprint)
    def identity(v):return isinstance(v,str) and bool(v.strip()) and v==v.strip()
    out=[]
    seen=set()
    try:
        rows=obj(result.structured).get(array)
        if not isinstance(rows,tuple):raise ValueError("definition array unsupported")
        for i,row in enumerate(rows):
            fields=obj(row)
            key=fields.get("id")
            if not identity(key) or key in seen:raise ValueError("missing or duplicate identity")
            seen.add(key)
            span=f"{array}[{i}]"
            claims=[]
            members=()
            recruit=[]
            coverage="DECLARED_SUBSET_ONLY"
            if party:
                members=fields.get("required_hero_class")
                if not isinstance(members,tuple) or not all(identity(v) for v in members):
                    raise ValueError("unsupported party member array")
                for j,member in enumerate(members):
                    claims.append(ReferenceClaim("hero_class",member,ev(member,f"{span}.required_hero_class[{j}]")))
            else:
                data=fields.get("data")
                if not isinstance(data,tuple):raise ValueError("unsupported event data array")
                for j,item in enumerate(data):
                    values=obj(item)
                    if values.get("type") not in ("bonus_recruit","specific_recruit"):continue
                    member=values.get("string_data")
                    if not identity(member):raise ValueError("unsupported recruit class reference")
                    target=f"{span}.data[{j}].string_data"
                    claims.append(ReferenceClaim("hero_class",member,ev(member,target)))
                    recruit.append((member,values["type"],project(values.get("number_data")),target))
            raw=project(row)
            out.append(RecordCandidate(RecordKey(result.ref.source_id,kind,key,result.ref.path),result.ref,raw,
                {"definition":raw,"members":members,"recruit_claims":tuple(recruit),"span":span,"coverage":coverage},
                (ev(key,span+".id"),),tuple(claims)))
    except (ValueError,TypeError) as exc:
        return NormalizationReport((),(str(exc),),False)
    return NormalizationReport(tuple(out),(),True)
