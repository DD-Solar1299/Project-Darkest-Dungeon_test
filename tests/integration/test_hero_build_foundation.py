"""Transient BuildSnapshot uses only exact class source/component definitions."""
from dataclasses import FrozenInstanceError,replace
import pytest
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.hero_build import BuildSelection,StatOverride,STAT_SLOTS
from dd_viewer.shared.models.build_comparison import BuildComparisonRequest

def test_build_exact_components_preview_reset_and_stale(tmp_path):
    session=create_read_session()
    try:
        def run(c):return session.execute(c,lambda:False)
        raw=('id_index: .index 0\nresistances: .stun 0%\n'
             'weapon: .name "alpha_weapon_0" .dmg 6 12 .atk 0% .crit 3% .spd 1\n'
             'weapon: .name "alpha_weapon_1" .dmg 8 14 .atk 0% .crit 4% .spd 2 .upgradeRequirementCode 0\n'
             'armour: .name "alpha_armour_0" .hp 33 .prot 0 .def 5% .spd 0\n'
             'combat_skill: .id "hit" .level 0 .launch 21 .target ~12\n'
             'combat_skill: .id "hit" .level 1 .launch 43 .target @4321 .effect "one"\n'
             'combat_skill: .id "heal" .level 0 .launch 34 .target @1234 .effect "missing"')
        def register(name):
            root=tmp_path/name
            folder=root/"heroes"/"alpha"
            folder.mkdir(parents=True)
            file=folder/"alpha.info.darkest"
            file.write_text(raw,encoding="utf-8")
            effects=root/"effects"
            effects.mkdir()
            (effects/"alpha.effects.darkest").write_text('effect: .name "one" .chance 100%',encoding="utf-8")
            upgrades=root/"upgrades"/"heroes"
            upgrades.mkdir(parents=True)
            (upgrades/"alpha.upgrades.json").write_text('{"trees":[{"id":"alpha.weapon","requirements":[{"code":"0","gold":750,"prerequisite_resolve_level":1},{"code":"1","gold":1750,"prerequisite_resolve_level":2}]},{"id":"alpha.hit","requirements":[{"code":"0","gold":1000,"prerequisite_resolve_level":0},{"code":"1","gold":250,"prerequisite_resolve_level":1}]}]}',encoding="utf-8")
            buildings=root/"upgrades"/"building"
            buildings.mkdir()
            (buildings/"blacksmith.upgrades.json").write_text('{"trees":[{"id":"blacksmith.weapon","requirements":[{"code":"a","gold":0}]}]}',encoding="utf-8")
            p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
            source=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=source.source_id,source_revision=source.source_revision,confirmed=True)).status is ResultStatus.OK
            return source,file
        first,file=register("first")
        second,_=register("second")
        page=run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),source_types=(SourceType.LOCAL_MOD,))).data
        refs={x.record_ref.source_id:x.record_ref for x in page.items}
        def build(ref,selection=None,rev=page.index_revision):
            return run(ReadCommand(R.HERO_BUILD,record_ref=ref,expected_index_revision=rev,hero_language="english",
                source_types=(SourceType.LOCAL_MOD,),build_selection=selection))
        base_result=build(refs[first.source_id])
        assert base_result.status is ResultStatus.PARTIAL
        base=base_result.data
        other=build(refs[second.source_id]).data
        assert base.mode=="BASE" and base.selection.generation==0
        assert base.selection.weapon.data_id=="alpha_weapon_0" and base.selection.armour.data_id=="alpha_armour_0"
        assert base.selection.skill is None and base.final_status=="UNVERIFIED_RULES"
        assert not base.execution_allowed and len(base.equipment)==3
        assert tuple((x.name,x.unit) for x in base.stats)==STAT_SLOTS
        assert all(x.normal_values is None and x.direct_values is None for x in base.stats)
        assert base.active_effects_status=="UNKNOWN_NOT_SIMULATED" and base.effect_coverage=="NOT_SELECTED"
        assert all(o.file_ref.source_id==first.source_id for o in base.equipment)
        upgrade=next(o for o in base.equipment if o.ref.data_id=="alpha_weapon_1")
        skill=base.skills[0].levels[1]
        heal=next(s for s in base.skills if s.data_id=="heal").levels[0]
        selected=BuildSelection(1,upgrade.ref,base.selection.armour,skill.record_ref,(heal.record_ref,))
        preview=build(base.hero_ref,selected).data
        assert preview.mode=="USER_PREVIEW" and preview.selection==selected
        assert preview.base_stat_fields==base.base_stat_fields and not preview.execution_allowed
        assert len(preview.selection.skill_refs)==2
        assert base.selection.resolve_level is None and upgrade.name_suffix==1
        assert all(x.status=="BASE_NAME_CANDIDATE_NO_CODE" for x in base.upgrade_observations)
        weapon_obs=next(x for x in preview.upgrade_observations if x.component==upgrade.ref)
        assert weapon_obs.status=="GEAR_CODE_CANDIDATE" and weapon_obs.code=="0"
        req=weapon_obs.requirements[0]
        assert req.gold==750 and req.minimum_resolve==1 and req.level_status=="UNKNOWN"
        assert req.ref.source_id==first.source_id and req.file_ref.path=="upgrades/heroes/alpha.upgrades.json"
        skill_obs=next(x for x in preview.upgrade_observations if x.component==skill.record_ref)
        assert skill_obs.status=="SKILL_TREE_OPTIONS_CODE_UNBOUND" and skill_obs.code is None
        assert {x.ref.data_id for x in skill_obs.requirements}=={"0","1"}
        assert all(x.level_status=="UNKNOWN" for x in skill_obs.requirements)
        building=next(x for x in preview.buildings if x.role=="Blacksmith")
        assert len(building.tree_refs)==1 and building.tree_refs[0].data_id=="blacksmith.weapon"
        assert building.tree_refs[0].source_id==first.source_id
        under=build(base.hero_ref,replace(selected,resolve_level=0)).data
        above=build(base.hero_ref,replace(selected,resolve_level=1)).data
        assert next(x for x in under.upgrade_observations if x.component==upgrade.ref).requirements[0].level_status=="DECLARED_MINIMUM_NOT_MET"
        assert next(x for x in above.upgrade_observations if x.component==upgrade.ref).requirements[0].level_status=="DECLARED_MINIMUM_MET"
        assert under.selection.weapon==above.selection.weapon==selected.weapon
        assert under.stats==above.stats and not above.execution_allowed
        assert all(x.normal_values is None for x in above.stats)
        assert base.selection.resolve_level is None
        for invalid in (-1,True,1000000):
            with pytest.raises(ValueError):replace(selected,resolve_level=invalid)
        stat=next(x for x in preview.stats if x.name=="DMG")
        assert stat.base_fields[0][2]==("6","12")
        assert stat.selected_equipment[0].ref==upgrade.ref
        assert stat.selected_equipment[0].observation.fields[0].values[0].raw=="8"
        assert stat.normal_values is None and stat.direct_values is None
        assert {x.relation.edge.target_data_id:x.relation.edge.resolution.value for x in preview.potential_effects}=={"one":"RESOLVED","missing":"MISSING"}
        assert all(x.application_status=="POTENTIAL_REFERENCE_ONLY" for x in preview.potential_effects)
        assert preview.active_effects_status=="UNKNOWN_NOT_SIMULATED"
        direct=replace(selected,generation=2,direct_mode=True,overrides=(StatOverride("DMG",("10","20")),StatOverride("Stun",("0",))))
        changed=build(base.hero_ref,direct).data
        assert changed.selection==direct and not changed.execution_allowed
        assert next(x for x in changed.stats if x.name=="DMG").direct_values==("10","20")
        assert next(x for x in changed.stats if x.name=="Stun").direct_values==("0",)
        assert all(x.normal_values is None for x in changed.stats)
        assert changed.base_stat_fields==base.base_stat_fields
        assert all(x.direct_values is None for x in preview.stats)
        restored=build(base.hero_ref,replace(direct,generation=3,direct_mode=False,overrides=())).data
        assert restored.selection.skill_refs==direct.skill_refs and restored.selection.weapon==upgrade.ref
        assert all(x.direct_values is None for x in restored.stats)
        with pytest.raises(ValueError):replace(selected,extra_skills=(base.skills[0].levels[0].record_ref,))
        assert build(base.hero_ref,replace(selected,extra_skills=(next(s for s in other.skills if s.data_id=="heal").levels[0].record_ref,))).status is ResultStatus.ERROR
        assert next(x for x in upgrade.values if x.name=="dmg").fields[0].values[0].raw=="8"
        assert base.selection.weapon.data_id=="alpha_weapon_0"
        with pytest.raises(FrozenInstanceError):preview.mode="BASE"
        assert build(base.hero_ref,replace(selected,weapon=other.selection.weapon)).status is ResultStatus.ERROR
        assert build(base.hero_ref,replace(selected,skill=other.skills[0].levels[0].record_ref)).status is ResultStatus.ERROR
        with pytest.raises(ValueError):BuildSelection(2,base.selection.armour)
        def compare(left,right,rev=page.index_revision):
            return run(ReadCommand(R.HERO_BUILD,record_ref=base.hero_ref,expected_index_revision=rev,
                hero_language="english",source_types=(SourceType.LOCAL_MOD,),build_compare=BuildComparisonRequest(left,right)))
        compared=compare(None,direct)
        assert compared.status is ResultStatus.PARTIAL
        v=compared.data
        assert v.left==base and v.right==changed and not v.execution_allowed
        rows={(x.category,x.label):x for x in v.rows}
        assert rows["Equipment","weapon"].status=="CHANGED"
        assert rows["Normal calculated","DMG"].status=="UNKNOWN"
        assert rows["Direct input","DMG"].right=="10 / 20" and rows["Direct input","DMG"].status=="CHANGED"
        assert rows["Base raw","DMG"].status=="SAME"
        assert rows["Base raw","Virtue Chance"].status=="UNKNOWN"
        assert rows["Active effects","Actual application"].status=="UNKNOWN"
        # Missing effect target leaves aggregate coverage unknown, but the
        # explicitly observed claim additions must still be visible.
        assert changed.effect_coverage=="PARTIAL_OR_UNKNOWN"
        assert rows["Potential effects","Skill references"].status=="UNKNOWN"
        claims=[x for x in v.rows if x.category=="Observed skill effect claim"]
        assert len(claims)==2 and all(x.status=="CHANGED" and x.left=="False" and x.right=="True" for x in claims)
        assert any("missing" in x.label and "MISSING" in x.label for x in claims)
        assert any("one" in x.label and "RESOLVED" in x.label for x in claims)
        assert len([x for x in v.rows if x.category=="Normal calculated"])==16
        users=compare(selected,direct).data
        assert users.left==preview and users.right==changed
        assert all(x.status=="SAME" for x in users.rows if x.category=="Skills")
        assert compare(selected,replace(selected,weapon=other.selection.weapon)).status is ResultStatus.ERROR
        def handoff(snapshot,rev=page.index_revision):
            return run(ReadCommand(R.HERO_DETAIL,record_ref=base.hero_ref,expected_index_revision=rev,
                hero_language="english",source_types=(SourceType.LOCAL_MOD,),build_handoff=snapshot))
        delivered=handoff(changed)
        assert delivered.status is ResultStatus.PARTIAL and delivered.data.build_snapshot==changed
        assert delivered.data.detail.record.ref==base.hero_ref
        assert delivered.data.detail.record.parsed_data["stat_fields"]==base.base_stat_fields
        assert handoff(base).data.build_snapshot==base
        assert handoff(replace(changed,execution_allowed=True)).status is ResultStatus.ERROR
        assert handoff(replace(changed,stats=())).status is ResultStatus.ERROR
        with pytest.raises(ValueError):handoff(other)
        with pytest.raises(ValueError):BuildComparisonRequest(None,None)
        with pytest.raises(ValueError):run(ReadCommand(R.HERO_BUILD,record_ref=base.hero_ref,
            expected_index_revision=page.index_revision,hero_language="english",source_types=(SourceType.LOCAL_MOD,),
            build_selection=selected,build_compare=BuildComparisonRequest(None,direct)))
        reset=build(base.hero_ref).data
        assert reset==base and file.read_text(encoding="utf-8")==raw
        file.write_text(raw.replace(".dmg 8 14",".dmg 9 15"),encoding="utf-8")
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert build(base.hero_ref,selected).status is ResultStatus.ERROR
        assert compare(None,direct).status is ResultStatus.ERROR
        assert handoff(changed).status is ResultStatus.ERROR
        def check(rev,ref=base.hero_ref,sel=selected):
            return run(ReadCommand(R.HERO_BUILD,record_ref=ref,expected_index_revision=rev,hero_language="english",
                source_types=(SourceType.LOCAL_MOD,),build_selection=sel,build_check=True))
        assert check(page.index_revision).status is ResultStatus.ERROR
        new_page=run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),source_types=(SourceType.LOCAL_MOD,))).data
        checked=check(new_page.index_revision)
        assert checked.status is ResultStatus.PARTIAL
        assert checked.data.issues and checked.data.snapshot is None and not checked.data.execution_allowed
        assert checked.data.selection==selected and checked.data.hero_ref==base.hero_ref
        assert any(i.ref==upgrade.ref for i in checked.data.issues)
        from dd_viewer.backend.settings.preferences import SessionPreferencesStorage
        from dd_viewer.backend.services.common.settings import SettingsService
        from dd_viewer.shared.models.preferences import SettingsSnapshot
        from dd_viewer.shared.models.build_library import BuildDraft
        library=SettingsService(SessionPreferencesStorage(SettingsSnapshot()))
        draft=BuildDraft("Stale build",base.hero_ref,selected,new_page.index_revision,checked.data.issues)
        saved=library.save_build(draft,expected_revision=0,confirmed=True).data.records[0]
        assert saved.draft==draft and saved.draft.dependency_status=="UNRESOLVED"
        assert saved.storage_status=="SESSION_PARTIAL" and not saved.execution_allowed
        assert saved.draft.selection==selected
        same=check(new_page.index_revision,other.hero_ref,other.selection)
        assert same.status is ResultStatus.PARTIAL and same.data.snapshot is not None and not same.data.issues
        assert same.data.snapshot.selection==other.selection and not same.data.execution_allowed
    finally:
        session.close()
