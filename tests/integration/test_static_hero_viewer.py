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
            if art:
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
        missing=detail(refs[second.source_id]).data
        assert missing.art_raw is None and missing.projection.art_ref is None
        assert all(f.source_id==second.source_id for f in missing.context_files)
        assert detail(refs[first.source_id],types=(SourceType.BASE_GAME,)).status is ResultStatus.ERROR
        info.write_text(info.read_text(encoding="utf-8").replace(".launch 21",".launch 12"),encoding="utf-8")
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert detail(refs[first.source_id]).status is ResultStatus.ERROR
    finally:
        s.close()
