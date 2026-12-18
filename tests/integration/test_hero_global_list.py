"""Full-set filtering/order before page, source-exact preferences, no physical writes."""
from dd_viewer.bootstrap import create_read_session,create_preferences
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.preferences import Pin,FavoriteKind,FavoriteTarget

def test_full_set_order_search_pin_and_cursor(tmp_path):
    s=create_read_session()
    try:
        def run(c): return s.execute(c,lambda:False)
        root=tmp_path/"mod"
        for i in range(102):
            key=f"hero_{i:03}"
            folder=root/"heroes"/key
            folder.mkdir(parents=True)
            hp="" if i==0 else f" .hp {i-1}"
            (folder/(key+".info.darkest")).write_text(
                f'id_index: .index {i}\narmour: .name "{key}_armour_0"{hp}\n',encoding="utf-8")
        loc=root/"localization"
        loc.mkdir()
        (loc/"names.string_table.xml").write_text('<root><language id="english"><entry id="hero_class_name_hero_101">Aardvark</entry></language><language id="koreana"><entry id="hero_class_name_hero_101">가나다</entry></language></root>',encoding="utf-8")
        candidate=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
        ref=run(ReadCommand(R.REGISTER,token=candidate.token,confirmed=True)).data.refresh_ref
        assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
        favorites,_=create_preferences(RouteRegistry(enabled_routes=("hero.list",)))
        def query(sort="name",text="",cursor=None,types=(SourceType.LOCAL_MOD,),lang="english"):
            snap=favorites.snapshot().data
            return run(ReadCommand(R.VIEW_LIST,query=Query("hero_list",lang,text=text,sort=(sort,),
                filters={"pins":snap.pins,"preference_revision":snap.revision},page_request=PageRequest(1,cursor)),
                source_types=types))
        first=query()
        assert first.data.total==102 and first.data.items[0].display_name=="Aardvark"
        assert query(text="가나다",lang="koreana").data.total==1
        assert query(text="AARDVARK",lang="koreana").data.total==1
        assert query("hp").data.items[0].record_ref.data_id=="hero_001"
        assert query("-hp").data.items[0].record_ref.data_id=="hero_101"
        bottom=query(text="hero_100").data.items[0]
        pin=Pin("hero.list",bottom.record_ref)
        assert favorites.set_pin(pin,True,expected_revision=0).status is ResultStatus.OK
        assert query().data.items[0].record_ref==bottom.record_ref
        assert query().data.items[0].pinned
        assert query(text="Aardvark").data.items[0].display_name=="Aardvark"
        assert query(types=(SourceType.BASE_GAME,)).data.total==0
        assert query(cursor=first.data.next_cursor).status is ResultStatus.ERROR
        target=FavoriteTarget(FavoriteKind.RECORD,record_ref=bottom.record_ref)
        assert favorites.add(target,expected_revision=1).status is ResultStatus.OK
        assert favorites.set_pin(pin,False,expected_revision=2).status is ResultStatus.OK
        assert favorites.list(FavoriteKind.RECORD).data[0].target==target
        assert query().data.items[0].display_name=="Aardvark"
        assert query("hp",text="hero_000").data.total==1
        # With known zero and missing, missing sorts last in both directions.
        assert query("hp",text="hero_00").data.items[0].record_ref.data_id=="hero_001"
    finally:
        s.close()
