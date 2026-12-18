"""Observed native field spellings, synthetic registration and state fixtures."""
from dataclasses import replace
import pytest
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.hero_build import BuildSelection
from dd_viewer.shared.models.build_library import BuildDraft
from dd_viewer.shared.models.build_comparison import BuildComparisonRequest

def test_mechanics_exact_modes_and_conservative_state(tmp_path):
    raw=('id_index: .index 0\n'
         'mode: .id human .is_raid_default true\n'
         'mode: .id beast .stress_damage_per_turn 6 .affliction_combat_skill_id transform\n'
         'combat_skill: .id "transform" .level 0 .launch 4321 .target .valid_modes human beast .human_effects switch_mode_beast_self .beast_effects switch_mode_human_self .per_turn_limit 1 .per_battle_limit 2\n'
         'combat_skill: .id "hit" .level 0 .launch 21 .target 12 .valid_modes human\n'
         'combat_skill: .id "rage" .level 0 .launch 21 .target 12 .valid_modes beast\n'
         'extra_battle_loot: .code "ANTIQ" .count 1\n'
         'extra_stack_limit: .id antiquarian_gold\n'
         'riposte_skill: .id "riposte1" .level 0 .launch 1234 .target 1234')
    s=create_read_session()
    try:
        def run(c):return s.execute(c,lambda:False)
        def register(name,typ,text):
            root=tmp_path/name
            folder=root/"heroes"/"alpha"
            folder.mkdir(parents=True)
            path=folder/"alpha.info.darkest"
            path.write_text(text,encoding="utf-8")
            p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=typ)).data
            source=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=source.source_id,source_revision=source.source_revision,confirmed=True)).status is ResultStatus.OK
            return source,path
        first,path=register("first",SourceType.LOCAL_MOD,raw)
        second,_=register("second",SourceType.LOCAL_MOD,raw)
        normal,_=register("normal",SourceType.LOCAL_MOD,'id_index: .index 0\ncombat_skill: .id "hit" .level 0 .launch 21 .target 12 .per_battle_limit 1')
        unknown,_=register("unknown",SourceType.LOCAL_MOD,'id_index: .index 0\ncombat_skill: .id "hit" .level 0 .launch 21 .target 12 .valid_modes missing')
        types=(SourceType.LOCAL_MOD,)
        def page():return run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),source_types=types)).data
        pg=page()
        refs={x.record_ref.source_id:x.record_ref for x in pg.items}
        hero=refs[first.source_id]
        def build(ref,selection=None,rev=pg.index_revision,**kwargs):
            return run(ReadCommand(R.HERO_BUILD,record_ref=ref,expected_index_revision=rev,hero_language="english",
                source_types=types,build_selection=selection,**kwargs))
        base=build(hero).data
        report=base.mechanics
        assert report.discovery_status=="OBSERVED" and report.mode_selection_supported and report.selected_mode is None
        assert report.actual_state_status=="UNKNOWN_NOT_SIMULATED"
        assert report.resource_stage_status=="UNSUPPORTED_NO_VERIFIED_SCHEMA"
        assert {x.kind for x in report.evidence}=={"MODE_DECLARATION","EXTRA_BATTLE_LOOT","EXTRA_STACK_LIMIT","RIPOSTE_DEFINITION"}
        assert all(x.file_ref.source_id==first.source_id and x.file_ref.fingerprint is not None for x in report.evidence)
        modes={x.ref.data_id:x for x in report.mode_options}
        assert modes["human"].authored_raid_default is True and modes["beast"].authored_raid_default is None
        assert modes["beast"].evidence.ref==modes["beast"].ref
        assert modes["beast"].evidence.node.fields[-1].values[0].value=="transform"
        transform=next(x for x in report.skill_conditions if x.skill_id=="transform")
        assert {x.name for x in transform.fields}=={"valid_modes","human_effects","beast_effects","per_turn_limit","per_battle_limit"}
        sel=BuildSelection(1,mechanic_mode=modes["beast"].ref)
        result=build(hero,sel)
        assert result.status is ResultStatus.PARTIAL
        changed=result.data
        assert changed.mechanics.selected_mode==sel.mechanic_mode
        assert changed.mechanics.state_application_status=="VIRTUAL_SELECTION_ONLY"
        assert {x.skill_id:x.status for x in changed.mechanics.skill_conditions}=={
            "transform":"DECLARED_MODE_MATCH","hit":"DECLARED_MODE_MISMATCH","rage":"DECLARED_MODE_MATCH"}
        assert changed.stats==base.stats and changed.selection.skill_refs==base.selection.skill_refs
        assert report.selected_mode is None and not changed.execution_allowed
        assert not changed.mechanics.execution_allowed and changed.mechanics.actual_state_status=="UNKNOWN_NOT_SIMULATED"
        other=build(refs[second.source_id]).data
        assert build(hero,replace(sel,mechanic_mode=other.mechanics.mode_options[0].ref)).status is ResultStatus.ERROR
        assert build(hero,replace(sel,mechanic_mode=replace(sel.mechanic_mode,record_revision=sel.mechanic_mode.record_revision+1))).status is ResultStatus.ERROR
        assert build(refs[normal.source_id]).data.mechanics.discovery_status=="NOT_OBSERVED_IN_SUPPORTED_FIELDS"
        assert build(refs[unknown.source_id]).data.mechanics.discovery_status=="ANALYSIS_PARTIAL"
        assert not build(refs[unknown.source_id]).data.mechanics.mode_selection_supported
        with pytest.raises(ValueError):BuildSelection(1,mechanic_mode=hero)
        draft=BuildDraft("virtual",hero,sel,pg.index_revision)
        assert sel.mechanic_mode in draft.references
        checked=build(hero,sel,build_check=True)
        assert checked.status is ResultStatus.PARTIAL and checked.data.snapshot==changed
        comparison=build(hero,build_compare=BuildComparisonRequest(None,sel)).data
        assert any(x.label=="Virtual mode" and x.status=="CHANGED" for x in comparison.rows)
        ordinary=run(ReadCommand(R.HERO_DETAIL,record_ref=hero,expected_index_revision=pg.index_revision,hero_language="english",source_types=types)).data
        assert ordinary.mechanics==report
        delivered=run(ReadCommand(R.HERO_DETAIL,record_ref=hero,expected_index_revision=pg.index_revision,hero_language="english",source_types=types,build_handoff=changed))
        assert delivered.status is ResultStatus.PARTIAL and delivered.data.build_snapshot.mechanics==changed.mechanics
        assert build(hero).data==base and path.read_text(encoding="utf-8")==raw
        path.write_text(raw.replace(".stress_damage_per_turn 6",".stress_damage_per_turn 7"),encoding="utf-8")
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert build(hero,sel).status is ResultStatus.ERROR
    finally:s.close()
