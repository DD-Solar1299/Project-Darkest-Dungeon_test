"""I04: documented path identity corroborated by explicit id_index.
Raw rank-zero equipment observations, not effective combat values.
"""
import re
from decimal import Decimal, InvalidOperation
from dd_viewer.shared.models.identity import RecordKey
from dd_viewer.shared.models.evidence import Evidence,EvidenceType
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.normalized import RecordCandidate, ReferenceClaim
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.parsed import ParseStatus

def _tokens(nodes,name,arity):
    fields=[f for n in nodes for f in n.fields if f.name==name]
    if len(nodes)>1 or len(fields)>1:
        return (), "AMBIGUOUS"
    if not fields:
        return (), "MISSING"
    tokens=fields[0].values
    return tokens, "RAW_OBSERVED" if len(tokens)==arity else "INVALID_ARITY"

def _evidence(result,t,kind):
    return Evidence(result.ref.source_id,result.ref,f"line:{t.line}:col:{t.column}",t.raw,kind,
        Verification.UNVERIFIED,result.parser_version,fingerprint=result.fingerprint)

def class_candidate(result):
    if result.kind is not FileKind.HERO_INFO or result.status is not ParseStatus.OK:
        return None
    parts=result.ref.path.split("/")
    if len(parts)<3 or parts[-3]!="heroes":
        return None
    key=parts[-2]
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,127}",key) or parts[-1]!=key+".info.darkest":
        return None
    v,s=_tokens(tuple(n for n in result.nodes if n.name=="id_index"),"index",1)
    if s!="RAW_OBSERVED" or not re.fullmatch(r"[0-9]{1,10}",v[0].value):
        return None
    idx=v[0]
    evidence=[Evidence(result.ref.source_id,result.ref,"path",result.ref.path,EvidenceType.FILE_PATH,
        Verification.UNVERIFIED,result.parser_version,fingerprint=result.fingerprint),_evidence(result,idx,EvidenceType.DIRECT_ID)]
    nodes={}
    for kind in ("weapon","armour"):
        found=[]
        for n in result.nodes:
            if n.name==kind:
                v,s=_tokens((n,),"name",1)
                if s=="RAW_OBSERVED" and v[0].value==key+"_"+kind+"_0":
                    found.append((n,v[0]))
        if len(found)==1 and not any(f.name=="upgradeRequirementCode" for f in found[0][0].fields):
            nodes[kind]=(found[0][0],)
            evidence.append(_evidence(result,found[0][1],EvidenceType.PATTERN))
        else:
            nodes[kind]=()
    nodes["resistances"]=tuple(n for n in result.nodes if n.name=="resistances")
    rows=[]
    def field(label,kind,name,arity,unit):
        values,s=_tokens(nodes[kind],name,arity)
        if s=="RAW_OBSERVED":
            try:
                nums=[]
                for t in values:
                    v=t.value
                    if unit=="percent":
                        if not v.endswith("%") and v!="0":
                            raise ValueError("ambiguous percent")
                        v=v.removesuffix("%")
                    if not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?",v):
                        raise ValueError("unsupported number")
                    num=Decimal(v)
                    if unit=="integer" and num!=num.to_integral_value():
                        raise ValueError("noninteger")
                    nums.append(num)
                if label=="DMG" and nums[0]>nums[1]:
                    raise ValueError("reversed range")
            except (ValueError,InvalidOperation):
                s="INVALID_VALUE"
        rows.append((label,kind+"."+name,tuple(t.raw for t in values),unit,s))
        evidence.extend(_evidence(result,t,EvidenceType.PATTERN) for t in values)
    field("Max HP","armour","hp",1,"integer")
    field("DMG","weapon","dmg",2,"integer")
    field("Protection","armour","prot",1,"percent")
    field("DODGE","armour","def",1,"percent")
    field("SPD weapon","weapon","spd",1,"integer")
    field("SPD armour","armour","spd",1,"integer")
    field("ACC weapon modifier","weapon","atk",1,"percent")
    field("CRIT","weapon","crit",1,"percent")
    rows.append(("Virtue Chance","shared/rules.json",(),"percent","UNVERIFIED_RULE"))
    for label,name in (("Stun","stun"),("Debuff","debuff"),("Move","move"),("Blight","poison"),
                       ("Disease","disease"),("Bleed","bleed"),("Deathblow","death_blow"),("Trap","trap")):
        field(label,"resistances",name,1,"percent")
    # Direct declarations observed in the 15 supplied hero info files and
    # GR preserved relationship projections. Preserve each token's provenance;
    # no assumption about timing, amount, activation or applied effect.
    declarations, claims = [], []
    for node_name, field_name, target_type in (
        ("crit", "effects", "effect"),
        ("deaths_door", "buffs", "buff"),
        ("deaths_door", "recovery_buffs", "buff"),
        ("deaths_door", "recovery_heart_attack_buffs", "buff"),
    ):
        group = tuple(n for n in result.nodes if n.name == node_name)
        fields = tuple(f for n in group for f in n.fields if f.name == field_name)
        label = node_name + "." + field_name
        if len(group) > 1 or len(fields) > 1:
            raise ValueError("ambiguous hero declaration: " + label)
        if not fields:
            declarations.append((label, "MISSING", ()))
            continue
        tokens = fields[0].values
        if any(not t.value.strip() for t in tokens):
            raise ValueError("blank hero reference: " + label)
        declarations.append((label, "DECLARED" if tokens else "EMPTY",
            tuple((t.raw, t.value, f"line:{t.line}:col:{t.column}") for t in tokens)))
        for token in tokens:
            ev = _evidence(result, token, EvidenceType.DIRECT_ID)
            evidence.append(ev)
            claims.append(ReferenceClaim(target_type, token.value, ev))
    # Use standard field tuple payload for existing search ingestion.
    raw=tuple((f.name,tuple(t.raw for t in f.values)) for n in result.nodes if n.name=="id_index" for f in n.fields)
    parsed={"class_identity":"DOCUMENTED_PATH_WITH_INDEX","id_index":idx.value,
        "stat_fields":tuple(rows),"localization_key_candidate":"hero_class_name_"+key,
        "declared_references":tuple(declarations)}
    return RecordCandidate(RecordKey(result.ref.source_id,"hero_class",key,result.ref.path),
        result.ref,raw,parsed,tuple(evidence),tuple(claims))
