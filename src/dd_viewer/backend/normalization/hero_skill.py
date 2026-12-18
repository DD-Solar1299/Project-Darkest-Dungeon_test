"""I04: document-supported static syntax, not engine execution rules."""
import re
from collections import Counter
from dataclasses import replace
from dd_viewer.shared.models.hero_skill import RankObservation,SkillLevel,SkillAction,StaticSkill

GUIDE="https://steamcommunity.com/sharedfiles/filedetails/?id=819597757#Heroes"

def fields(node,name):
    return tuple(f for f in node.fields if f.name==name)

def rank(node,name):
    fs=fields(node,name)
    if not fs:return RankObservation(fs,"MISSING")
    if len(fs)!=1:return RankObservation(fs,"AMBIGUOUS")
    if not fs[0].values:return RankObservation(fs,"EMPTY_UNVERIFIED")
    if len(fs[0].values)!=1:return RankObservation(fs,"INVALID_ARITY")
    token=fs[0].values[0].value
    pattern=r"([@~?]?)([1-4]+)" if name=="target" else r"()([1-4]+)"
    match=re.fullmatch(pattern,token)
    if not match:return RankObservation(fs,"UNKNOWN_SYNTAX")
    prefix,digits=match.groups()
    if len(set(digits))!=len(digits):
        return RankObservation(fs,"UNKNOWN_SYNTAX")
    ranks=tuple(sorted(map(int,digits)))
    faction="ALLY" if name=="launch" or prefix=="@" else "ENEMY_CANDIDATE"
    selection="LAUNCH" if name=="launch" else {"~":"MULTIPLE","?":"RANDOM","@":"SINGLE_CANDIDATE","":"SINGLE_CANDIDATE"}[prefix]
    return RankObservation(fs,"DOCUMENTED_STATIC",ranks,faction,selection,GUIDE)

def project_skills(projection):
    if projection is None:return ()
    items=[]
    for c in projection.components:
        if c.kind not in ("combat_skill","combat_move_skill","riposte_skill") or not c.info_nodes:
            continue
        levels=[]
        for node in c.info_nodes:
            fs=fields(node,"level")
            number=None
            status="MISSING" if not fs else "INVALID_LEVEL"
            if len(fs)==1 and len(fs[0].values)==1 and re.fullmatch(r"[0-9]{1,6}",fs[0].values[0].value):
                number=int(fs[0].values[0].value)
                status="RAW_OBSERVED"
            elif len(fs)>1:status="AMBIGUOUS"
            levels.append(SkillLevel(projection.info_ref,node,number,status,rank(node,"launch"),rank(node,"target")))
        counts=Counter(x.level for x in levels if x.level is not None)
        levels=[replace(x,level_status="AMBIGUOUS") if x.level is not None and counts[x.level]>1 else x for x in levels]
        levels.sort(key=lambda x:(x.level is None,x.level if x.level is not None else 0,x.node.line))
        action=None
        if c.status=="EXACT_COMPONENT" and all(x.level_status=="RAW_OBSERVED" for x in levels) and projection.art_ref is not None and len(c.art_nodes)==1:
            n=c.art_nodes[0]
            anim=fields(n,"anim")
            if len(anim)==1 and len(anim[0].values)==1 and anim[0].values[0].value.strip():
                action=SkillAction(projection.art_ref,c.kind,c.data_id,n,anim[0].values[0].value,anim[0])
        items.append(StaticSkill(c.kind,c.data_id,c.status,tuple(levels),action))
    return tuple(items)
