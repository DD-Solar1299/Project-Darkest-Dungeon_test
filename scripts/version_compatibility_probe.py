"""ENV-10/B03/P09: isolated version-compatibility evidence, not a V2/V3 implementation."""
import argparse
from contextlib import closing
from dataclasses import replace
import hashlib,json,platform,sqlite3,sys,tempfile
from pathlib import Path
from uuid import uuid4
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.index.persistence import capture_index_backup,verify_index_backup,InvalidIndexBackup
from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.io_readonly import checked_path
from dd_viewer.shared.models.identity import Fingerprint,SourceRef,SourceType,SourceStatus,RecordRef
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.settings.preferences_codec import encode_preferences,decode_preferences
from dd_viewer.shared.models.preferences import FavoriteSnapshot,FavoriteEntry,FavoriteTarget,FavoriteKind,Pin
from dd_viewer.backend.runtime.durable_diagnostics import IsolatedDiagnosticService
from dd_viewer.shared.contracts.result import ResultStatus
import runpy

def digest(b):return hashlib.sha256(b).hexdigest()
def require_rejected(fn,kind):
    try:fn()
    except kind:return
    raise AssertionError("unexpected acceptance")
def tables(db):return {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
def rows(db,name):return sorted([tuple(r) for r in db.execute("SELECT * FROM "+name)],key=repr)
def valid(db):
    assert [r[0] for r in db.execute("PRAGMA integrity_check")]==["ok"]
    assert not db.execute("PRAGMA foreign_key_check").fetchall()

def index_probe(contract,root):
    source=root/"source";source.mkdir()
    inputs={"a.effects.darkest":b'effect: .name "test_a" .buff_ids "sharp"',
            "a.string_table.xml":'<root><language id="koreana"><entry id="dup">첫째</entry><entry id="dup">둘째</entry></language></root>'.encode(),
            "a.loc2":b"synthetic-opaque-loc2"}
    for p,b in inputs.items():(source/p).write_bytes(b)
    sid=uuid4();st=source.stat()
    scope=SourceScope(SourceRef(sid,SourceType.LOCAL_MOD,uuid4(),0,SourceStatus.CANDIDATE),source,root_identity=(st.st_dev,st.st_ino))
    store=IndexStore();copy=IndexStore()
    try:
        assert IndexService(ScannerService(),ParserService(),store).refresh(scope,expected_revision=0,generation=0)[1]
        backup=capture_index_backup(store)
        args=dict(expected_image_fingerprint=backup.image_fingerprint,checkpoint=backup.checkpoint,
            expected_checkpoint_fingerprint=backup.checkpoint_fingerprint,minimum_index_revision=backup.index_revision)
        assert verify_index_backup(backup.image,**args)==backup.table_counts
        old=root/"old.sqlite";old.write_bytes(backup.image)
        copy._db.deserialize(old.read_bytes());db=copy._db
        db.execute("PRAGMA foreign_keys=ON")
        oldtables=tables(db);assert len(oldtables)==11
        before={n:rows(db,n) for n in oldtables}
        assert len(before["identity_map"])>=1 and len(before["localization_entries"])==2
        assert {r[5] for r in before["localization_entries"]}=={0,1}
        # Design SQL from fixed B03, on detached copy only. No invented product schema version.
        db.executescript(contract["i05"]["corrected_delta_sql"])
        added=set(contract["i05"]["delta_tables"])
        assert tables(db)==oldtables|added and len(added)==4
        assert {n:rows(db,n) for n in oldtables}==before
        assert encode_checkpoint(copy.identity_checkpoint())[0]==backup.checkpoint
        # New metadata test rows are synthetic; unknown source coverage remains UNKNOWN.
        db.execute("INSERT INTO storage_meta VALUES(1,1,?,?,?,?,?)".replace("?,?,?,?,?","?,?,?,?"),
                   ("fixture-epoch","fixture-parser","fixture-normalizer","fixture-design"))
        db.execute("INSERT INTO source_publication VALUES(?,?,?,?,?,?,?,?,?)",
                   (str(sid),0,0,backup.index_revision,"UNKNOWN","a"*64,"fixture-parser","fixture-normalizer","2026-12-12T00:00:00+00:00"))
        loc=db.execute("SELECT source_id,path,language,entry_key,occurrence,text FROM localization_entries ORDER BY occurrence").fetchall()
        for r in loc:
            db.execute("INSERT INTO localization_occurrence_meta VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                       (*tuple(r[:5]),r[3],None,None,None,digest(r[5].encode()),"VERIFIED","fixture-xml"))
        opaque=db.execute("SELECT source_id,path FROM localization_files WHERE path LIKE '%.loc2'").fetchone()
        assert opaque is not None
        db.execute("INSERT INTO unresolved_localization_observation VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (*tuple(opaque),0,None,None,None,"fixture-span",b"opaque",digest(b"opaque"),"UNSUPPORTED"))
        db.commit();valid(db)
        # Exact SQL checks: no verified occurrence without matching parent, unknown mapping
        # cannot enter verified table, negative occurrence and invalid coverage denied.
        for sql,params in [
            ("INSERT INTO storage_meta VALUES(2,1,'e','p','n','a')",()),
            ("UPDATE source_publication SET coverage='GUESS'",()),
            ("UPDATE localization_occurrence_meta SET mapping_status='UNKNOWN'",()),
            ("UPDATE localization_occurrence_meta SET occurrence=-1",()),
            ("UPDATE localization_occurrence_meta SET occurrence=999",()),
            ("UPDATE unresolved_localization_observation SET mapping_status='VERIFIED'",())]:
            require_rejected(lambda:db.execute(sql,params),sqlite3.IntegrityError)
            db.rollback()
        assert {n:rows(db,n) for n in oldtables}==before
        candidate=db.serialize();new=root/"candidate.sqlite";new.write_bytes(candidate)
        require_rejected(lambda:verify_index_backup(new.read_bytes(),**{**args,"expected_image_fingerprint":Fingerprint(digest(candidate))}),InvalidIndexBackup)
        assert old.read_bytes()==backup.image and verify_index_backup(old.read_bytes(),**args)==backup.table_counts
        assert all((source/p).read_bytes()==b for p,b in inputs.items())
        return {"old_tables":11,"design_tables":15,"existing_rows_preserved":sum(map(len,before.values())),
                "verified_occurrences":2,"unresolved_observations":1,"negative_sql":6,
                "legacy_reader_rejects_extended_schema":True,"old_image_verified":True,
                "product_migration":"NOT_RUN"}
    finally:copy.close();store.close()

def route_probe(p09):
    registry=RouteRegistry();observed={r.route_id for g in registry.groups() for r in g.routes}
    sets={v:{r["route_id"] for r in p09["versioned_routes"] if r["version"]==v} for v in (2,3)}
    assert len(observed)==51 and [len(sets[v]) for v in (2,3)]==[49,55]
    assert sets[2]<=sets[3]
    aliases=p09["migration"]["observed_old_route_candidates"]
    assert len(aliases)==6
    old_ids=[r["old_route_id"] for r in aliases]
    assert set(old_ids)==observed-sets[2]
    ref=RecordRef("hero_class",uuid4(),"fixture_hero",SourceType.LOCAL_MOD,uuid4(),record_revision=7)
    stamp="2026-12-12T00:00:00+00:00"
    snapshot=FavoriteSnapshot(9,tuple(FavoriteEntry(FavoriteTarget(FavoriteKind.MENU_ROUTE,route_id=k),stamp)
       for k in (*old_ids,"hero.list","unknown.legacy"))+(FavoriteEntry(FavoriteTarget(FavoriteKind.RECORD,record_ref=ref),stamp),),
       (Pin("hero.list",ref),))
    raw=encode_preferences("favorites",snapshot,schema=1)
    restored=decode_preferences("favorites",raw)
    v2=encode_preferences("favorites",replace(restored,revision=10),schema=2)
    assert decode_preferences("favorites",v2)==replace(snapshot,revision=10)
    # Design preview only: keep original FavoriteTarget intact, retain subview so
    # quirk/disease or skill/narration don't collapse into duplicate route IDs.
    proposals=[]
    for entry in restored.entries:
        k=entry.target.route_id
        rule=next((r for r in aliases if r["old_route_id"]==k),None)
        if rule:
            assert registry.route(k) is not None and rule["target_route_id"] in sets[2]&sets[3]
            proposals.append((k,rule["target_route_id"],rule["subview"],
                              "HOLD_AMBIGUOUS" if rule["subview"] is None else "PREVIEW_ONLY"))
        elif k is not None and k not in sets[2]:
            proposals.append((k,None,None,"HOLD_UNKNOWN"))
    assert len([p for p in proposals if p[3]=="PREVIEW_ONLY"])==5
    assert len({(p[1],p[2]) for p in proposals if p[3]=="PREVIEW_ONLY"})==5
    assert len({p[1] for p in proposals if p[3]=="PREVIEW_ONLY"})<5
    assert next(p for p in proposals if p[0]=="codex.media")[3]=="HOLD_AMBIGUOUS"
    assert next(p for p in proposals if p[0]=="unknown.legacy")[3]=="HOLD_UNKNOWN"
    assert restored.pins==snapshot.pins and restored.entries[-1]==snapshot.entries[-1]
    assert encode_preferences("favorites",restored)==raw
    assert all(not registry.resolve_menu(r).supported for r in sets[3]-observed)
    return {"v1_routes":51,"v2_routes":49,"v3_routes":55,"v2_reused":len(observed&sets[2]),
            "v3_reused":len(observed&sets[3]),"new_v3_vs_v2":sorted(sets[3]-sets[2]),
            "preview_rows":[list(x) for x in proposals],"original_favorites":len(snapshot.entries),
            "record_pin_preserved":True,"subview_not_in_existing_favorite_dto":True,
            "activation":"NOT_RUN"}

def diagnostic_probe(b03,root):
    test=runpy.run_path("tests/integration/test_i12_durable_diagnostics.py")
    with IsolatedDiagnosticService() as s:
        sid=uuid4()
        assert test["_terminal"](s,test["_queued"](s,sid),sid,test["_warning"]()).status is ResultStatus.OK
        old=s.snapshot().data
        assert old.issue_count==1 and len(old.issues)==1
        backup=s.preview_backup_fixture()
        s.create_backup_fixture(backup,confirm=lambda _:True)
        preview=s.preview_migration_fixture()
        assert s.apply_maintenance_fixture(preview,confirm=lambda _:True).data==old
        with IsolatedDiagnosticService._attach_fixture(s._fixture_locator()) as reopen:
            assert reopen.snapshot().data==old and reopen.retention_status_fixture()["schema"]==2
        # Separately inspect design schema; do not treat current projection as a
        # supported six-table conversion. Unclassified legacy case retains ID.
        sql=b03["i12"]["ddl"]
        assert digest(sql.encode())==b03["i12"]["ddl_sha256"]
        with closing(sqlite3.connect(root/"diagnostic-design.sqlite")) as db:
            db.execute("PRAGMA foreign_keys=ON");db.executescript(sql)
            assert tables(db)=={r["table"] for r in b03["i12"]["tables"]}
            issue=old.issues[0]
            db.execute("INSERT INTO diagnostic_meta VALUES(1,1,0,0,'UNKNOWN',0)")
            db.execute("INSERT INTO issue_episode VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (str(issue.issue_id),1,json.dumps(["fixture-legacy",str(issue.issue_id)]),1,"OPEN","WARNING",
                "LEGACY_UNCLASSIFIED",None,issue.occurrences,0,0,"{}",issue.first_at,issue.last_at))
            db.commit();valid(db)
            assert db.execute("SELECT issue_id,classification,occurrences FROM issue_episode").fetchone()==(str(issue.issue_id),"LEGACY_UNCLASSIFIED",issue.occurrences)
            assert db.execute("SELECT completeness FROM diagnostic_meta").fetchone()[0]=="UNKNOWN"
            assert db.execute("SELECT COUNT(*) FROM accepted_event").fetchone()[0]==0
            assert db.execute("SELECT COUNT(*) FROM issue_resolution_receipt").fetchone()[0]==0
            require_rejected(lambda:db.execute("UPDATE issue_episode SET classification='GUESS'"),sqlite3.IntegrityError)
        return {"existing_schema_1_to_2":"PASS","issue_identity_preserved":True,
                "design_tables":6,"legacy_classification":"LEGACY_UNCLASSIFIED","completeness":"UNKNOWN",
                "actual_six_table_migration":"NOT_RUN"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("b03",type=Path);p.add_argument("p09",type=Path);p.add_argument("report",type=Path)
    a=p.parse_args()
    b=json.loads(a.b03.read_bytes());r=json.loads(a.p09.read_bytes())
    assert sys.version_info[:3]==(3,14,10)
    with tempfile.TemporaryDirectory(prefix="dd-version-design-") as tmp:
        root=checked_path(Path(tmp),directory=True)
        result={"schema":1,"host":platform.system(),"arch":platform.machine(),"python":platform.python_version(),
            "sqlite":sqlite3.sqlite_version,"b03_sha":digest(a.b03.read_bytes()),"p09_sha":digest(a.p09.read_bytes()),
            "i05":index_probe(b,root),"p09":route_probe(r),"i12":diagnostic_probe(b,root),
            "product_v2_v3":"NOT_RUN","full_tasks":"NO_GO"}
        a.report.write_text(json.dumps(result,ensure_ascii=True,sort_keys=True,indent=2),encoding="utf-8")
        print(json.dumps(result,ensure_ascii=True,sort_keys=True))
        print("B03/P09 design fixture checks PASS; no actual V2/V3 activation")
if __name__=="__main__":main()
