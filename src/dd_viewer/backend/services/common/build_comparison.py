"""A06 pure comparison, exact references and evidence remain in both snapshots."""
from dd_viewer.shared.models.build_comparison import BuildComparison,BuildDifference

def ref_text(ref):
    return f"{ref.data_id} | {ref.source_id} | {ref.record_id} | r{ref.record_revision}" if ref is not None else "NOT_SELECTED"

def compare_builds(left,right,request):
    if left.hero_ref!=right.hero_ref or left.index_revision!=right.index_revision:
        raise ValueError("exact same hero/revision required")
    rows=[]
    def add(category,label,a,b,known=True,text=None):
        fmt=text or (lambda v:str(v) if v is not None else "NOT_SELECTED")
        rows.append(BuildDifference(category,label,fmt(a),fmt(b),
            ("SAME" if a==b else "CHANGED") if known else "UNKNOWN"))
    a,b=left.selection,right.selection
    add("Inputs","Virtual Resolve",a.resolve_level,b.resolve_level,a.resolve_level is not None and b.resolve_level is not None)
    add("Inputs","Direct mode",a.direct_mode,b.direct_mode)
    add("Special mechanism","Virtual mode",a.mechanic_mode,b.mechanic_mode,text=ref_text)
    add("Special mechanism","Actual state",left.mechanics.actual_state_status if left.mechanics else "UNKNOWN",right.mechanics.actual_state_status if right.mechanics else "UNKNOWN",False)
    for name in ("weapon","armour"):
        add("Equipment",name,getattr(a,name),getattr(b,name),text=ref_text)
    def ref_rows(category,aa,bb):
        for ref in dict.fromkeys((*aa,*bb)):
            add(category,ref_text(ref),ref in aa,ref in bb)
    ref_rows("Skills",a.skill_refs,b.skill_refs)
    for kind in ("trinket","quirk","disease","effect","buff"):
        ref_rows(kind,tuple(r for r in a.modifiers if r.entity_type==kind),
            tuple(r for r in b.modifiers if r.entity_type==kind))
    def raw_stat(s):
        return "\n".join(f"{label}: {' / '.join(values) or '—'} [{status}]" for label,field,values,unit,status in s.base_fields) or "UNKNOWN"
    def gear_stat(s):
        return "\n".join(f"{ref_text(x.ref)} .{x.observation.name}: {' / '.join(t.raw for f in x.observation.fields for t in f.values) or '—'} [{x.observation.status}]" for x in s.selected_equipment) or "NO OBSERVATION"
    for x,y in zip(left.stats,right.stats,strict=True):
        if (x.name,x.unit)!=(y.name,y.unit):raise ValueError("stat slots mismatch")
        add("Base raw",x.name,raw_stat(x),raw_stat(y),bool(x.base_fields and y.base_fields) and
            all(row[4]=="RAW_OBSERVED" for row in (*x.base_fields,*y.base_fields)))
        add("Selected gear evidence",x.name,gear_stat(x),gear_stat(y),bool(x.selected_equipment and y.selected_equipment) and
            all(v.observation.status=="PRESENT" for v in (*x.selected_equipment,*y.selected_equipment)))
        add("Normal calculated",x.name,x.normal_values,y.normal_values,False,text=lambda v:"UNKNOWN")
        add("Direct input",x.name,x.direct_values,y.direct_values,text=lambda v:" / ".join(v) if v is not None else "NOT_ENTERED")
    def effects(v):
        return tuple((x.skill_ref,x.relation.edge.target_type,x.relation.edge.target_data_id,x.relation.edge.resolution.value,x.relation.other_ref) for x in v.potential_effects)
    def potential_text(items):
        return "\n".join(f"{ref_text(ref)} → {kind}/{key} [{status}] {ref_text(other)}" for ref,kind,key,status,other in items) or "NO OBSERVED CLAIM"
    add("Potential effects","Skill references",effects(left),effects(right),
        left.effect_coverage in ("DIRECT_CLAIMS_ONLY","NOT_SELECTED") and right.effect_coverage in ("DIRECT_CLAIMS_ONLY","NOT_SELECTED"),text=potential_text)
    # Distinguish a witnessed claim difference from unknown aggregate coverage.
    for claim in dict.fromkeys((*effects(left),*effects(right))):
        ref,kind,key,status,target=claim
        add("Observed skill effect claim",potential_text((claim,)),claim in effects(left),claim in effects(right))
    for kind in ("trinket","quirk","disease","effect","buff"):
        def relations(v):
            return tuple((x.ref,y.edge.target_type,y.edge.target_data_id,y.edge.resolution.value,y.other_ref)
                for x in v.modifier_observations if x.ref.entity_type==kind for y in x.relations)
        add("Potential effects",kind,relations(left),relations(right),
            all(x.relation_coverage=="DIRECT_CLAIMS_ONLY" for x in (*left.modifier_observations,*right.modifier_observations) if x.ref.entity_type==kind),text=potential_text)
    add("Set candidates","Observed sets",tuple((x.source_id,x.data_id,x.status,x.members) for x in left.set_observations),
        tuple((x.source_id,x.data_id,x.status,x.members) for x in right.set_observations))
    for name in ('trinket','quirk','disease','effect','buff'):
        def conditions(v):return tuple((x.ref,x.conditions) for x in v.modifier_observations if x.ref.entity_type==name)
        add('Static conditions',name,conditions(left),conditions(right))
    add("Active effects","Actual application",left.active_effects_status,right.active_effects_status,False)
    return BuildComparison(left.hero_ref,left.index_revision,request,left,right,tuple(rows))
