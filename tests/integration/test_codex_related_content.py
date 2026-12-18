"""Actual in-memory index and relation integration; synthetic authored definitions."""
import json
import pytest
from dd_viewer.bootstrap import create_read_session
from dd_viewer.backend.services.common.codex_related import inspect_related_content
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

def test_codex_related_exact_class_scope_and_unresolved(tmp_path):
    session=create_read_session()
    try:
        def run(command):return session.execute(command,lambda:False)
        def register(folder):
            root=tmp_path/folder
            def write(path,value):
                p=root/path
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(value if isinstance(value,str) else json.dumps(value),encoding="utf-8")
                return p
            for n,key in enumerate(("alpha","beta")):
                write(f"heroes/{key}/{key}.info.darkest",f"id_index: .index {n}")
            entries=write("trinkets/sample.entries.trinkets.json",{"entries":[
                {"id":"only_alpha","hero_class_requirements":["alpha"],"buffs":["missing_buff"],"set_id":"pair"},
                {"id":"shared","hero_class_requirements":["alpha","beta"],"buffs":[]},
                {"id":"only_beta","hero_class_requirements":["beta"],"buffs":[]},
                {"id":"general","hero_class_requirements":[],"buffs":[]},
                {"id":"alpha_by_name_only","buffs":[]}]})
            write("trinkets/sample.sets.trinkets.json",{"sets":[{"id":"pair","buffs":[]}]})
            preview=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
            source=run(ReadCommand(R.REGISTER,token=preview.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=source.source_id,source_revision=source.source_revision,confirmed=True)).status is ResultStatus.OK
            return source,entries
        first,entries=register("first")
        second,_=register("second")
        types=(SourceType.LOCAL_MOD,)
        page=run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),source_types=types)).data
        hero=next(x.record_ref for x in page.items if x.record_ref.source_id==first.source_id and x.record_ref.data_id=="alpha")
        # Inspect the actual composed A04/A08 services before integrating the
        # projection into the public Codex route. No production private access.
        service=session._viewer
        allowed=(first.source_id,second.source_id)
        result=service.get_static_hero(hero,allowed_sources=allowed,expected_index_revision=page.index_revision,language="english",reference=None,scopes=())
        assert result.status in (ResultStatus.OK,ResultStatus.PARTIAL)
        def inspect(cancelled=lambda:False):
            return inspect_related_content(service._index,service._relations,result.data,allowed,result.revision,"english",cancelled)
        before=entries.read_bytes()
        report=inspect()
        public=run(ReadCommand(R.HERO_CODEX,record_ref=hero,expected_index_revision=page.index_revision,
            hero_language="english",source_types=types))
        assert public.status is ResultStatus.PARTIAL and public.data.related_content==report
        assert public.data.related_content_status==report.coverage
        assert report.hero_ref==hero and report.index_revision==page.index_revision
        by_id={x.data_id:x for x in report.entries}
        assert set(by_id)=={"only_alpha","shared","pair","missing_buff"}
        assert by_id["only_alpha"].classification=="EXCLUSIVE_DECLARATION"
        assert by_id["shared"].classification=="RELATED_DECLARATION"
        assert by_id["only_alpha"].evidence[0].span=="entries[0].hero_class_requirements[0]"
        assert by_id["only_alpha"].evidence[0].raw_value=="alpha"
        assert by_id["pair"].classification=="RELATED_DECLARATION"
        assert by_id["pair"].path==(hero,by_id["only_alpha"].ref,by_id["pair"].ref)
        assert len(by_id["pair"].evidence)==2
        detail=run(ReadCommand(R.DETAIL,record_ref=by_id["only_alpha"].ref,expected_index_revision=page.index_revision,source_types=types))
        assert detail.status in (ResultStatus.OK,ResultStatus.PARTIAL) and detail.data.record.ref==by_id["only_alpha"].ref
        assert by_id["missing_buff"].ref is None
        assert by_id["missing_buff"].classification=="UNRESOLVED_REFERENCE"
        assert all(x.ref is None or x.ref.source_id==first.source_id for x in report.entries)
        assert report.coverage=="ANALYSIS_PARTIAL" and "monster" in report.unsupported_categories
        assert entries.read_bytes()==before and inspect()==report
        with pytest.raises(InterruptedError):inspect(lambda:True)
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        with pytest.raises(ValueError,match="revision changed"):inspect()
    finally:
        session.close()
