"""Synthetic identity/stat and XML binding; no real game acceptance."""
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.contracts.result import ResultStatus

def test_class_identity_stats_and_language(tmp_path):
    s=create_read_session()
    try:
        def run(c): return s.execute(c,lambda:False)
        def register(name,entries):
            root=tmp_path/name
            folder=root/"heroes"/"alpha"
            folder.mkdir(parents=True)
            file=folder/"alpha.info.darkest"
            file.write_text('resistances: .stun 0% .poison 60%\nweapon: .name "alpha_weapon_0" .atk 0% .dmg 6 12 .crit 3% .spd 1\narmour: .name "alpha_armour_0" .def 5% .prot 0 .hp 33 .spd 0\nid_index: .index 0\n',encoding="utf-8")
            loc=root/"localization"
            loc.mkdir()
            (loc/"sample.string_table.xml").write_text("<root>"+entries+"</root>",encoding="utf-8")
            p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
            ref=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
            return ref,file
        first,file=register("first",'<language id="english"><entry id="hero_class_name_alpha">First</entry></language><language id="french"><entry id="hero_class_name_alpha">Premier</entry></language>')
        second,_=register("second",'<language id="koreana"><entry id="hero_class_name_alpha">Second</entry></language>')
        third,_=register("third",'<language id="english"><entry id="hero_class_name_alpha">A</entry><entry id="hero_class_name_alpha">B</entry></language>')
        def listing(reference=None):
            filters={"reference_language":reference} if reference else {}
            return run(ReadCommand(R.VIEW_LIST,query=Query("hero_candidates","koreana",filters=filters,page_request=PageRequest(24)),
                source_types=(SourceType.LOCAL_MOD,))).data
        rows={r.candidate.info_ref.source_id:r for r in listing("french").items}
        a,b,c=(rows[x.source_id] for x in (first,second,third))
        assert a.record_ref.data_id=="alpha" and a.id_index=="0" and a.record_ref!=b.record_ref
        assert a.display_name=="Premier" and a.localized.fallback_step==1
        assert b.display_name=="Second" and b.localized.language=="koreana"
        assert c.localization_status=="AMBIGUOUS" and c.display_name=="alpha"
        stats={row[0]:row for row in a.stat_fields}
        assert stats["Max HP"][2]==("33",) and stats["DMG"][2]==("6","12")
        assert stats["Protection"][2]==("0",) and stats["Stun"][2]==("0%",)
        assert stats["Virtue Chance"][-1]=="UNVERIFIED_RULE"
        assert next(x for x in listing().items if x.candidate.info_ref.source_id==first.source_id).display_name=="First"
        # Unsupported/missing class-name data stays a distinct ID fallback.
        assert c.localized.entries and c.display_name==c.record_ref.data_id
        # Final set keeps same DataID from different sources distinct; ambiguous
        # localization cannot prove absence for an otherwise unmatched query.
        from dd_viewer.shared.models.preferences import Pin
        def full(text="",pins=()):
            return run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","koreana",text=text,
                filters={"pins":pins},page_request=PageRequest(24)),source_types=(SourceType.LOCAL_MOD,))).data
        pinned=full(pins=(Pin("hero.list",b.record_ref),))
        assert pinned.total==3 and pinned.items[0].record_ref==b.record_ref
        assert sum(row.pinned for row in pinned.items)==1
        unmatched=full("nonexistent")
        assert unmatched.total is None and unmatched.items==()
        old=a.record_ref
        file.write_text(file.read_text(encoding="utf-8").replace(".hp 33",".hp 34"),encoding="utf-8")
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        fresh=next(x for x in listing().items if x.candidate.info_ref.source_id==first.source_id)
        assert fresh.record_ref.record_id==old.record_id and fresh.record_ref.record_revision>old.record_revision
        assert run(ReadCommand(R.DETAIL,record_ref=old,source_types=(SourceType.LOCAL_MOD,))).status is ResultStatus.ERROR
    finally:
        s.close()
