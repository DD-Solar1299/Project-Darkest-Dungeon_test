"""Synthetic XML evidence only: no native dialogue grammar or event claims."""
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.localization import LocalizationStatus

def test_codex_exact_source_candidates_and_coverage(tmp_path):
    session=create_read_session()
    try:
        def run(c):return session.execute(c,lambda:False)
        def register(name,text):
            root=tmp_path/name
            hero=root/"heroes"/"alpha"
            hero.mkdir(parents=True)
            (hero/"alpha.info.darkest").write_text("id_index: .index 0\nmode: .id human .is_raid_default true\nmode: .id beast",encoding="utf-8")
            loc=root/"localization"
            loc.mkdir()
            xml=loc/"alpha.string_table.xml"
            xml.write_text(text,encoding="utf-8")
            p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
            src=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=src.source_id,source_revision=src.source_revision,confirmed=True)).status is ResultStatus.OK
            return src,xml
        first,xml=register("first",'<root><language id="english"><entry id="hero_class_name_alpha">Alpha</entry><entry id="sample_alpha_bark">English one</entry><entry id="sample_alpha_bark">English two</entry><entry id="sample_alphabet_bark">Wrong class token</entry><entry id="alpha_story">English story candidate</entry></language><language id="koreana"><entry id="sample_alpha_bark">한국어</entry></language></root>')
        second,_=register("second",'<root><language id="english"><entry id="sample_alpha_bark">OTHER SOURCE</entry></language></root>')
        def page():
            return run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),source_types=(SourceType.LOCAL_MOD,))).data
        p=page()
        ref=next(x.record_ref for x in p.items if x.record_ref.source_id==first.source_id)
        def codex(language="english",revision=p.index_revision,hero=ref,types=(SourceType.LOCAL_MOD,)):
            return run(ReadCommand(R.HERO_CODEX,record_ref=hero,expected_index_revision=revision,hero_language=language,source_types=types))
        result=codex()
        assert result.status is ResultStatus.PARTIAL
        report=result.data
        assert report.hero_ref==ref and report.index_revision==p.index_revision
        assert report.registered_names==() and report.text_status=="CANDIDATES_OBSERVED"
        rows={row.key:row for row in report.text_candidates}
        assert set(rows)=={"sample_alpha_bark","alpha_story"}
        row=rows["sample_alpha_bark"]
        assert row.category=="UNCLASSIFIED" and row.association=="UNVERIFIED_KEY_TOKEN_CANDIDATE"
        assert row.value.status is LocalizationStatus.OK
        assert tuple(e.text for e in row.value.entries)==("English one","English two")
        assert tuple(e.occurrence for e in row.value.entries)==(0,1)
        assert all(e.file_ref.source_id==first.source_id for e in row.value.entries)
        korean={r.key:r for r in codex("koreana").data.text_candidates}
        assert korean["sample_alpha_bark"].value.entries[0].text=="한국어"
        assert korean["alpha_story"].value.language=="english" and korean["alpha_story"].value.fallback_step==1
        assert report.journal_status=="UNVERIFIED_MAPPING" and report.special_event_status=="UNSUPPORTED_SCHEMA"
        assert report.relationship_status=="UNSUPPORTED_APP_RELATION_STORE"
        assert report.mechanics.discovery_status=="OBSERVED"
        ordinary=run(ReadCommand(R.HERO_DETAIL,record_ref=ref,expected_index_revision=p.index_revision,hero_language="english",source_types=(SourceType.LOCAL_MOD,))).data
        assert ordinary.mechanics==report.mechanics
        assert codex(types=(SourceType.BASE_GAME,)).status is ResultStatus.ERROR
        before=xml.read_bytes()
        assert codex().data==report and xml.read_bytes()==before
        xml.write_bytes(before.replace(b"English one",b"Revised"))
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert codex().status is ResultStatus.ERROR
        current=page()
        fresh=next(x.record_ref for x in current.items if x.record_ref.source_id==first.source_id)
        assert codex(revision=current.index_revision,hero=fresh).status is ResultStatus.PARTIAL
    finally:session.close()
