"""Transient BuildSnapshot uses only exact class source/component definitions."""
from dataclasses import FrozenInstanceError,replace
import pytest
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.hero_build import BuildSelection

def test_build_exact_components_preview_reset_and_stale(tmp_path):
    session=create_read_session()
    try:
        def run(c):return session.execute(c,lambda:False)
        raw=('id_index: .index 0\nresistances: .stun 0%\n'
             'weapon: .name "alpha_weapon_0" .dmg 6 12 .atk 0% .crit 3% .spd 1\n'
             'weapon: .name "alpha_weapon_1" .dmg 8 14 .atk 0% .crit 4% .spd 2 .upgradeRequirementCode 0\n'
             'armour: .name "alpha_armour_0" .hp 33 .prot 0 .def 5% .spd 0\n'
             'combat_skill: .id "hit" .level 0 .launch 21 .target ~12\n'
             'combat_skill: .id "hit" .level 1 .launch 43 .target @4321')
        def register(name):
            root=tmp_path/name
            folder=root/"heroes"/"alpha"
            folder.mkdir(parents=True)
            file=folder/"alpha.info.darkest"
            file.write_text(raw,encoding="utf-8")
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
        assert all(o.file_ref.source_id==first.source_id for o in base.equipment)
        upgrade=next(o for o in base.equipment if o.ref.data_id=="alpha_weapon_1")
        skill=base.skills[0].levels[1]
        selected=BuildSelection(1,upgrade.ref,base.selection.armour,skill.record_ref)
        preview=build(base.hero_ref,selected).data
        assert preview.mode=="USER_PREVIEW" and preview.selection==selected
        assert preview.base_stat_fields==base.base_stat_fields and not preview.execution_allowed
        assert next(x for x in upgrade.values if x.name=="dmg").fields[0].values[0].raw=="8"
        assert base.selection.weapon.data_id=="alpha_weapon_0"
        with pytest.raises(FrozenInstanceError):preview.mode="BASE"
        assert build(base.hero_ref,replace(selected,weapon=other.selection.weapon)).status is ResultStatus.ERROR
        assert build(base.hero_ref,replace(selected,skill=other.skills[0].levels[0].record_ref)).status is ResultStatus.ERROR
        with pytest.raises(ValueError):BuildSelection(2,base.selection.armour)
        reset=build(base.hero_ref).data
        assert reset==base and file.read_text(encoding="utf-8")==raw
        file.write_text(raw.replace(".dmg 8 14",".dmg 9 15"),encoding="utf-8")
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert build(base.hero_ref,selected).status is ResultStatus.ERROR
    finally:
        session.close()
