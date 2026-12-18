#!/usr/bin/env python3
"""Independent synthetic diagnostic, NOT product code or Windows evidence.
Run with Python 3.13+ on Linux. Only creates temporary fixtures.
"""
import errno, hashlib, json, os, pathlib, platform, sqlite3, subprocess, sys, tempfile, uuid, fcntl
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
def dump(p,v):
    with p.open('wb') as f:
        f.write(json.dumps(v,sort_keys=True).encode());f.flush();os.fsync(f.fileno())
def syncdir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def publish(p,v):
    t=p.with_suffix('.tmp');dump(t,v);os.replace(t,p);syncdir(p.parent)
def load(p):return json.loads(p.read_text())
def snapshot(root,rev,values):
    p=root/rev;p.mkdir(); manifest={}
    for k,v in values.items():
        with (p/k).open('wb') as f:f.write(v);f.flush();os.fsync(f.fileno())
        manifest[k]=H(v)
    dump(p/'manifest.json',manifest);syncdir(p);syncdir(root)
    return H((p/'manifest.json').read_bytes())
def check(root,ptr):
    p=root/ptr['rev']; mf=p/'manifest.json'
    try:return H(mf.read_bytes())==ptr['hash'] and all(H((p/k).read_bytes())==h for k,h in load(mf).items())
    except (OSError,ValueError,KeyError):return False
results=[]
def test(id,fn):
    try:results.append(dict(id=id,status='PASS',observed=fn()))
    except Exception as e:results.append(dict(id=id,status='FAIL',observed=repr(e)))
with tempfile.TemporaryDirectory(prefix='dd-plan06-') as tmp:
    base=Path(tmp)
    def identity():
        db=sqlite3.connect(base/'identity.db');db.executescript('CREATE TABLE identity(id TEXT PRIMARY KEY, source TEXT NOT NULL, context TEXT NOT NULL, path TEXT NOT NULL, key TEXT NOT NULL, fingerprint TEXT NOT NULL, UNIQUE(source,context,path,key)); CREATE TABLE refs(kind TEXT,id TEXT REFERENCES identity(id)); PRAGMA foreign_keys=ON;')
        h=H(b'same'); ids=[str(uuid.uuid4()) for _ in range(4)]
        rows=[(ids[0],'base','base','heroes/a','skill',h),(ids[1],'base','dlc','heroes/a','skill',h),(ids[2],'mod','base','heroes/a','skill',h),(ids[3],'mod','base','heroes/a-copy','skill',h)]
        db.executemany('INSERT INTO identity VALUES (?,?,?,?,?,?)',rows);db.executemany('INSERT INTO refs VALUES (?,?)',[('favorite',ids[0]),('workspace',ids[2])]);db.commit()
        # Explicit move only, preserves ID. Distinct copy and context retain IDs.
        db.execute('UPDATE identity SET path=? WHERE id=?',('heroes/moved',ids[2]));db.commit()
        assert db.execute('SELECT count(DISTINCT id),count(DISTINCT fingerprint) FROM identity').fetchone()==(4,1)
        assert db.execute('SELECT id FROM identity WHERE path=?',('heroes/moved',)).fetchone()[0]==ids[2]
        # Reverse-order rebuild of derived projection, no new identities.
        expected=dict(db.execute('SELECT id,path FROM identity')); cache=sqlite3.connect(base/'index.db');cache.execute('CREATE TABLE projection(id TEXT PRIMARY KEY,path TEXT)');cache.executemany('INSERT INTO projection VALUES (?,?)',reversed(list(expected.items())));assert dict(cache.execute('SELECT * FROM projection'))==expected;cache.close();(base/'index.db').unlink()
        b=sqlite3.connect(base/'identity-backup.db');db.backup(b);b.close();db.close()
        restored=sqlite3.connect(base/'identity-backup.db');assert dict(restored.execute('SELECT id,path FROM identity'))==expected;assert dict(restored.execute('SELECT kind,id FROM refs'))=={'favorite':ids[0],'workspace':ids[2]};restored.close()
        return {'unique_ids':4,'unique_fingerprints':1,'explicit_move_preserved':True,'reverse_order_projection':True,'backup_refs_preserved':2}
    test('IW-I01',identity)
    def ambiguity():
        candidates=[('s','a','k',H(b'same')),('s','b','k',H(b'same'))];matches=[x for x in candidates if x[2:] == ('k',H(b'same'))];assert len(matches)==2
        # Illustrative fail-closed decision, not scan implementation.
        decision='AMBIGUOUS' if len(matches)!=1 else 'MATCH';assert decision=='AMBIGUOUS';return {'candidates':len(matches),'decision':decision,'automatic_merge':False}
    test('IW-I02',ambiguity)
    protected=base/'protected';protected.mkdir();orig=protected/'source';orig.write_bytes(b'unchanged');before=H(orig.read_bytes()); ws=base/'workspace';ws.mkdir();
    def aliases():
        (ws/'symlink').symlink_to(orig);os.link(orig,ws/'hardlink');(ws/'dirlink').symlink_to(protected,target_is_directory=True)
        rootfd=os.open(ws,os.O_RDONLY|os.O_DIRECTORY)
        try:
            rejects=[]
            for name in ['symlink','dirlink']:
                try:fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=rootfd);os.close(fd);raise AssertionError('followed link')
                except OSError as e:assert e.errno==errno.ELOOP;rejects.append(name)
            fd=os.open('hardlink',os.O_RDONLY|os.O_NOFOLLOW,dir_fd=rootfd);s=os.fstat(fd);o=orig.stat();os.close(fd);assert (s.st_dev,s.st_ino)==(o.st_dev,o.st_ino) and s.st_nlink==2
            # held directory descriptor after external rename still addresses same directory, NOT replacement.
            sub=ws/'sub';sub.mkdir();(sub/'marker').write_text('safe');held=os.open('sub',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=rootfd);ident=os.fstat(held);sub.rename(ws/'sub-old');sub.symlink_to(protected,target_is_directory=True)
            try:
                try:fd=os.open('sub',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=rootfd);os.close(fd);raise AssertionError('followed replacement')
                except OSError as e:assert e.errno in (errno.ELOOP,errno.ENOTDIR)
                fd=os.open('marker',os.O_RDONLY|os.O_NOFOLLOW,dir_fd=held);assert os.read(fd,32)==b'safe';os.close(fd);assert os.fstat(held).st_ino==ident.st_ino
                # identity may be detached from path; do not continue write.
                assert sub.is_symlink()
            finally:os.close(held)
        finally:os.close(rootfd)
        assert H(orig.read_bytes())==before;return {'nofollow_rejected':rejects,'hardlink_alias_detected':True,'directory_replacement_detected':True,'protected_hash':before}
    test('IW-W01',aliases)
    revs=ws/'revisions';revs.mkdir();old={'rev':'r1','hash':snapshot(revs,'r1',{'a':b'old-a','b':b'old-b'})};new={'rev':'r2','hash':snapshot(revs,'r2',{'a':b'new-a','b':b'new-b'})};ptr=ws/'current.json';journal=ws/'journal.json';publish(ptr,old)
    def recovery():
        # table-driven isolated fixture, actual file reads/manifest hash checks; no power cut.
        cases=[('PREPARING',old,'OLD'),('PREPARED',old,'OLD'),('PREPARED',new,'NEW'),('COMMITTED',new,'NEW'),('COMMITTED',old,'RO')]
        def resolve():
            j=load(journal);p=load(ptr)
            if not check(revs,p):return 'RO'
            if j['state']=='COMMITTED':return 'NEW' if p==j['new'] else 'RO'
            if p==j['old']:return 'OLD'
            if j['state']=='PREPARED' and p==j['new']:return 'NEW'
            return 'RO'
        out=[]
        for state,p,want in cases:
            publish(journal,{'state':state,'old':old,'new':new});publish(ptr,p);assert resolve()==resolve()==want;out.append([state,p['rev'],want])
        publish(journal,{'state':'PREPARED','old':old,'new':new});publish(ptr,new);(revs/'r2'/'b').write_bytes(b'corrupt fixture');assert resolve()=='RO';assert check(revs,old);(revs/'r2'/'b').write_bytes(b'new-b');assert check(revs,new);publish(ptr,old);return {'cases':out,'corrupted_new_snapshot':'RO','old_valid':True,'repeat_same':True}
    test('IW-W02',recovery)
    def faults():
        # simulated ENOSPC/EACCES at staging/replace boundary, not actual volume exhaustion or ACLs.
        out=[]
        for label,err in [('staging',errno.ENOSPC),('pointer_before_replace',errno.EACCES)]:
            publish(ptr,old)
            try:
                if label=='pointer_before_replace':dump(ws/'pending-pointer.json',new)
                raise OSError(err,os.strerror(err))
            except OSError as e:assert e.errno==err;assert load(ptr)==old and check(revs,old);out.append([label,errno.errorcode[err]])
        return {'injected':out,'old_pointer_and_hash_valid':True}
    test('IW-W03',faults)
    def lease():
        lock=ws/'lease-r1';f=lock.open('w');fcntl.flock(f,fcntl.LOCK_SH)
        cmd='import fcntl,sys;f=open(sys.argv[1],"r+");\ntry: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)\nexcept BlockingIOError: sys.exit(23)\nsys.exit(0)'
        during=subprocess.run([sys.executable,'-c',cmd,str(lock)]).returncode;assert during==23
        publish(ptr,new);assert check(revs,old) and check(revs,load(ptr));fcntl.flock(f,fcntl.LOCK_UN);f.close();after=subprocess.run([sys.executable,'-c',cmd,str(lock)]).returncode;assert after==0
        return {'exclusive_during_reader':during,'exclusive_after_reader':after,'old_and_new_valid':True,'gc_not_executed':True}
    test('IW-W04',lease)
    def index_failure():
        idx=sqlite3.connect(base/'refresh.db');idx.execute('CREATE TABLE state(rev TEXT)');idx.execute("INSERT INTO state VALUES ('r1')");idx.commit();publish(ptr,new)
        try:idx.execute("UPDATE state SET rev='r2'");raise RuntimeError('injected refresh failure')
        except RuntimeError:idx.rollback()
        assert idx.execute('SELECT rev FROM state').fetchone()[0]=='r1' and load(ptr)==new and check(revs,new);idx.close();idx=sqlite3.connect(base/'refresh.db');idx.execute('UPDATE state SET rev=?',(load(ptr)['rev'],));idx.commit();assert idx.execute('SELECT rev FROM state').fetchone()[0]=='r2';idx.close();return {'committed':'r2','index_after_failure':'r1','index_after_restart':'r2','rollback_snapshot':False}
    test('IW-W05',index_failure)
    def draft():
        d=ws/'draft.json';publish(ptr,old);publish(d,{'base':'r1','generation':7,'value':'draft'});publish(ptr,new);current=load(d);assert current['base']!=load(ptr)['rev'];assert current['generation']>6;assert check(revs,new);return {'base':'r1','current':'r2','draft_generation':7,'committed_generation_fixture':6,'decision':'STALE_BASE_KEEP_DRAFT','automatic_replay':False}
    test('IW-W06',draft)
    assert H(orig.read_bytes())==before
print(json.dumps({'environment':{'platform':platform.platform(),'python':platform.python_version(),'sqlite':sqlite3.sqlite_version,'filesystem_note':'container overlay; not NTFS'},'scope':'isolated synthetic diagnostics; no product tests; injected failures and illustrative policies','tests':results,'summary':{s:sum(x['status']==s for x in results) for s in ('PASS','FAIL')}},indent=2))
if any(x['status']=='FAIL' for x in results):sys.exit(1)
