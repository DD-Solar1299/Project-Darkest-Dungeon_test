"""Synthetic I06 exact key audit and derived occurrence integrity."""
import hashlib
from uuid import uuid4

import pytest

from dd_viewer.backend.index.store import IndexStore, StaleCursor
from dd_viewer.backend.index.persistence import capture_index_backup, verify_index_backup, InvalidIndexBackup
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.localization import LocalizationService
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus, Fingerprint
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.localization import LocalizationStatus


def scope(root):
    root.mkdir()
    st = root.stat()
    return SourceScope(SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),0,SourceStatus.CANDIDATE),
                       root,root_identity=(st.st_dev,st.st_ino))


def put(s,path,raw):
    f=s.root/path
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_text(raw,encoding="utf-8")
    return f


def refresh(store,s,generation):
    assert IndexService(ScannerService(),ParserService(),store).refresh(s,expected_revision=0,generation=generation)[1]


def ref(store,s,kind,key):
    value=store.resolve(kind,key,s.ref.source_id).exact_ref
    assert value is not None
    return value


def test_multilingual_audit_exact_keys_fallback_and_occurrences(tmp_path):
    s,other=scope(tmp_path/"s"),scope(tmp_path/"other")
    put(s,"heroes/alpha/alpha.info.darkest","id_index: .index 1\ncombat_skill: .id hit .level 0")
    put(s,"heroes/beta/beta.info.darkest","id_index: .index 2")
    put(s,"a.entries.trinkets.json",'{"entries":[{"id":"t","buffs":[]}]}')
    key="hero_class_name_alpha"
    xml=put(s,"localization/a.string_table.xml",
        '<root><language id="English"><entry id="'+key+'">Alpha</entry>'
        '<entry id="combat_skill_name_alpha_hit">Hit</entry><entry id="chosen">Item</entry>'
        '<entry id="bark">One</entry><entry id="bark">Two</entry></language>'
        '<language id="koreana"><entry id="'+key+'"> </entry><entry id="combat_skill_name_alpha_hit">타격</entry>'
        '<entry id="chosen">하나</entry><entry id="chosen">둘</entry></language>'
        '<language id="french"><entry id="Other">Autre</entry></language></root>')
    put(other,"localization/a.string_table.xml",'<root><language id="french"><entry id="'+key+'">Foreign</entry></language></root>')
    store=IndexStore()
    try:
        refresh(store,s,0)
        refresh(store,other,0)
        hero=ref(store,s,"hero_class","alpha")
        skill=ref(store,s,"combat_skill","hit")
        trinket=ref(store,s,"trinket","t")
        def audit(origin,**kwargs):
            return store.audit_record_localization(origin,languages=("ENGLISH","koreana","french","german"),
                expected_index_revision=store.revision,**kwargs)
        r=audit(hero)
        assert r.key==key and r.association=="HERO_NAME_PATTERN_CANDIDATE" and r.coverage_complete
        assert [x.status for x in r.languages]==["UNIQUE","EMPTY","MISSING_KEY","LANGUAGE_NOT_OBSERVED"]
        assert r.languages[0].entries[0].language_raw=="English"
        assert r.languages[1].empty_count==1 and r.languages[1].entries[0].text==" "
        assert audit(skill,hero=hero).languages[1].entries[0].text=="타격"
        assert audit(skill,hero=ref(store,s,"hero_class","beta")).key is None
        assert audit(trinket).association=="UNSUPPORTED_PATTERN"
        chosen=audit(trinket,explicit_key="chosen",limit=1)
        assert chosen.association=="CALLER_KEY_CANDIDATE"
        assert chosen.languages[1].status=="MULTIPLE_OCCURRENCES"
        assert chosen.languages[1].occurrence_count==2 and chosen.languages[1].truncated
        assert audit(trinket,explicit_key="Chosen").languages[0].status=="MISSING_KEY"
        service=LocalizationService(store)
        display,_=service.resolve_indexed(s.ref.source_id,key="bark",selected="koreana")
        assert display.status is LocalizationStatus.OK and display.fallback_step==1
        assert [e.text for e in display.entries]==["One","Two"]
        # Name audit never counts English display fallback as a Korean translation.
        assert r.languages[2].occurrence_count==0
        original=xml.read_bytes()
        put(s,"localization/b.string_table.xml",'<root><language id="english"><entry id="'+key+'">Again</entry></language></root>')
        old_revision=store.revision
        refresh(store,s,1)
        assert audit(hero).languages[0].status=="AMBIGUOUS_FILES"
        with pytest.raises(StaleCursor):
            store.audit_record_localization(hero,languages=("english",),expected_index_revision=old_revision)
        assert xml.read_bytes()==original
    finally:
        store.close()


def test_incomplete_binary_coverage_and_stale_origin(tmp_path):
    s=scope(tmp_path/"s")
    hero_file=put(s,"heroes/alpha/alpha.info.darkest","id_index: .index 1")
    put(s,"localization/a.string_table.xml",'<root><language id="english"><entry id="hero_class_name_alpha">Alpha</entry></language></root>')
    binary=put(s,"localization/b.loc2","unsupported")
    store=IndexStore()
    try:
        refresh(store,s,0)
        hero=ref(store,s,"hero_class","alpha")
        def audit():
            return store.audit_record_localization(hero,languages=("english","koreana"),expected_index_revision=store.revision)
        value=audit()
        assert not value.coverage_complete
        assert [x.status for x in value.languages]==["UNKNOWN","UNKNOWN"]
        assert value.languages[0].occurrence_count==1
        assert value.languages[1].occurrence_count==0
        binary.unlink()
        refresh(store,s,1)
        assert audit().languages[0].status=="UNIQUE"
        store.prepare(s,2)
        try:
            assert audit().languages[0].status=="STALE"
            assert audit().languages[0].occurrence_count is None
        finally:
            store.abort(s,2)
        hero_file.write_text("id_index: .index 2",encoding="utf-8")
        refresh(store,s,3)
        assert audit().languages[0].status=="STALE"
    finally:
        store.close()


@pytest.mark.parametrize("mutation",[
    "UPDATE localization_entries SET text='forged'",
    "DELETE FROM localization_entries",
    "UPDATE localization_entries SET occurrence=occurrence+9",
    "DELETE FROM localization_files",
])
def test_localization_backup_rejects_derived_drift(tmp_path,mutation):
    s=scope(tmp_path/"s")
    put(s,"localization/a.string_table.xml",'<root><language id="english"><entry id="k">one</entry><entry id="k">two</entry></language></root>')
    store,modified=IndexStore(),IndexStore()
    try:
        refresh(store,s,0)
        backup=capture_index_backup(store)
        modified._db.deserialize(backup.image)
        modified._db.execute(mutation)
        modified._db.commit()
        changed=modified._db.serialize()
        args=dict(checkpoint=backup.checkpoint,expected_checkpoint_fingerprint=backup.checkpoint_fingerprint,
                  minimum_index_revision=backup.index_revision)
        with pytest.raises(InvalidIndexBackup,match="localization (occurrence|inventory) mismatch|SQLite foreign key check failed"):
            verify_index_backup(changed,expected_image_fingerprint=Fingerprint(hashlib.sha256(changed).hexdigest()),**args)
        assert verify_index_backup(backup.image,expected_image_fingerprint=backup.image_fingerprint,**args)==backup.table_counts
    finally:
        modified.close()
        store.close()
