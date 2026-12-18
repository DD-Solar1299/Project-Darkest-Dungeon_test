"""Synthetic documented-subset fixtures; no native party matching or runtime events."""
import json
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

def test_codex_party_recruit_refs_and_building_reuse(tmp_path):
    s=create_read_session()
    try:
        def run(c):return s.execute(c,lambda:False)
        def register(name,include):
            root=tmp_path/name
            def write(path,value):
                f=root/path
                f.parent.mkdir(parents=True,exist_ok=True)
                f.write_text(value if isinstance(value,str) else json.dumps(value),encoding="utf-8")
                return f
            for n,key in enumerate(("alpha","beta","unrelated")):
                write(f"heroes/{key}/{key}.info.darkest",f"id_index: .index {n}")
            if include:
                party=write("shared/party_name/party_name_library.json",{"party_names":[{"id":"team","required_hero_class":["alpha","beta","alpha","missing"]},{"id":"other","required_hero_class":["beta"]}]})
                write("campaign/town_events/sample.town_events.events.json",{"events":[
                    {"id":"recruit","requirements":{"minimum_week":4},"base_chance":2.0,"data":[{"type":"bonus_recruit","string_data":"alpha","number_data":2.0}]},
                    {"id":"specific","data":[{"type":"specific_recruit","string_data":"alpha","number_data":3.0}]},
                    {"id":"not_recruit","data":[{"type":"unknown","string_data":"alpha","number_data":1}]},
                    {"id":"recruit_beta","data":[{"type":"bonus_recruit","string_data":"beta","number_data":1}]}]})
                write("upgrades/building/blacksmith.upgrades.json",{"trees":[{"id":"blacksmith.weapon","requirements":[{"code":"a","gold":0}]}]})
            else:party=None
            preview=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
            src=run(ReadCommand(R.REGISTER,token=preview.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=src.source_id,source_revision=src.source_revision,confirmed=True)).status is ResultStatus.OK
            return src,party
        first,party=register("first",True)
        second,_=register("second",True)
        third,_=register("third",False)
        types=(SourceType.LOCAL_MOD,)
        def page():return run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),source_types=types)).data
        p=page()
        def hero(source,key):
            return next(x.record_ref for x in p.items if x.record_ref.source_id==source.source_id and x.record_ref.data_id==key)
        def read(ref,op=R.HERO_CODEX,rev=p.index_revision):
            return run(ReadCommand(op,record_ref=ref,expected_index_revision=rev,hero_language="english" if op is not R.DETAIL else None,source_types=types))
        h=hero(first,"alpha")
        result=read(h)
        assert result.status is ResultStatus.PARTIAL
        v=result.data
        assert v.party_status=="DIRECT_DECLARATIONS_OBSERVED"
        assert len(v.parties)==1
        row=v.parties[0]
        assert row.ref.data_id=="team" and row.members==("alpha","beta","alpha","missing")
        assert row.ref.source_id==first.source_id and row.file_ref.fingerprint is not None
        assert row.relation_status=="PARTIAL_OR_UNKNOWN"
        assert len([i for i in row.relations if i.other_ref==h])==2
        assert any(i.edge.target_data_id=="missing" and i.other_ref is None for i in row.relations)
        assert {x.ref.data_id for x in v.town_events}=={"recruit","specific"}
        assert v.town_event_status=="DIRECT_DECLARATIONS_OBSERVED"
        assert all(x.ref.source_id==first.source_id for x in v.town_events)
        recruit=next(x for x in v.town_events if x.ref.data_id=="recruit")
        assert recruit.recruit_claims[0][:3]==("alpha","bonus_recruit",2.0)
        assert dict(recruit.definition)["requirements"]["object_pairs"]==(("minimum_week",4),)
        assert v.special_event_status=="UNSUPPORTED_SCHEMA"
        assert v.special_events.hero_ref==h and v.special_events.index_revision==p.index_revision
        assert len(v.special_events.sections)==3
        assert all(not section.observations and not section.hide_when_empty for section in v.special_events.sections)
        build=read(h,R.HERO_BUILD).data
        assert v.buildings==build.buildings
        assert v.buildings[0].tree_refs[0].source_id==first.source_id
        detail=read(recruit.ref,R.DETAIL)
        assert detail.status in (ResultStatus.OK,ResultStatus.PARTIAL)
        assert detail.data.record.ref==recruit.ref
        assert detail.data.raw_files[0].file_ref==recruit.file_ref
        assert read(hero(first,"unrelated")).data.party_status=="NOT_OBSERVED_IN_SUPPORTED_FIELDS"
        assert read(hero(third,"alpha")).data.town_event_status=="NOT_OBSERVED_IN_SUPPORTED_FIELDS"
        assert read(hero(second,"alpha")).data.parties[0].ref.source_id==second.source_id
        before=party.read_bytes()
        assert read(h).data==v and party.read_bytes()==before
        party.write_text('{"party_names":[{"id":"team","required_hero_class":["beta"]}]}',encoding="utf-8")
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert read(h).status is ResultStatus.ERROR
        p=page()
        updated=read(hero(first,"alpha"),rev=p.index_revision).data
        assert not updated.parties and updated.party_status=="NOT_OBSERVED_IN_SUPPORTED_FIELDS"
    finally:s.close()
