"""T02-10 Data/Service boundary integration, synthetic sources only.

Use existing session and service entry points. Internal candidate operations
are exercised in a separate trusted fixture; never exposed to the UI here.
"""
import hashlib
from struct import pack
import zlib

from dd_viewer.bootstrap import create_read_session
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint
from dd_viewer.backend.index.protected_storage import IsolatedIndexStorage
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.localization import LocalizationService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.relations import RelationService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.search import SearchService
from dd_viewer.backend.services.common.source import SourceService
from dd_viewer.backend.settings.registration import RegistrationRepository
from dd_viewer.backend.settings.session_storage import SessionRegistrationStorage
from dd_viewer.shared.contracts.query import Query, PageRequest, ResolutionKind
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation as R
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.identity import SourceType


def put(root, path, raw):
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(raw)
    return file


def png():
    def chunk(kind, data):
        return pack(">I",len(data))+kind+data+pack(">I",zlib.crc32(kind+data)&0xffffffff)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\x00\x01\x02\x03"))+chunk(b"IEND",b"")


def fixture(root):
    prefix = "heroes/alpha/"
    info = put(root,prefix+"alpha.info.darkest",
        b'id_index: .index 1\nmode: .id human\nmode: .id beast\n'
        b'crit: .effects hit\ndeaths_door: .buffs sharp\n'
        b'combat_skill: .id strike .level 0 .launch 21 .target 12 .valid_modes human beast .effect hit .human_effects shift .beast_effects hit')
    put(root,prefix+"alpha.art.darkest",b'combat_skill: .id strike .anim attack .fx flash')
    put(root,prefix+"anim/alpha.sprite.attack.skel",b"\x00\x072.1.27")
    put(root,prefix+"anim/alpha.sprite.attack.atlas",b"page.png\nsize: 1,1\n")
    put(root,prefix+"alpha_A/anim/page.png",png())
    put(root,prefix+"alpha_A/alpha_portrait_roster.png",png())
    put(root,"effects/a.effects.darkest",b"effect: .name hit .buff_ids sharp\neffect: .name shift .riposte_effect hit")
    put(root,"shared/a.buffs.json",b'{"buffs":[{"id":"sharp","amount":0}]}')
    loc = put(root,"localization/a.string_table.xml",
        ('<root><language id="english"><entry id="hero_class_name_alpha">Alpha</entry>'
         '<entry id="combat_skill_name_alpha_strike">Strike</entry></language>'
         '<language id="koreana"><entry id="hero_class_name_alpha">알파</entry>'
         '<entry id="combat_skill_name_alpha_strike">타격</entry></language></root>').encode())
    return info,loc


def hashes(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def test_public_read_session_current_data_pipeline(tmp_path):
    root=tmp_path/"source"
    info,loc=fixture(root)
    original=hashes(root)
    decoy=tmp_path/"decoy"
    put(decoy,"effects/a.effects.darkest",b"effect: .name hit")
    session=create_read_session()
    try:
        def run(op,**kwargs):
            return session.execute(ReadCommand(op,**kwargs),lambda:False)
        def register(path,kind):
            p=run(R.PREVIEW,path=str(path),source_type=kind)
            assert p.status is ResultStatus.OK
            s=run(R.REGISTER,token=p.data.token,confirmed=True).data.refresh_ref
            assert refresh(s).status is ResultStatus.OK
            return s
        def refresh(source):
            return run(R.REFRESH,source_id=source.source_id,source_revision=source.source_revision,confirmed=True)
        source=register(root,SourceType.LOCAL_MOD)
        register(decoy,SourceType.USER_CUSTOM)
        types=(SourceType.LOCAL_MOD,)
        def listing():
            result=run(R.VIEW_LIST,query=Query("hero_list","koreana",page_request=PageRequest(24)),source_types=types)
            assert result.status in (ResultStatus.OK,ResultStatus.PARTIAL)
            return result.data
        page=listing()
        row=page.items[0]
        hero=row.record_ref
        assert hero.source_id==source.source_id and row.display_name=="알파"
        args=dict(record_ref=hero,expected_index_revision=page.index_revision,source_types=types)
        view=run(R.HERO_DETAIL,hero_language="koreana",**args)
        assert view.status is ResultStatus.PARTIAL
        assert view.data.runtime_status=="BLOCKED_A03" and view.data.art_status=="EXACT_SIBLING"
        assert view.data.detail.record.parsed_data["declared_references"]
        assert {item.edge.target_data_id for item in view.data.detail.related.items
                if item.edge.from_ref==hero}=={"hit","sharp"}
        skill=next(x for x in view.data.skills if x.data_id=="strike")
        assert skill.localized_name.entries[0].text=="타격"
        level=skill.levels[0]
        assert level.binding_status=="EXACT"
        assert sorted(x.edge.target_data_id for x in level.effects)==["hit","hit","shift"]
        assert all(x.other_ref.source_id==source.source_id for x in level.effects)
        # The static projection must not claim actual mode activation or calculation.
        assert view.data.mechanics.mode_selection_supported
        raw=run(R.HERO_FILE,hero_file=view.data.art_raw.file_ref,**args)
        assert raw.status in (ResultStatus.OK,ResultStatus.PARTIAL) and ".anim attack" in raw.data.text
        hit=run(R.SEARCH,query=Query("GLOBAL","english",text="hit"),source_types=types)
        assert hit.status is ResultStatus.OK
        effect=next(x.record_ref for x in hit.data.items if x.record_ref.entity_type=="effect")
        assert effect.source_id==source.source_id
        detail=run(R.DETAIL,record_ref=effect,expected_index_revision=page.index_revision,source_types=types)
        assert detail.status is ResultStatus.PARTIAL
        assert any(x.edge.target_data_id=="sharp" for x in detail.data.related.items)
        assert run(R.DETAIL,record_ref=effect,source_types=(SourceType.USER_CUSTOM,)).errors[0].code is ErrorCode.ACCESS_DENIED
        files=run(R.LOC_FILES,source_id=source.source_id,source_types=types)
        assert files.status is ResultStatus.OK
        loc_ref=files.data.items[0].file_ref
        diagnosis=run(R.LOC_DIAGNOSE,source_id=source.source_id,source_types=types,
            loc_file=loc_ref,expected_index_revision=files.data.index_revision,
            loc_source_language="english",loc_target_language="koreana")
        assert diagnosis.data.source_entries==diagnosis.data.target_entries==2
        skins=run(R.HERO_SKINS,**args)
        assert skins.status in (ResultStatus.OK,ResultStatus.PARTIAL)
        assert any(x.relative_folder.endswith("alpha_A") for x in skins.data.candidates)
        assert hashes(root)==original
        # Successful no-op publication invalidates old page revisions, not identities.
        assert refresh(source).status is ResultStatus.OK
        assert run(R.HERO_DETAIL,hero_language="koreana",**args).errors[0].code is ErrorCode.STALE_REVISION
        assert listing().items[0].record_ref==hero
        # Malformed verified data retains old snapshot; no fake successful refresh.
        raw_info=info.read_bytes()
        info.write_bytes(raw_info+b"\ncrit: .effects other")
        # Published as read in part (warning names the file); the hero is not shown as complete.
        assert refresh(source).status is ResultStatus.PARTIAL
        assert run(R.HERO_DETAIL,hero_language="koreana",record_ref=hero,
            expected_index_revision=listing().index_revision,source_types=types).status is not ResultStatus.OK
        info.write_bytes(raw_info)
        assert refresh(source).status is ResultStatus.OK
        assert listing().items[0].record_ref==hero
        assert hashes(root)==original
        assert run(R.REMOVE,source_id=source.source_id,source_revision=source.source_revision,confirmed=True).status is ResultStatus.OK
        assert run(R.DETAIL,record_ref=hero,source_types=types).errors[0].code is ErrorCode.ACCESS_DENIED
    finally:
        session.close()


def test_detached_recovery_reconnects_existing_services_and_internal_candidates(tmp_path):
    root=tmp_path/"source"
    fixture(root)
    original=hashes(root)
    registry=RegistrationRepository(SessionRegistrationStorage())
    source=SourceService(registry)
    scope,_=source.apply_selected(source.preview(root,SourceType.LOCAL_MOD),confirmed=True)
    sid=scope.ref.source_id
    store=IndexStore()
    try:
        index=IndexService(ScannerService(),ParserService(),store)
        assert index.refresh(scope,expected_revision=0,generation=0)[1]
        hero=store.resolve("hero_class","alpha",sid).exact_ref
        skill=store.resolve("combat_skill","strike",sid).exact_ref
        assert hero is not None and skill is not None
        revision=store.revision
        tree=store.inventory_children(scope,expected_index_revision=revision,limit=1)
        assert tree.status.value=="CURRENT" and tree.next_cursor is not None
        assert store.audit_hero_skill_resources(hero,skill,slot="A",expected_index_revision=revision).candidates[0].status=="STATIC_CANDIDATE"
        assert store.audit_record_localization(hero,languages=("koreana",),expected_index_revision=revision).languages[0].status=="UNIQUE"
        checkpoint,fp=encode_checkpoint(store.identity_checkpoint())
        with IsolatedIndexStorage() as disk:
            receipt=disk.publish(store,registry.snapshot(),expected_current=None)
            recovered,plan=disk.recover(receipt,registry.snapshot(),authority_checkpoint=checkpoint,authority_fingerprint=fp)
            try:
                adapter=IndexService(ScannerService(),ParserService(),recovered)
                assert recovered.resolve("hero_class","alpha",sid).kind is ResolutionKind.UNKNOWN
                assert recovered.inventory_children(scope,expected_index_revision=recovered.revision).status.value=="STALE"
                assert adapter.get_record(hero,allowed_sources=(sid,)).status is ResultStatus.PARTIAL
                assert plan.index_revision==recovered.revision
                generation=plan.items[0].next_generation
                assert adapter.refresh(scope,expected_revision=0,generation=generation)[1]
                current=recovered.revision
                assert current>revision
                assert adapter.get_record(hero,allowed_sources=(sid,),expected_index_revision=current).status is ResultStatus.OK
                assert adapter.get_record(hero,allowed_sources=(),expected_index_revision=current).errors[0].code is ErrorCode.ACCESS_DENIED
                assert adapter.get_record(hero,allowed_sources=(sid,),expected_index_revision=revision).errors[0].code is ErrorCode.STALE_REVISION
                assert recovered.resolve("combat_skill","strike",sid).exact_ref==skill
                hits=SearchService(adapter).search(Query("GLOBAL","english",text="strike"),allowed_sources=(sid,))
                assert hits.status is ResultStatus.OK and any(x.record_ref==skill for x in hits.data.items)
                loc,loc_revision=LocalizationService(recovered).resolve_indexed(sid,key="hero_class_name_alpha",selected="koreana")
                assert loc.entries[0].text=="알파" and loc_revision==current
                assert {x.target_data_id for x in RelationService(recovered).outgoing(hero)}=={"hit","sharp"}
                assert recovered.audit_hero_skill_resources(hero,skill,slot="A",expected_index_revision=current).candidates[0].status=="STATIC_CANDIDATE"
                assert recovered.audit_record_localization(hero,languages=("koreana",),expected_index_revision=current).languages[0].status=="UNIQUE"
                assert disk.inspect(receipt)==receipt
                assert hashes(root)==original
            finally:
                recovered.close()
    finally:
        store.close()
