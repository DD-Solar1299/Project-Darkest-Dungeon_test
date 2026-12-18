"""Exact class selection and raw skill/art linkage, no game calculation."""
import pytest
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

def test_static_hero_source_pair_raw_skills_and_stale(tmp_path):
    s=create_read_session()
    try:
        def run(cmd):return s.execute(cmd,lambda:False)
        def register(name,art):
            root=tmp_path/name
            folder=root/"heroes"/"alpha"
            folder.mkdir(parents=True)
            info=folder/"alpha.info.darkest"
            info.write_text('id_index: .index 0\ncombat_skill: .id "hit" .level 0 .launch 21 .target ~12 .effect "one"\ncombat_skill: .id "hit" .level 1 .launch 43 .target @4321 .effect "two"',encoding="utf-8")
            effects=root/"effects"
            effects.mkdir()
            (effects/"alpha.effects.darkest").write_text('effect: .name "one" .chance 100%',encoding="utf-8")
            if not art:
                (effects/"second.effects.darkest").write_text('effect: .name "one" .chance 50%',encoding="utf-8")
            loc=root/"localization"
            loc.mkdir()
            (loc/"hero.string_table.xml").write_text('<root><language id="english"><entry id="combat_skill_name_alpha_hit">'+("First" if art else "Second")+'</entry>'+('' if art else '<entry id="combat_skill_name_alpha_hit">Duplicate</entry>')+'</language></root>',encoding="utf-8")
            (root/"outside.json").write_text('{"x":1}',encoding="utf-8")
            if art:
                from struct import pack
                import zlib
                def chunk(k,d):return pack(">I",len(d))+k+d+pack(">I",zlib.crc32(k+d)&0xffffffff)
                for letter,rgb in (("B",b"\x01\x02\x03"),("A",b"\x04\x05\x06")):
                    skin=folder/("alpha_"+letter)
                    skin.mkdir()
                    (skin/"alpha_portrait_roster.png").write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\x00"+rgb))+chunk(b"IEND",b""))
                (folder/"alpha.art.darkest").write_text('combat_skill: .id "hit" .anim "attack" .fx "spark"',encoding="utf-8")
            p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
            ref=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
            return ref,info
        first,info=register("first",True)
        second,_=register("second",False)
        page=run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),source_types=(SourceType.LOCAL_MOD,))).data
        refs={row.record_ref.source_id:row.record_ref for row in page.items}
        def detail(ref,revision=page.index_revision,types=(SourceType.LOCAL_MOD,)):
            return run(ReadCommand(R.HERO_DETAIL,record_ref=ref,expected_index_revision=revision,
                hero_language="english",source_types=types))
        with pytest.raises(ValueError):
            ReadCommand(R.HERO_DETAIL,record_ref=refs[first.source_id],hero_language="english",source_types=(SourceType.LOCAL_MOD,))
        result=detail(refs[first.source_id])
        assert result.status is ResultStatus.PARTIAL
        v=result.data
        assert v.detail.record.ref==refs[first.source_id] and v.art_status=="EXACT_SIBLING"
        assert v.art_raw.file_ref.source_id==first.source_id and v.runtime_status=="BLOCKED_A03"
        skill=next(c for c in v.projection.components if c.data_id=="hit")
        assert skill.status=="EXACT_COMPONENT" and len(skill.info_nodes)==2
        assert [f.values[0].raw for n in skill.info_nodes for f in n.fields if f.name=="target"]==["~12","@4321"]
        assert next(f.values[0].value for f in skill.art_nodes[0].fields if f.name=="anim")=="attack"
        assert v.range_status=="RAW_ONLY_UNVERIFIED"
        projected=next(x for x in v.skills if x.data_id=="hit")
        assert [x.level for x in projected.levels]==[0,1]
        assert projected.levels[0].launch.ranks==(1,2) and projected.levels[0].target.selection=="MULTIPLE"
        assert projected.levels[1].target.faction=="ALLY" and projected.levels[1].target.ranks==(1,2,3,4)
        assert projected.action.animation=="attack" and projected.action.art_ref.source_id==first.source_id
        l0,l1=projected.levels
        assert l0.binding_status==l1.binding_status=="EXACT" and l0.record_ref!=l1.record_ref
        assert l0.record_ref.source_id==first.source_id and l0.record_ref.data_id=="hit"
        assert l0.effects[0].edge.resolution.value=="RESOLVED" and l0.effects[0].other_ref.data_id=="one"
        assert l0.effects[0].other_ref.source_id==first.source_id
        assert l1.effects[0].edge.resolution.value=="MISSING" and l1.effects[0].other_ref is None
        assert projected.localized_name.status.value=="OK" and projected.localized_name.entries[0].text=="First"
        assert projected.localization_key=="combat_skill_name_alpha_hit"
        selected=v.art_raw.file_ref
        def file_read(file):
            return run(ReadCommand(R.HERO_FILE,record_ref=refs[first.source_id],expected_index_revision=page.index_revision,
                hero_file=file,source_types=(SourceType.LOCAL_MOD,)))
        assert file_read(selected).data.text.startswith("combat_skill:")
        from dataclasses import replace
        assert file_read(replace(selected,path="outside.json")).status is ResultStatus.ERROR
        assert file_read(v.images.roster[0].ref).data.text is None
        from dd_viewer.shared.contracts.workspace_copy import CopyIntent,CopyOperation as C
        def copy(op,**kw):return run(ReadCommand(R.WORKSPACE,workspace=CopyIntent(op,**kw)))
        def scope(file):
            return copy(C.LIST,hero_ref=refs[first.source_id],hero_scope="SELECTED_FILE",expected_index_revision=page.index_revision,hero_file=file)
        assert scope(replace(selected,path="outside.json")).status is ResultStatus.ERROR
        assert scope(v.images.roster[0].ref).data.scope_blocked
        listed=scope(selected).data
        assert len(listed.sources)==1 and listed.sources[0].path==selected.path
        plan=copy(C.PREVIEW,selections=(listed.sources[0].selection_id,)).data
        staged=copy(C.APPLY,plan_id=plan.plan_id,confirmed=True).data
        assert staged.outcome=="STAGED" and len(staged.drafts[0].files)==1 and not staged.registered
        assert staged.drafts[0].files[0].path==selected.path
        assert v.images.default_skin_id=="alpha_A" and all(x.png is not None for x in v.images.roster)
        picker=run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),source_types=(SourceType.LOCAL_MOD,),roster_preview=True)).data
        images=next(x.images for x in picker.items if x.record_ref==refs[first.source_id])
        assert [x.palette for x in images.roster if x.png is not None]==["A"]
        missing=detail(refs[second.source_id]).data
        assert missing.art_raw is None and missing.projection.art_ref is None
        assert missing.images.default_skin_id is None and missing.images.roster==()
        assert missing.skills[0].localized_name.status.value=="AMBIGUOUS"
        assert missing.skills[0].levels[0].effects[0].edge.resolution.value=="AMBIGUOUS"
        assert all(f.source_id==second.source_id for f in missing.context_files)
        assert detail(refs[first.source_id],types=(SourceType.BASE_GAME,)).status is ResultStatus.ERROR
        info.write_text(info.read_text(encoding="utf-8").replace(".launch 21",".launch 12"),encoding="utf-8")
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert detail(refs[first.source_id]).status is ResultStatus.ERROR
        assert file_read(selected).status is ResultStatus.ERROR
        assert scope(selected).status is ResultStatus.ERROR
    finally:
        s.close()
