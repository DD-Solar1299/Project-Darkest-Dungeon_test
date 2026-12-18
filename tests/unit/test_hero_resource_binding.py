"""I07 static binding of observed body/slot and local FX layouts."""
import struct
import zlib
from uuid import uuid4
import pytest
from dd_viewer.backend.index.store import IndexStore, StaleCursor
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus
from dd_viewer.shared.models.source_scope import SourceScope


def scope(root):
    root.mkdir()
    st=root.stat()
    return SourceScope(SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),0,SourceStatus.CANDIDATE),
                       root,root_identity=(st.st_dev,st.st_ino))


def put(s,path,raw):
    p=s.root/path
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(raw)
    return p


def png(w,h):
    chunk=b"IHDR"+struct.pack(">IIBBBBB",w,h,8,6,0,0,0)
    return b"\x89PNG\r\n\x1a\n"+struct.pack(">I",13)+chunk+struct.pack(">I",zlib.crc32(chunk)&0xffffffff)


def pair(s,stem,page="page.png",version=b"2.1.27"):
    put(s,stem+".skel",b"\x00"+bytes([len(version)+1])+version)
    put(s,stem+".atlas",(page+"\nsize: 16,8\nformat: RGBA8888\nregion\nrotate: false\nxy: 0,0\nsize: 16,8\n").encode())


def refresh(store,s,generation):
    assert IndexService(ScannerService(),ParserService(),store).refresh(s,expected_revision=0,generation=generation)[1]


def fixture(s):
    root="heroes/alpha"
    put(s,root+"/alpha.info.darkest",b"id_index: .index 1\ncombat_skill: .id hit .level 0")
    art=put(s,root+"/alpha.art.darkest",b'combat_skill: .id hit .anim attack .fx flash .targchestfx blood')
    pair(s,root+"/anim/alpha.sprite.attack")
    pair(s,root+"/fx/alpha.sprite.flash","flash.png")
    put(s,root+"/alpha_A/anim/page.png",png(16,8))
    put(s,root+"/alpha_B/anim/page.png",png(8,8))
    put(s,root+"/fx/flash.png",png(16,8))
    return art


def refs(store,s):
    return tuple(store.resolve(kind,key,s.ref.source_id).exact_ref for kind,key in
                 (("hero_class","alpha"),("combat_skill","hit")))


def test_same_source_art_slot_and_local_fx(tmp_path):
    s,other=scope(tmp_path/"s"),scope(tmp_path/"other")
    fixture(s)
    put(other,"heroes/alpha/alpha_C/anim/page.png",png(16,8))
    pair(other,"heroes/alpha/fx/alpha.sprite.blood")
    store=IndexStore()
    try:
        refresh(store,s,0);refresh(store,other,0)
        h,k=refs(store,s)
        def audit(slot):
            return store.audit_hero_skill_resources(h,k,slot=slot,expected_index_revision=store.revision)
        a=audit("A")
        assert a.status=="CANDIDATES_OBSERVED"
        assert a.art_ref.path.endswith("alpha.art.darkest")
        assert [x.status for x in a.candidates]==["STATIC_CANDIDATE","STATIC_CANDIDATE","LOCAL_SET_NOT_OBSERVED"]
        assert a.candidates[0].pages[0].ref.path=="heroes/alpha/alpha_A/anim/page.png"
        assert a.candidates[0].span.startswith("line:1:col:")
        b=audit("B").candidates[0]
        assert b.status=="INCOMPLETE" and b.pages[0].status=="SIZE_MISMATCH"
        assert audit("C").candidates[0].pages[0].status=="NOT_OBSERVED"
        with pytest.raises(ValueError):
            audit("../B")
    finally:
        store.close()


def test_art_change_and_stale_revision(tmp_path):
    s=scope(tmp_path/"s")
    art=fixture(s)
    store=IndexStore()
    try:
        refresh(store,s,0)
        h,k=refs(store,s)
        rev=store.revision
        art.write_bytes(b'combat_skill: .id hit .anim "../bad" .fx flash')
        refresh(store,s,1)
        with pytest.raises(StaleCursor):
            store.audit_hero_skill_resources(h,k,slot="A",expected_index_revision=rev)
        a=store.audit_hero_skill_resources(h,k,slot="A",expected_index_revision=store.revision)
        assert a.candidates[0].status=="UNSUPPORTED_TOKEN" and a.candidates[0].skel_path is None
        store.prepare(s,2)
        try:
            assert store.audit_hero_skill_resources(h,k,slot="A",expected_index_revision=store.revision).status=="STALE_OR_UNKNOWN"
        finally:
            store.abort(s,2)
    finally:
        store.close()


def test_mult_page_and_unsupported_header(tmp_path):
    s=scope(tmp_path/"s")
    fixture(s)
    stem="heroes/alpha/anim/alpha.sprite.attack"
    a=s.root/(stem+".atlas")
    a.write_bytes(a.read_bytes()+b"\nsecond.png\nsize: 16,8\n")
    store=IndexStore()
    try:
        refresh(store,s,0)
        h,k=refs(store,s)
        def body():
            return store.audit_hero_skill_resources(h,k,slot="A",expected_index_revision=store.revision).candidates[0]
        assert body().status=="INCOMPLETE" and len(body().pages)==2
        assert body().pages[1].status=="NOT_OBSERVED"
        put(s,"heroes/alpha/alpha_A/anim/second.png",png(16,8))
        refresh(store,s,1)
        assert body().status=="STATIC_CANDIDATE"
        put(s,stem+".skel",b"\x00\x072.1.25")
        refresh(store,s,2)
        assert body().status=="UNSUPPORTED_VERSION"
    finally:
        store.close()
