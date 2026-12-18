"""A06 pure projection of normalized evidence; no parser or gameplay arithmetic."""
from dd_viewer.shared.models.hero_build import (STAT_SLOTS,BuildStat,EquipmentStatEvidence,BuildEffectEvidence)

BASE_KEYS={"SPD":("SPD weapon","SPD armour"),"ACC":("ACC weapon modifier",)}
EQUIPMENT_KEYS={"Max HP":(("armour","hp"),),"DMG":(("weapon","dmg"),),
    "Protection":(("armour","prot"),),"DODGE":(("armour","def"),),
    "SPD":(("weapon","spd"),("armour","spd")),"ACC":(("weapon","atk"),),"CRIT":(("weapon","crit"),)}

def stat_slots(base_rows,equipment,selection):
    selected=tuple(o for o in equipment if o.ref in (selection.weapon,selection.armour))
    overrides={o.name:o.values for o in selection.overrides} if selection.direct_mode else {}
    slots=[]
    for name,unit in STAT_SLOTS:
        keys=BASE_KEYS.get(name,(name,))
        source=tuple(row for row in base_rows if row[0] in keys)
        fields=tuple(EquipmentStatEvidence(o.ref,o.file_ref,o.line,value)
            for o in selected for value in o.values if (o.ref.entity_type,value.name) in EQUIPMENT_KEYS.get(name,()))
        slots.append(BuildStat(name,unit,source,fields,direct_values=overrides.get(name)))
    return tuple(slots)

def effect_evidence(skills,selection):
    selected=set(selection.skill_refs)
    levels=tuple(l for s in skills for l in s.levels if l.record_ref is not None and l.record_ref in selected)
    evidence=tuple(BuildEffectEvidence(l.record_ref,edge) for l in levels for edge in l.effects)
    coverage=("NOT_SELECTED" if not levels else "DIRECT_CLAIMS_ONLY" if all(l.effects_complete for l in levels) else "PARTIAL_OR_UNKNOWN")
    return evidence,coverage
