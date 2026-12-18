"""Synthetic documented-schema coverage; not native engine acceptance."""
import json
from dataclasses import replace
import pytest
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.hero_build import BuildSelection

def test_exact_build_modifiers_and_static_conditions(tmp_path):
    s=create_read_session()
    try:
        def run(c):return s.execute(c,lambda:False)
        def register(name,source_type):
            root=tmp_path/name
            def write(path,value):
                f=root/path
                f.parent.mkdir(parents=True,exist_ok=True)
                f.write_text(value if isinstance(value,str) else json.dumps(value),encoding="utf-8")
                return f
            write("heroes/alpha/alpha.info.darkest","id_index: .index 0")
            path=write("trinkets/test.entries.trinkets.json",{"entries":[
                {"id":"one","hero_class_requirements":["alpha"],"set_id":"pair","buffs":["b"]},
                {"id":"two","hero_class_requirements":[],"set_id":"pair","buffs":["missing"]},
                {"id":"wrong","hero_class_requirements":["beta"],"set_id":"pair","buffs":[]}]})
            write("trinkets/test.sets.trinkets.json",{"sets":[{"id":"pair","buffs":["b"]}]})
            write("shared/quirk/test.quirk_library.json",{"quirks":[
                {"id":"positive","is_disease":False,"is_positive":True,"incompatible_quirks":["negative"],"buffs":["b"]},
                {"id":"negative","is_disease":False,"is_positive":False,"incompatible_quirks":[],"buffs":[]},
                {"id":"sick","is_disease":True,"buffs":["missing"]}]})
            write("shared/buffs/test.buffs.json",{"buffs":[{"id":"b","stat_type":"max_hp","amount":1,"rule_type":"always"}]})
            write("effects/test.effects.darkest",'effect: .name "e" .buff_ids "b"')
            p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=source_type)).data
            src=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=src.source_id,source_revision=src.source_revision,confirmed=True)).status is ResultStatus.OK
            return src,path
        first,path=register("first",SourceType.LOCAL_MOD)
        second,_=register("second",SourceType.LOCAL_MOD)
        types=(SourceType.LOCAL_MOD,)
        def page(kind):return run(ReadCommand(R.VIEW_LIST,query=Query(kind,"english",page_request=PageRequest(50)),source_types=types)).data
        hp=page("hero_list")
        hero=next(i.record_ref for i in hp.items if i.record_ref.source_id==first.source_id)
        def ref(kind,key,source=first.source_id):
            return next(r.ref for r in page(kind).items if r.ref.source_id==source and r.ref.data_id==key)
        one,two,wrong=(ref("trinket",x) for x in ("one","two","wrong"))
        pos,neg,sick=ref("quirk","positive"),ref("quirk","negative"),ref("disease","sick")
        effect,buff=ref("effect","e"),ref("buff","b")
        set_ref=ref("trinket_set","pair")
        assert all(x.ref.data_id!="sick" for x in page("quirk").items)
        def describe(target):
            result=run(ReadCommand(R.DETAIL,record_ref=target,source_types=types,expected_index_revision=hp.index_revision))
            assert result.status is ResultStatus.PARTIAL
            return result.data.description
        detail=describe(one)
        assert detail.record.ref==one and detail.buff_coverage=="DIRECT_CLAIMS_ONLY"
        assert detail.buffs[0].declaration.ref==buff
        assert detail.buffs[0].declaration.ref.source_id==first.source_id
        assert next(f for f in detail.buffs[0].declaration.fields if f.name=="amount").values==("1",)
        assert next(f for f in detail.record.fields if f.name=="hero_class_requirements").values==('["alpha"]',)
        assert describe(two).buff_coverage=="PARTIAL_OR_UNKNOWN"
        assert describe(wrong).buff_coverage=="EMPTY_DECLARATION"
        assert describe(effect).buffs[0].declaration.ref==buff
        assert describe(buff).buff_coverage=="NOT_APPLICABLE"

        def build(selection=None,revision=hp.index_revision,scopes=types):
            return run(ReadCommand(R.HERO_BUILD,record_ref=hero,expected_index_revision=revision,
                hero_language="english",source_types=scopes,build_selection=selection))
        base=build().data
        chosen=BuildSelection(1,modifiers=(one,two,pos,neg,sick,effect,buff))
        result=build(chosen)
        assert result.status is ResultStatus.PARTIAL
        v=result.data
        rows={x.ref:x for x in v.modifier_observations}
        assert len(rows)==7 and all(x.status=="SELECTED_NOT_APPLIED" for x in rows.values())
        assert "CLASS_ID_MATCH" in rows[one].conditions
        assert "CLASS_UNRESTRICTED_DECLARATION" in rows[two].conditions
        assert "DECLARED_CONFLICT:negative" in rows[pos].conditions
        assert "INCOMPATIBILITY_UNKNOWN" in rows[sick].conditions
        assert any(x.other_ref==buff for x in rows[one].relations)
        assert any(x.edge.target_data_id=="missing" and x.other_ref is None for x in rows[two].relations)
        assert any(x.other_ref==buff for x in rows[effect].relations)
        assert v.set_observations[0].ref==set_ref and v.set_observations[0].status=="PAIR_CANDIDATE_NOT_ACTIVATED"
        assert v.set_observations[0].relations[0].other_ref==buff
        assert v.active_effects_status=="UNKNOWN_NOT_SIMULATED" and not v.execution_allowed
        assert all(x.normal_values is None for x in v.stats)
        from dd_viewer.shared.models.build_comparison import BuildComparisonRequest
        compared=run(ReadCommand(R.HERO_BUILD,record_ref=hero,expected_index_revision=hp.index_revision,
            hero_language='english',source_types=types,build_compare=BuildComparisonRequest(None,chosen)))
        assert compared.status is ResultStatus.PARTIAL
        assert all(any(x.category==kind and x.status=='CHANGED' for x in compared.data.rows) for kind in ('trinket','quirk','disease','effect','buff'))
        assert any(x.category=='Set candidates' and x.status=='CHANGED' for x in compared.data.rows)
        assert base.modifier_observations==() and base.selection.modifiers==()
        single=build(replace(chosen,modifiers=(one,))).data
        assert single.set_observations[0].status=="PAIR_NOT_OBSERVED"
        bad=build(replace(chosen,modifiers=(one,wrong))).data
        assert bad.set_observations[0].status=="PAIR_CONDITION_UNVERIFIED"
        assert "CLASS_ID_MISMATCH" in bad.modifier_observations[1].conditions
        across=build(replace(chosen,modifiers=(one,ref("trinket","two",second.source_id)))).data
        assert len(across.set_observations)==2
        assert all(x.status=="PAIR_NOT_OBSERVED" for x in across.set_observations)
        with pytest.raises(ValueError):BuildSelection(2,modifiers=(one,one))
        with pytest.raises(ValueError):BuildSelection(2,modifiers=(set_ref,))
        assert build(replace(chosen,modifiers=(replace(one,record_revision=one.record_revision+1),))).status is ResultStatus.ERROR
        old=path.read_bytes()
        assert build().data==base and path.read_bytes()==old
        data=json.loads(old)
        data["entries"][0]["hero_class_requirements"]=["beta"]
        path.write_text(json.dumps(data),encoding="utf-8")
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert build(chosen).status is ResultStatus.ERROR
    finally:s.close()
