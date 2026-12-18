"""A06 raw upgrade observations, not engine admission, effective cost or progression."""
from dd_viewer.shared.models.hero_build import UpgradeObservation,UpgradeRequirementObservation,BuildingObservation
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus

GUIDE="https://steamcommunity.com/sharedfiles/filedetails/?id=819597757"
ROLE_URLS={"Blacksmith":"https://darkestdungeon.wiki.gg/wiki/Blacksmith",
           "Guild":"https://darkestdungeon.wiki.gg/wiki/Guild",
           "Treatment / stress relief":GUIDE}

def pairs(value):
    if hasattr(value,"get"):
        fields=value.get("object_pairs",())
        if isinstance(fields,tuple) and all(isinstance(x,tuple) and len(x)==2 for x in fields):
            return fields
    return ()

def unique(fields,key):
    values=[v for k,v in fields if k==key]
    return values[0] if len(values)==1 else None

def integer(value):
    return value if type(value) is int and value>=0 else None

def inspect_upgrades(index,hero,selection,equipment,skills,language,revision,cancelled):
    def tree_rows(tree_id):
        if cancelled():raise InterruptedError()
        result=index.query(Query("upgrade_tree",language,source_filter=(hero.source_id,),
            filters={"data_id":tree_id},page_request=PageRequest(100)))
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or result.revision!=revision:
            raise ValueError("upgrade tree snapshot changed")
        return tuple(x for x in result.data.items if not x.metadata["stale"]),result.data.total is not None and result.data.next_cursor is None

    def requirements(tree,code,compare):
        rows,complete,rev=index.tree_requirement_page(tree,code)
        if rev!=revision.index_revision:raise ValueError("upgrade requirement snapshot changed")
        out=[]
        for row in rows:
            if cancelled():raise InterruptedError()
            fields=pairs(row.parsed_data.get("definition"))
            gold=integer(unique(fields,"gold"))
            minimum=integer(unique(fields,"prerequisite_resolve_level"))
            level_status="UNKNOWN"
            if compare and selection.resolve_level is not None and minimum is not None:
                level_status="DECLARED_MINIMUM_MET" if selection.resolve_level>=minimum else "DECLARED_MINIMUM_NOT_MET"
            out.append(UpgradeRequirementObservation(row.ref,row.related_files[0],row.evidence[0].span,
                fields,gold,minimum,level_status))
        return tuple(out),complete

    def observe(ref,file,line,code,tree_id,kind):
        rows,complete=tree_rows(tree_id)
        if len(rows)!=1 or not complete:
            status="TREE_AMBIGUOUS" if len(rows)>1 else "TREE_UNKNOWN" if not complete else "TREE_NOT_OBSERVED"
            return UpgradeObservation(ref,file,line,code,tree_id,None,status)
        tree=rows[0].ref
        values,covered=requirements(tree,code,kind=="GEAR" and code is not None)
        status=("GEAR_CODE_CANDIDATE" if len(values)==1 and covered else "CODE_NOT_OBSERVED" if not values and covered else "CODE_AMBIGUOUS_OR_UNKNOWN") if kind=="GEAR" else "SKILL_TREE_OPTIONS_CODE_UNBOUND"
        return UpgradeObservation(ref,file,line,code,tree_id,tree,status,values,covered)

    observations=[]
    for opt in equipment:
        if opt.ref not in (selection.weapon,selection.armour):continue
        field=next((x for x in opt.values if x.name=="upgradeRequirementCode"),None)
        code=field.fields[0].values[0].value if field is not None and field.status=="PRESENT" else None
        tid=hero.data_id+"."+opt.ref.entity_type
        if code is None:
            status="BASE_NAME_CANDIDATE_NO_CODE" if opt.base_candidate else "GEAR_CODE_UNBOUND"
            observations.append(UpgradeObservation(opt.ref,opt.file_ref,opt.line,None,tid,None,status))
        else:observations.append(observe(opt.ref,opt.file_ref,opt.line,code,tid,"GEAR"))
    chosen=set(selection.skill_refs)
    for skill in skills:
        for level in skill.levels:
            if level.record_ref not in chosen:continue
            tid=hero.data_id+"."+skill.data_id
            # A skill level is not automatically a purchase code.
            if skill.kind!="combat_skill":
                observations.append(UpgradeObservation(level.record_ref,level.info_ref,level.node.line,None,tid,None,"NON_COMBAT_TREE_UNVERIFIED"))
            else:observations.append(observe(level.record_ref,level.info_ref,level.node.line,None,tid,"SKILL"))
    return tuple(observations),inspect_buildings(index,hero,language,revision,cancelled)

def inspect_buildings(index,hero,language,revision,cancelled):
    """Same read-only building reference roles for Build and Codex."""
    def tree_rows(tree_id):
        if cancelled():raise InterruptedError()
        result=index.query(Query("upgrade_tree",language,source_filter=(hero.source_id,),
            filters={"data_id":tree_id},page_request=PageRequest(100)))
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or result.revision!=revision:
            raise ValueError("building tree snapshot changed")
        return tuple(x for x in result.data.items if not x.metadata["stale"]),result.data.total is not None and result.data.next_cursor is None
    buildings=[]
    # These are reference roles and exact same-source *tree candidates*, not
    # claims that a building is unlocked or that a prerequisite was resolved.
    for role,ids in (("Blacksmith",("blacksmith.weapon","blacksmith.armour")),("Guild",())):
        refs=[]
        for tid in ids:
            rows,complete=tree_rows(tid)
            if complete:
                refs.extend(x.ref for x in rows if x.related_files[0].path.startswith("upgrades/building/"))
        buildings.append(BuildingObservation(role,"RELATED_TREE_CANDIDATES" if refs else "REFERENCE_ROLE_ONLY",tuple(refs),ROLE_URLS[role]))
    buildings.append(BuildingObservation("Treatment / stress relief","REFERENCE_ROLE_ONLY",(),ROLE_URLS["Treatment / stress relief"]))
    return tuple(buildings)
