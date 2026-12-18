"""A06 projection over the existing I04 nodes and exact A04 bindings.
No class-name heuristics, no additional parser, no runtime state transitions.
"""
from dataclasses import replace
from dd_viewer.shared.models.hero_mechanics import MechanicReport,MechanicEvidence,ModeOption,SkillModeCondition

ECONOMIC_KINDS=("extra_battle_loot","extra_curio_loot","extra_stack_limit","extra_shard_bonus")
LIMIT_FIELDS=("per_turn_limit","per_battle_limit","refresh_after_each_wave","is_continue_turn")

def unique_values(node,name):
    fields=tuple(f for f in node.fields if f.name==name)
    if len(fields)!=1 or not fields[0].values:return None
    return tuple(t.value for t in fields[0].values)

def inspect_mechanics(index,hero,revision,projection,skills,cancelled):
    if projection is None:return MechanicReport(hero,revision,"ANALYSIS_UNAVAILABLE")
    file=projection.info_ref
    mode_nodes=tuple(n for n in projection.info_nodes if n.name=="mode")
    evidence=[]
    options=[]
    known=set()
    failed=False
    for n in mode_nodes:
        if cancelled():raise InterruptedError()
        ids=unique_values(n,"id")
        ref=index.hero_mode_ref(file,n,ids[0]) if ids and len(ids)==1 and ids[0] not in known else None
        observed=MechanicEvidence("MODE_DECLARATION",file,n,ref,"EXACT_RECORD" if ref else "UNBOUND")
        evidence.append(observed)
        if ref is None:failed=True;continue
        known.add(ref.data_id)
        raw=unique_values(n,"is_raid_default")
        default=True if raw==("true",) else False if raw==("false",) else None
        if any(f.name=="is_raid_default" for f in n.fields) and default is None:failed=True
        options.append(ModeOption(ref,observed,default))
    for n in projection.info_nodes:
        if cancelled():raise InterruptedError()
        if n.name in ECONOMIC_KINDS:evidence.append(MechanicEvidence(n.name.upper(),file,n))
    conditions=[]
    for skill in skills:
        for level in skill.levels:
            if cancelled():raise InterruptedError()
            node=level.node
            if skill.kind=="riposte_skill":
                evidence.append(MechanicEvidence("RIPOSTE_DEFINITION",file,node,level.record_ref,
                    "EXACT_RECORD" if level.record_ref is not None else "UNBOUND"))
                if level.record_ref is None:failed=True
            # Mode fields are observed declarations; do not guess that an
            # arbitrary buff/effect or a normal use limit is a unique mechanic.
            mode_fields=tuple(f for f in node.fields if f.name=="valid_modes" or
                f.name in {key+"_effects" for key in known})
            if not mode_fields:continue
            fields=tuple(f for f in node.fields if f in mode_fields or f.name in LIMIT_FIELDS)
            modes=unique_values(node,"valid_modes")
            valid=(modes is not None and bool(modes) and len(set(modes))==len(modes) and all(x in known for x in modes)
                and level.record_ref is not None)
            if not valid:failed=True
            conditions.append(SkillModeCondition(level.record_ref,file,skill.data_id,level.level,node.line,fields,
                modes if valid else None,"UNKNOWN_NO_VIRTUAL_MODE" if valid else "ANALYSIS_UNAVAILABLE"))
    supported=bool(len(options)>=2 and len(options)==len(mode_nodes) and not failed)
    status="ANALYSIS_PARTIAL" if failed else "OBSERVED" if evidence or conditions else "NOT_OBSERVED_IN_SUPPORTED_FIELDS"
    return MechanicReport(hero,revision,status,tuple(evidence),tuple(options),tuple(conditions),mode_selection_supported=supported,
        state_application_status="VIRTUAL_SELECTION_AVAILABLE" if supported else "UNSUPPORTED_UNVERIFIED")

def with_virtual_mode(report,selected):
    if selected is None:return report
    if report is None or not report.mode_selection_supported or not any(o.ref==selected for o in report.mode_options):
        raise ValueError("unsupported or mismatched virtual mode")
    conditions=tuple(replace(row,status=("DECLARED_MODE_MATCH" if selected.data_id in row.valid_modes else
        "DECLARED_MODE_MISMATCH") if row.valid_modes is not None else "ANALYSIS_UNAVAILABLE") for row in report.skill_conditions)
    return replace(report,selected_mode=selected,skill_conditions=conditions,state_application_status="VIRTUAL_SELECTION_ONLY")
