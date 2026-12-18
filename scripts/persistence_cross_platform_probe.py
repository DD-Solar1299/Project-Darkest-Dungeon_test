"""ENV-10 I08/I11/I05/B03 test-only portable persistence matrix.
Uses existing owner candidates. No production import, root activation, permissions,
or game data. Fresh private fixture roots only; never rebind a real source.
"""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import runpy
import tempfile
from uuid import UUID, uuid4
import sqlite3

from dd_viewer.backend.index.checkpoint_codec import decode_checkpoint, encode_checkpoint
from dd_viewer.backend.index.persistence import (capture_index_backup, verify_index_backup,
    restore_index_candidate, migrate_identity_checkpoint, InvalidIndexBackup)
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.io_readonly import checked_path
from dd_viewer.shared.models.identity import Fingerprint, SourceRef, SourceType, SourceStatus, RecordRef
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.contracts.query import ResolutionKind
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.workspace import WorkspaceFile, WorkspaceOrigin, WorkspaceSnapshot, WorkspaceRef
from dd_viewer.shared.models.transaction import CurrentPointer, CommitPlan, JournalEntry, CommitReceipt, JournalState as S
from dd_viewer.backend.workspace.durable_metadata import encode_metadata, decode_metadata
from dd_viewer.backend.workspace.durable_staging import IsolatedDiskStaging
from dd_viewer.shared.models.skin_config import SkinConfig, SavedHero, SavedSource, encode_config, config_path, read_committed_config, inspect_restore
from dd_viewer.backend.settings.durable_preferences import IsolatedPreferencesStorage
from dd_viewer.backend.settings.preferences_codec import encode_preferences, decode_preferences, preference_schema
from dd_viewer.backend.services.common.settings import SettingsService
from dd_viewer.backend.services.common.favorites import FavoriteService
from dd_viewer.shared.models.preferences import SettingsSnapshot, SettingsPatch, FavoriteTarget, FavoriteKind, Pin
from dd_viewer.shared.models.hero_build import BuildSelection, StatOverride
from dd_viewer.shared.models.build_library import BuildDraft, UserHeroMetadata, ReferenceIssue
from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationDraft, RegisteredRelationKind, RegisteredRelation, RegisteredRelationLibrary
from dd_viewer.shared.models.registration import RegistrationSnapshot

OWNERS=("settings","favorites","build_library","registered_relations","comic_library")
DEFAULT=SettingsSnapshot(game_language="koreana")
SOURCE_BYTES=b"effect: .name hit"
def digest(b): return Fingerprint(sha256(b).hexdigest())
def canon(v): return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
def put(root,p,b):
    f=root/p
    f.parent.mkdir(parents=True,exist_ok=True)
    with f.open("xb") as stream: stream.write(b)
def read(root,p): return (root/p).read_bytes()
def reject(fn):
    try: fn()
    except (ValueError, OSError, TypeError): return
    raise AssertionError("invalid candidate accepted")
def scope_at(path,ref):
    path.mkdir()
    (path/"a.effects.darkest").write_bytes(SOURCE_BYTES)
    st=path.stat()
    return SourceScope(ref,path,root_identity=(st.st_dev,st.st_ino))
def refresh(store,scope,g):
    assert IndexService(ScannerService(),ParserService(),store).refresh(scope,expected_revision=scope.ref.source_revision,generation=g)[1]
def args_for(image,cp,minrev):
    return dict(expected_image_fingerprint=digest(image),checkpoint=cp,
        expected_checkpoint_fingerprint=digest(cp),minimum_index_revision=minrev)
def copied(root,target,prefix):
    for file in sorted(root.iterdir()):
        if file.name.startswith(prefix):
            assert file.is_file() and not file.is_symlink()
            put(target,file.name,file.read_bytes())
def workspace_stage(out,source,record,hero,indexrev):
    uid,pid,fid,cid=uuid4(),uuid4(),uuid4(),uuid4()
    fref=FileRef("a.effects.darkest",source=source.source_type,source_id=source.source_id,
                 exists=True,fingerprint=digest(SOURCE_BYTES))
    origin=WorkspaceOrigin(source,fref,record)
    previous=None
    with IsolatedDiskStaging() as disk:
        for rev in (0,1):
            config=SkinConfig(uid,pid,None if rev==0 else 0,rev,"한글 스킨 구성",
                    (SavedHero(hero,indexrev,(SavedSource(source,"a"*64),),(),()),))
            files=(WorkspaceFile(fid,"effects/한글.effects.darkest",SOURCE_BYTES+b"\r\n"+str(rev).encode(),origin),
                   WorkspaceFile(cid,config_path(pid),encode_config(config)))
            snap=WorkspaceSnapshot(WorkspaceRef(uid,rev),None if rev==0 else 0,uuid4(),files)
            pointer=CurrentPointer(snap.ref,snap.transaction_id,snap.fingerprint)
            plan=CommitPlan(uuid4(),snap.transaction_id,uid,previous,rev,digest(b"draft"+bytes([rev])),
                            pointer,indexrev,"synthetic")
            receipt=disk.publish_fixture(JournalEntry(plan,S.PREPARED,uuid4()),snap)
            assert receipt.saved and receipt.state is S.INDEX_PENDING
            assert disk.inspect(snap.transaction_id) is S.INDEX_PENDING
            previous=receipt.committed
        for file in sorted(disk._root.iterdir()):
            assert file.is_file() and file.suffix==".json"
            put(out,"workspace/"+file.name,file.read_bytes())
    return {"workspace_id":str(uid),"plan_id":str(pid),"file_id":str(fid),"config_id":str(cid),
            "source_id":str(source.source_id),"root_ref":str(source.root_ref),
            "record_id":str(record.record_id),"record_revision":record.record_revision,
            "hero_id":str(hero.record_id),"source_revision":source.source_revision}
def preference_stage(out,record,hero,retired,indexrev):
    test=runpy.run_path("tests/integration/test_i11_durable_preferences.py")
    with IsolatedPreferencesStorage(DEFAULT) as store:
        service=SettingsService(store)
        fav=FavoriteService(store,menu_routes=("home",))
        assert service.apply(SettingsPatch(0,(("theme","light"),("ui_language","koreana"),("history_enabled",False)))).data.revision==1
        assert fav.add(FavoriteTarget(FavoriteKind.RECORD,record_ref=record),expected_revision=0).data.revision==1
        assert fav.set_pin(Pin("hero.list",hero),True,expected_revision=1).data.revision==2
        build=BuildDraft("한글 구성",hero,BuildSelection(3,direct_mode=True,
            overrides=(StatOverride("Max HP",("22",)),)),indexrev,
            (ReferenceIssue(hero,"missing on destination"),))
        assert service.save_build(build,expected_revision=0,confirmed=True).data.revision==1
        assert service.save_hero_metadata(UserHeroMetadata(hero,primary=("딜러",),tags=("한글",)),expected_revision=1,confirmed=True).data.revision==2
        relation=RegisteredRelation(uuid4(),0,RegisteredRelationDraft(hero,test["hero"]("two"),
            RegisteredRelationKind.USER,"Fixture","Description","User evidence"))
        store.replace_registered_relations(store.registered_relations(),RegisteredRelationLibrary(1,(relation,)))
        comic=service.stage_comic(test["_comic"](hero),expected_revision=0,confirmed=True)
        assert not comic.data.display_allowed
        expected={}
        for owner in OWNERS:
            before=store._load(owner)
            raw=store._current(owner).read_bytes()
            assert preference_schema(owner,raw)==1
            put(out,"legacy/"+owner+".json",raw)
            preview=store.preview_migration_fixture(owner)
            try:
                store.apply_migration_fixture(owner,preview,confirm=lambda _:False)
            except PermissionError: pass
            else: raise AssertionError("migration without confirmation")
            receipt=store.apply_migration_fixture(owner,preview,confirm=lambda _:True)
            assert receipt.revision==before.revision+1
            assert store._load(owner)==replace(before,revision=before.revision+1)
            assert preference_schema(owner,store._current(owner).read_bytes())==2
            expected[owner]={"before":before.revision,"after":receipt.revision}
            for f in sorted(store._root.iterdir()):
                if f.name==owner+".json" or f.name.startswith(owner+"-") or f.name==owner+".retention.json":
                    assert f.is_file() and f.suffix==".json"
                    put(out,"preferences/"+f.name,f.read_bytes())
        # Existing registration is intentionally platform-bound. No actual path
        # or local root identity is transferred; tombstones only in this fixture.
        reg=RegistrationSnapshot(2,(),(retired,))
        put(out,"registration.json",encode_preferences("registration",reg))
        return expected
def emit(out):
    out.mkdir()
    with tempfile.TemporaryDirectory(prefix="dd-migration-source-") as tmp:
        root=checked_path(Path(tmp),directory=True)
        active=scope_at(root/"active",SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),0,SourceStatus.CANDIDATE))
        retired=scope_at(root/"retired",SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),0,SourceStatus.CANDIDATE))
        store=IndexStore()
        try:
            refresh(store,active,0);refresh(store,retired,0)
            ref=store.resolve("effect","hit",active.ref.source_id).exact_ref
            assert ref is not None
            legacy=store.identity_checkpoint()
            assert legacy.schema_version==1
            put(out,"index/checkpoint-v1.json",encode_checkpoint(legacy)[0])
            store.retire(retired,expected_index_revision=store.revision,expected_generation=0)
            backup=capture_index_backup(store)
            assert len(backup.table_counts)==11
            put(out,"index/index.sqlite",backup.image)
            put(out,"index/checkpoint-v2.json",backup.checkpoint)
            hero=RecordRef("hero_class",uuid4(),"fixture_hero",active.ref.source_type,active.ref.source_id,record_revision=2)
            expected=workspace_stage(out,active.ref,ref,hero,backup.index_revision)
            expected["preferences"]=preference_stage(out,ref,hero,retired.ref.source_id,backup.index_revision)
            expected.update(index_revision=backup.index_revision,retired_source_id=str(retired.ref.source_id),
                            table_counts=[list(x) for x in backup.table_counts],platform=os.name)
            assert active.root.joinpath("a.effects.darkest").read_bytes()==SOURCE_BYTES
            assert retired.root.joinpath("a.effects.darkest").read_bytes()==SOURCE_BYTES
        finally: store.close()
    entries={p.relative_to(out).as_posix():{"bytes":p.stat().st_size,"sha256":digest(p.read_bytes()).digest}
             for p in sorted(out.rglob("*")) if p.is_file()}
    put(out,"fixture-manifest.json",canon({"schema":1,"fixture_only":True,"expected":expected,"files":entries}))
    print("Emitted",len(entries),"synthetic artifacts",platform.platform())
def verify_tree(root):
    raw=read(root,"fixture-manifest.json")
    m=json.loads(raw)
    assert canon(m)==raw and m["schema"]==1 and m["fixture_only"] is True
    assert set(m)=={"schema","fixture_only","expected","files"}
    actual={p.relative_to(root).as_posix():{"bytes":p.stat().st_size,"sha256":digest(p.read_bytes()).digest}
            for p in sorted(root.rglob("*")) if p.is_file() and p.name!="fixture-manifest.json"}
    assert actual==m["files"]
    return m["expected"]
def verify_workspace(root,e):
    # Copy exact generated record files to a new private fixture root. No
    # imported host locator or production grant. Readback only.
    with IsolatedDiskStaging() as disk:
        for p in sorted((root/"workspace").iterdir()):
            assert p.is_file() and p.suffix==".json"
            put(disk._root,p.name,p.read_bytes())
        current=decode_metadata(read(disk._root,"current.json"),CurrentPointer)
        assert str(current.ref.workspace_id)==e["workspace_id"] and current.ref.revision==1
        snapshots=[]
        for path in sorted(disk._root.glob("snapshot-*.json")):
            raw=path.read_bytes()
            snap=decode_metadata(raw,WorkspaceSnapshot)
            assert encode_metadata(snap)==raw
            journal=decode_metadata(disk._path("journal",snap.transaction_id).read_bytes(),JournalEntry)
            receipt=decode_metadata(disk._path("receipt",snap.transaction_id).read_bytes(),CommitReceipt)
            assert receipt.saved and receipt.committed==journal.plan.proposed
            assert receipt.committed.manifest_fingerprint==snap.fingerprint
            if snap.transaction_id==current.transaction_id:
                assert disk.inspect(snap.transaction_id) is S.INDEX_PENDING
            else:
                assert disk._previous_evidence(receipt.committed)==(snap,journal,receipt)
            f=next(f for f in snap.files if str(f.file_id)==e["file_id"])
            assert f.origin is not None and str(f.origin.source_ref.source_id)==e["source_id"]
            assert str(f.origin.source_ref.root_ref)==e["root_ref"] and f.origin.source_ref.source_revision==e["source_revision"]
            assert str(f.origin.record_ref.record_id)==e["record_id"] and f.origin.record_ref.record_revision==e["record_revision"]
            assert f.origin.file_ref.fingerprint==digest(SOURCE_BYTES)
            assert f.content==SOURCE_BYTES+b"\r\n"+str(snap.ref.revision).encode()
            config=read_committed_config(snap,UUID(e["plan_id"])).config
            assert config is not None and not config.export_allowed
            assert str(config.heroes[0].hero.record_id)==e["hero_id"]
            assert inspect_restore(config,snap.ref.workspace_id,()).status=="RESTORE_RECHECK_REQUIRED"
            assert any(str(f.file_id)==e["config_id"] and f.content==encode_config(config) for f in snap.files)
            reject(lambda:decode_metadata(raw+b" ",WorkspaceSnapshot))
            snapshots.append(snap)
        old,new=sorted(snapshots,key=lambda x:x.ref.revision)
        assert old.parent_revision is None and new.parent_revision==0
        assert current.manifest_fingerprint==new.fingerprint and current.transaction_id==new.transaction_id
        assert old.ref.workspace_id==new.ref.workspace_id
    return "PASS_2_REVISIONS"
def verify_preferences(root,e):
    # Only synthetic transferable collections. Local registration, default
    # envelope, and physical root identity are initialized on destination.
    with IsolatedPreferencesStorage(DEFAULT) as store:
        for p in sorted((root/"preferences").iterdir()):
            assert p.is_file() and p.suffix==".json" and any(p.name==k+".json" or p.name.startswith(k+"-") or p.name==k+".retention.json" for k in OWNERS)
            dest=store._root/p.name
            if dest.exists():
                assert dest.name in {k+".json" for k in OWNERS}|{k+".retention.json" for k in OWNERS}
                dest.unlink()
            put(store._root,p.name,p.read_bytes())
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as other:
            for owner in OWNERS:
                old_raw=read(root,"legacy/"+owner+".json")
                new_raw=read(root,"preferences/"+owner+".json")
                old,new=decode_preferences(owner,old_raw),decode_preferences(owner,new_raw)
                assert preference_schema(owner,old_raw)==1 and preference_schema(owner,new_raw)==2
                assert encode_preferences(owner,old,schema=1)==old_raw
                assert encode_preferences(owner,new,schema=2)==new_raw
                assert new==replace(old,revision=old.revision+1)
                assert old.revision==e["preferences"][owner]["before"] and new.revision==e["preferences"][owner]["after"]
                assert other._load(owner)==new
                reject(lambda:decode_preferences(owner,new_raw+b" "))
                reject(lambda:decode_preferences(owner,canon([[99,owner,{}],"0"*64])))
            assert other.settings().ui_language=="koreana" and not other.settings().history_enabled
            assert str(other.favorites().entries[0].target.record_ref.record_id)==e["record_id"]
            assert str(other.favorites().pins[0].record_ref.record_id)==e["hero_id"]
            assert other.build_library().records[0].draft.dependency_status=="UNRESOLVED"
            assert not other.build_library().records[0].execution_allowed
            assert other.build_library().metadata[0].tags==("한글",)
            assert other.registered_relations().records[0].authority=="USER_REGISTERED_UNVERIFIED"
            assert not SettingsService(other).comic_lookup(other.build_library().records[0].draft.hero_ref).data.display_allowed
            assert other.history()==()
            assert other.registration_repository_fixture().snapshot().revision==0
    raw=read(root,"registration.json")
    if e["platform"]!=os.name:
        reject(lambda:decode_preferences("registration",raw))
        return "PASS_5_COLLECTIONS_REGISTRATION_PLATFORM_BLOCK"
    reg=decode_preferences("registration",raw)
    assert not reg.scopes and tuple(map(str,reg.retired_source_ids))==(e["retired_source_id"],)
    assert encode_preferences("registration",reg)==raw
    return "PASS_5_COLLECTIONS_REGISTRATION_DETACHED_ONLY"
def verify_index(root,e):
    cp=read(root,"index/checkpoint-v2.json");image=read(root,"index/index.sqlite")
    old=decode_checkpoint(cp,expected_fingerprint=digest(cp))
    assert old.schema_version==2 and old.index_revision==e["index_revision"]
    assert tuple(map(str,old.retired_source_ids))==(e["retired_source_id"],)
    args=args_for(image,cp,old.index_revision)
    assert [list(x) for x in verify_index_backup(image,**args)]==e["table_counts"]
    assert len(e["table_counts"])==11
    reject(lambda:verify_index_backup(image+b"x",**args))
    reject(lambda:verify_index_backup(image,**{**args,"minimum_index_revision":old.index_revision+1}))
    detached=restore_index_candidate(image,**args,authority_checkpoint=cp,authority_fingerprint=digest(cp))
    try:
        checkpoint=detached.identity_checkpoint()
        assert checkpoint.entries==old.entries and checkpoint.retired_source_ids==old.retired_source_ids
        assert detached.revision==old.index_revision+1
        assert detached.resolve("effect","hit",UUID(e["source_id"])).kind is ResolutionKind.UNKNOWN
        with tempfile.TemporaryDirectory(prefix="dd-migration-destination-") as tmp:
            host=checked_path(Path(tmp),directory=True)
            ref=SourceRef(UUID(e["source_id"]),SourceType.LOCAL_MOD,UUID(e["root_ref"]),e["source_revision"],SourceStatus.CANDIDATE)
            local=scope_at(host/"active",ref)
            reject(lambda:detached.prepare(local,1)) # old host scope hash must not grant relocation
            for version in (1,2):
                raw=read(root,f"index/checkpoint-v{version}.json")
                prior=decode_checkpoint(raw,expected_fingerprint=digest(raw))
                assert prior.schema_version==version
                result=migrate_identity_checkpoint(raw,expected_checkpoint_fingerprint=digest(raw),minimum_index_revision=prior.index_revision)
                candidate=restore_index_candidate(result.image,**args_for(result.image,result.checkpoint,result.index_revision))
                try:
                    actual=candidate.identity_checkpoint()
                    assert actual.entries==prior.entries and actual.retired_source_ids==prior.retired_source_ids
                    assert result.index_revision==prior.index_revision+1 and candidate.revision==prior.index_revision+2
                    assert dict(result.table_counts)["records"]==0
                    # Only fresh synthetic checkpoint-derived instance, with explicitly
                    # constructed local scope: no product rebind or active registry.
                    refresh(candidate,local,0)
                    record=candidate.resolve("effect","hit",ref.source_id).exact_ref
                    assert str(record.record_id)==e["record_id"] and record.record_revision==e["record_revision"]
                    if version==2:
                        retired=replace(local,ref=replace(ref,source_id=UUID(e["retired_source_id"]),root_ref=uuid4()))
                        reject(lambda:candidate.prepare(retired,0))
                finally: candidate.close()
            assert local.root.joinpath("a.effects.darkest").read_bytes()==SOURCE_BYTES
    finally: detached.close()
    return "PASS_SQLITE_CHECKPOINT_V1_V2"
def consume(root):
    before=verify_tree(root)
    statuses=[verify_workspace(root,before),verify_preferences(root,before),verify_index(root,before)]
    assert verify_tree(root)==before
    print(root.name, *statuses, "PASS_ALL_OWNERS")
    return statuses

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("emit","consume"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    if a.mode=="emit":
        emit(a.root);consume(a.root)
    else:
        roots=sorted(a.root.iterdir())
        assert len(roots)==4 and all(r.is_dir() for r in roots)
        for r in roots: consume(r)
        print("4 transferred persistence fixtures verified")
