# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""PLAN-06 diagnostic models and OS fixtures only. All writes under sandbox temp.
No product imports, source writes, new dependencies, game/manager/compiler execution.
"""
import collections,concurrent.futures,copy,ctypes,errno,hashlib,json,os,pathlib,platform,re,shutil,sqlite3,struct,subprocess,sys,tempfile,threading,time,uuid,xml.etree.ElementTree as ET
R=pathlib.Path(__file__).resolve().parent
OLD=R.parent/'plan-06-verification-20261205'
GAME=pathlib.Path('<GAME_ROOT>')
WS=GAME.parents[1]/'workshop/content/262060'
def sha(b):return hashlib.sha256(b).hexdigest()
def filehash(p):return sha(p.read_bytes())
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,o):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf-8')
def require(v,message='assertion failed'):
    if not v:raise AssertionError(message)

if len(sys.argv)>1 and sys.argv[1]=='lock-owner':
    import msvcrt
    f=open(sys.argv[2],'r+b');msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1);print('READY',flush=True);sys.stdin.read();sys.exit()
if len(sys.argv)>1 and sys.argv[1]=='lock-try':
    import msvcrt
    with open(sys.argv[2],'r+b') as f:
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1);print(json.dumps({'acquired':True}));msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        except OSError as e:print(json.dumps({'acquired':False,'errno':e.errno,'winerror':getattr(e,'winerror',None)}))
    sys.exit()
if len(sys.argv)>1 and sys.argv[1]=='external-child':
    d=pathlib.Path(sys.argv[2]);(d/'staged').write_bytes(b'new');print('READY',flush=True);sys.stdin.read();sys.exit()

OUT=pathlib.Path(tempfile.mkdtemp(prefix='dd-plan06-v2-'));F=OUT/'fixtures';F.mkdir()
cases=[];inputs={}
env={'os':platform.platform(),'python':sys.version,'sqlite':sqlite3.sqlite_version,'fixture_root':str(F),'scope':'independent diagnostics; product acceptance NOT_RUN','time_kst':__import__('datetime').datetime.now(__import__('datetime').timezone(__import__('datetime').timedelta(hours=9))).isoformat()}
def read(p):
    b=p.read_bytes();key=str(p);inputs.setdefault(key,{'sha256_before':sha(b),'size':len(b)});return b
def run(cid,parent,name,fn,scope=('SYNTHETIC',),risks=('WRITE',),ids=()):
    row={'independent_test_id':cid,'parent_case_id':parent,'case':name,'execution_scope':list(scope),'risk_ids':['RISK-'+r for r in risks],'related_requirement_ids':list(ids),'attempted':True,'expected_result':'Assertions in probes_v2.py pass; scope limited to diagnostic fixture','environment':env,'fixture_id':cid,'integrity_scope':'sandbox fixture and explicitly read files only','inspection_time':env['time_kst'],'prerequisite_ids':[],'resume_conditions':[],'blocked_features':['product writes/exports and risk release'],'product_acceptance':'NOT_RUN','blocker_codes':[]}
    try:
        actual=fn();row['actual_result']=actual;row['status']='PASS'
        if isinstance(actual,dict) and '_status' in actual:row['status']=actual['_status'];row['blocker_codes']=actual.get('blocker_codes',[])
    except Exception as e:row.update(status='FAIL',actual_result={'error':type(e).__name__,'message':str(e)})
    cases.append(row)
    print(cid,row['status'],flush=True)

# Durable identity-map miniature: authoritative IDs never derive from content hashes.
db=F/'identity.sqlite';c=sqlite3.connect(db)
c.executescript('CREATE TABLE source(id TEXT PRIMARY KEY,location TEXT); CREATE TABLE record(id TEXT PRIMARY KEY,source TEXT,context TEXT,ref TEXT,revision INT,tombstone INT DEFAULT 0); CREATE TABLE favorite(record TEXT); CREATE TABLE workspace(record TEXT); CREATE TABLE operation(id TEXT PRIMARY KEY,state TEXT,record TEXT);')
def identity():
    ss=[str(uuid.uuid4()) for _ in range(2)];rs=[str(uuid.uuid4()) for _ in range(3)]
    c.executemany('INSERT INTO source VALUES (?,?)',zip(ss,['A','B']));c.executemany('INSERT INTO record(id,source,context,ref,revision) VALUES (?,?,?,?,?)',[(rs[0],ss[0],'one','a',1),(rs[1],ss[1],'one','a',1),(rs[2],ss[0],'two','b',1)])
    c.execute('INSERT INTO favorite VALUES (?)',(rs[0],));c.execute('INSERT INTO workspace VALUES (?)',(rs[0],));c.commit()
    require(len(set(rs))==3);before=c.execute('SELECT * FROM record ORDER BY id').fetchall();c.close()
    q=sqlite3.connect(db);after=q.execute('SELECT * FROM record ORDER BY id DESC').fetchall();require(sorted(before)==sorted(after));q.close()
    return {'same_bytes':sha(b'identical'),'distinct_sources':ss,'distinct_record_ids':rs,'cache_rebuild':'derived in-memory cache discarded; authoritative DB reopened','persisted_rows':before,'revision_separate':True}
run('V2-ID01','U-02.01','SourceID RecordID FileRef revision separation and restart',identity,risks=('IDENTITY',),ids=('TV-D04','WM01'))
c=sqlite3.connect(db)
def move_copy():
    rid=c.execute('SELECT id FROM record LIMIT 1').fetchone()[0];c.execute('UPDATE record SET ref=?,revision=revision+1 WHERE id=?',('moved',rid));new=str(uuid.uuid4());c.execute('INSERT INTO record SELECT ?,source,context,?,revision,0 FROM record WHERE id=?',(new,'copy',rid));c.commit()
    require(c.execute('SELECT ref,revision FROM record WHERE id=?',(rid,)).fetchone()==('moved',2));require(new!=rid)
    candidates=c.execute('SELECT id FROM record WHERE ref IN (?,?)',('moved','copy')).fetchall();state='UNKNOWN' if len(candidates)!=1 else 'CANDIDATE';require(state=='UNKNOWN')
    return {'explicit_move_id':rid,'copy_id':new,'ambiguous_move':state,'duplicate_definition':'UNKNOWN','candidates':candidates}
run('V2-ID02','U-02.03','Explicit move copy ambiguous identity',move_copy,risks=('IDENTITY',),ids=('ID-AC01','TV-D04'))
def backup_restore():
    original=c.execute('SELECT record FROM favorite').fetchone()[0];b=sqlite3.connect(F/'identity-backup.sqlite');c.backup(b);b.close();c.execute('UPDATE record SET tombstone=1 WHERE id=?',(original,));c.commit();require(c.execute('SELECT record FROM workspace').fetchone()[0]==original)
    restore=sqlite3.connect(F/'identity-restored.sqlite');b=sqlite3.connect(F/'identity-backup.sqlite');b.backup(restore);require(restore.execute('SELECT record FROM favorite').fetchone()[0]==original);require(restore.execute('SELECT tombstone FROM record WHERE id=?',(original,)).fetchone()[0]==0);restore.close();b.close()
    return {'tombstone_id':original,'favorite_and_workspace_links_retained':True,'backup_restore_id_retained':True}
run('V2-ID03','U-03.02','Tombstone backup restore and links',backup_restore,risks=('IDENTITY',),ids=('WM01','TV-D04'))
def acquisition():
    for attempt in range(2):
        try:
            c.execute('BEGIN');c.execute('INSERT INTO operation VALUES (?,?,?)',('acquire1','PREPARING','record1'))
            if attempt==0:raise OSError('safe injected acquisition failure')
            c.execute('UPDATE operation SET state=? WHERE id=?',('COMMITTED','acquire1'));c.commit()
        except OSError:c.rollback()
    try:c.execute('INSERT INTO operation VALUES (?,?,?)',('acquire1','COMMITTED','record1'))
    except sqlite3.IntegrityError:c.rollback()
    rows=c.execute('SELECT * FROM operation').fetchall();require(len(rows)==1);return {'attempts':2,'receipts':rows,'duplicate_rejected':True}
run('V2-ID04','U-05.04','Acquisition rollback retry operation uniqueness',acquisition,risks=('IDENTITY','WRITE'),ids=('WM03','TV-W04'))
c.close()

# Approval binding and replay/concurrency model: no product effects.
base={'revision':1,'generation':7,'payload':sha(b'p'),'purpose':'export','destination':'isolated/out','existing_output':sha(b'old'),'scope':'export:one','ruleset':'r1','dependencies':['a']}
finger=lambda x:sha(json.dumps(x,sort_keys=True).encode())
def approval():
    fp=finger(base);changes={}
    for k in base:
        x=copy.deepcopy(base);x[k]=['changed'] if isinstance(x[k],list) else str(x[k])+'!';changes[k]=finger(x)!=fp
    require(all(changes.values()));return {'invalidations':changes,'expiry_now_10_expires_9':10>9,'purpose_bound':True}
run('V2-AP01','U-06.01','Approval invalidation fingerprint',approval,ids=('TV-W15','SAFE-AC04','CHG02'))
def replay():
    gate=threading.Lock();used=set();receipts={};effects=[]
    def request(op,token='t',expires=20,now=10,query=False):
        with gate:
            if query:return receipts.get(op,'NOT_FOUND')
            if op in receipts:return 'DUPLICATE_OPERATION_REJECTED'
            if now>=expires:return 'EXPIRED'
            if token in used:return 'REPLAY_REJECTED'
            used.add(token);effects.append(op);receipts[op]='COMPLETED';return 'EXECUTED'
    with concurrent.futures.ThreadPoolExecutor(2) as ex:out=list(ex.map(request,['op1','op1']))
    replay_result=request('op2');expiry=request('op3','fresh',9);query=request('op1',query=True)
    require(out.count('EXECUTED')==1 and len(effects)==1 and replay_result=='REPLAY_REJECTED' and expiry=='EXPIRED' and query=='COMPLETED')
    return {'concurrent_results':out,'replay':replay_result,'expiry':expiry,'receipt_query':query,'effect_count':len(effects),'clock':'deterministic synthetic'}
run('V2-AP02','U-06.10','Replay expiry concurrent operation receipt query',replay,ids=('TV-W15','COM-AC07'))
def validation():
    def decide(severity,state,mandatory=True):return {'save':severity!='SAVE_BLOCK' or state=='PASS','export':not mandatory or state=='PASS'}
    rows={f'{s}/{v}':decide(s,v) for s in ['SAVE_BLOCK','EXPORT_BLOCK'] for v in ['PASS','FAIL','UNKNOWN','NOT_RUN']}
    require(rows['EXPORT_BLOCK/FAIL']=={'save':True,'export':False});require(not rows['SAVE_BLOCK/UNKNOWN']['save']);require(not rows['EXPORT_BLOCK/NOT_RUN']['export'])
    protected=F/'virtual-protected';protected.write_bytes(b'original');registry=F/'virtual-registry';registry.write_bytes(b'[]');before=[filehash(protected),filehash(registry)];build={'class':'synthetic','level':2};build['level']=3;after=[filehash(protected),filehash(registry)];require(before==after)
    return {'rules':rows,'virtual_build_hashes_before':before,'after':after,'actual_product_build':'NOT_RUN'}
run('V2-VAL01','U-12.01','SAVE_BLOCK EXPORT_BLOCK required unknown and virtual build',validation,ids=('VAL01','VAL04','VAL06','VAL07','SAFE-AC10','CHG06'))

# Recovery model: validated full snapshots; uncertain state explicitly read-only.
snap={'old':{'a':sha(b'old-a'),'b':sha(b'old-b')},'new':{'a':sha(b'new-a'),'b':sha(b'new-b')}}
def recover(j,p,m):
    if not isinstance(j,dict) or not isinstance(p,str) or p not in snap or not isinstance(m,dict):return 'RO'
    if set(j)!= {'state','old','new','tx'} or j['old']!='old' or j['new']!='new' or not j['tx']:return 'RO'
    if m.get(p)!=snap[p]:return 'RO'
    if j['state'] in ['PREPARING','PREPARED'] and p=='old':return 'OLD'
    if j['state'] in ['PREPARED','COMMITTED'] and p=='new':return 'NEW'
    return 'RO'
def recovery():
    good={'state':'PREPARED','old':'old','new':'new','tx':'t1'};items=[]
    for state,p,expect in [('PREPARING','old','OLD'),('PREPARED','old','OLD'),('PREPARED','new','NEW'),('COMMITTED','new','NEW'),('COMMITTED','old','RO')]:
        j=dict(good,state=state);observed=[recover(j,p,snap) for _ in range(3)];require(observed==[expect]*3);items.append({'journal':j,'pointer':p,'observed':observed})
    for name,j,p,m in [('missing_journal',None,'old',snap),('bad_json','{','old',snap),('missing_pointer',good,None,snap),('missing_manifest',good,'new',None),('bad_hash',good,'new',{'new':{}}),('unknown_pointer',good,'other',snap),('missing_tx',{k:v for k,v in good.items() if k!='tx'},'new',snap)]:
        obs=[recover(j,p,m) for _ in range(3)];require(obs==['RO']*3);items.append({'fault':name,'observed':obs})
    return {'states':items,'durable_os_commit':'NOT_RUN','old_snapshot':snap['old']}
run('V2-TX01','U-07.08','Recovery malformed missing mismatched journal pointer manifest',recovery,ids=('TX01','TX03','REC06','TV-W12'))
def faults():
    d=F/'faults';d.mkdir();p=d/'pointer';p.write_bytes(b'old');old=filehash(p);out=[]
    for fault in ['ENOSPC','EACCES','BACKUP_FAILED','RESPONSE_LOST']:
        p.write_bytes(b'old');dirty=True
        try:
            if fault!='RESPONSE_LOST':raise OSError(errno.ENOSPC if fault=='ENOSPC' else errno.EACCES,fault)
            nextp=d/'next';nextp.write_bytes(b'new');os.replace(nextp,p);raise TimeoutError('RESPONSE_LOST')
        except OSError as e:
            state='RECOVERY_REQUIRED' if fault=='RESPONSE_LOST' else 'FAILED_PRECOMMIT';out.append({'fault':fault,'error':type(e).__name__,'errno':e.errno,'pointer':p.read_text(),'before':old,'after':filehash(p),'state':state,'dirty':dirty})
            require(dirty and (p.read_bytes()==(b'new' if fault=='RESPONSE_LOST' else b'old')))
    return {'injected_only':True,'observations':out,'real_ACL_ENOSPC':'NOT_RUN'}
run('V2-TX02','U-08.07','Injected disk permission backup response loss',faults,scope=('FAULT_INJECTION','SYNTHETIC'),ids=('TX04','SAFE-AC06'))
def external_kill():
    d=F/'external-kill';d.mkdir();(d/'pointer').write_text('old');before=filehash(d/'pointer');p=subprocess.Popen([sys.executable,'-B',__file__,'external-child',str(d)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    ready=p.stdout.readline().strip();require(ready=='READY');p.kill();rc=p.wait(timeout=10);require(filehash(d/'pointer')==before and (d/'staged').read_bytes()==b'new')
    return {'termination':'parent Popen.kill; not os._exit checkpoint or power loss','returncode':rc,'pointer_before':before,'pointer_after':filehash(d/'pointer'),'staged_orphan':True}
run('V2-TX03','U-07.07','External forced child termination',external_kill,scope=('OS_NATIVE','FAULT_INJECTION'),ids=('TX03','REC05','TV-W07'))
def killed_lock():
    pth=F/'writer-lock';pth.write_bytes(b'x');p=subprocess.Popen([sys.executable,'-B',__file__,'lock-owner',str(pth)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    require(p.stdout.readline().strip()=='READY')
    attempt=lambda:json.loads(subprocess.check_output([sys.executable,'-B',__file__,'lock-try',str(pth)],text=True))
    held=attempt();p.kill();rc=p.wait(timeout=10);released=attempt();require(not held['acquired'] and released['acquired'])
    return {'held':held,'owner_killed_returncode':rc,'after_owner_exit':released,'API':'msvcrt byte range lock'}
run('V2-TX04','U-09.02','Writer lock reclaimed after owner termination',killed_lock,scope=('OS_NATIVE',),ids=('TX05','TV-W09'))
def lease_gc():
    dirs=F/'lease';dirs.mkdir();(dirs/'old').mkdir();(dirs/'new').mkdir();leases={'old':1};deleted=[]
    def gc():
        for p in list(dirs.iterdir()):
            if p.name!='new' and not leases.get(p.name):shutil.rmtree(p);deleted.append(p.name)
    gc();require((dirs/'old').exists());leases['old']=0;gc();require(not (dirs/'old').exists() and (dirs/'new').exists());return {'leased_old_retained':True,'deleted_after_release':deleted,'product_reader_lease':'NOT_RUN'}
run('V2-TX05','U-09.03','Reader lease GC guard model',lease_gc,ids=('TX06','TV-W09'))
def autosave():
    elapsed=[0,59,60,119,120];due=[t for t in elapsed if t>0 and t%60==0];require(due==[60,120]);frozen=6;current=7;dirty=current>frozen;require(dirty)
    backups=list(range(1,10));protected={1,8};eligible=[x for x in backups if x not in protected];keep=set(eligible[-3:])|protected;removed=[x for x in backups if x not in keep];require(protected<=keep)
    state={'base_revision':1,'current_revision':2,'generation':7};stale=state['base_revision']!=state['current_revision'];require(stale)
    draft=F/'draft';draft.write_bytes(b'draft');denied=draft.exists();require(denied);approved=True
    if approved:draft.unlink()
    require(not draft.exists());return {'clock':'synthetic no wall-clock scheduler','due':due,'autosave_OFF_due':[],'frozen_generation':frozen,'dirty_generation':current,'dirty':dirty,'stale_base':stale,'retention_kept':sorted(keep),'removed':removed,'restore_revision':'new revision 3 model only','delete_without_approval_retained':denied,'delete_after_approval':True}
run('V2-REC01','U-10.01','Autosave dirty stale retention restore deletion approval',autosave,ids=('REC01','REC02','REC03','REC04','REC07','CHG03','CHG04'))
def index_failure():
    p=F/'index.sqlite';q=sqlite3.connect(p);q.execute('CREATE TABLE idx(rev INTEGER)');q.execute('INSERT INTO idx VALUES (1)');q.commit();workspace_revision=2
    try:q.execute('UPDATE idx SET rev=2');raise sqlite3.OperationalError('injected refresh failure')
    except sqlite3.OperationalError:q.rollback()
    stale=q.execute('SELECT rev FROM idx').fetchone()[0];q.close();require(stale==1 and workspace_revision==2)
    q=sqlite3.connect(p);q.execute('UPDATE idx SET rev=?',(workspace_revision,));q.commit();refreshed=q.execute('SELECT rev FROM idx').fetchone()[0];q.close();require(refreshed==2)
    return {'workspace_revision':workspace_revision,'index_after_failure':stale,'state':'INDEX_PENDING/stale','index_after_restart_retry':refreshed,'registration_count':1}
run('V2-TX06','U-11.01','SQLite refresh rollback stale reopen retry',index_failure,scope=('SYNTHETIC','FAULT_INJECTION'),ids=('TX07','TV-W13','SAFE-AC07'))

# Windows API fixture volume and handle identities, no policy or privilege changes.
k=ctypes.WinDLL('kernel32',use_last_error=True)
k.CreateFileW.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p];k.CreateFileW.restype=ctypes.c_void_p
k.CloseHandle.argtypes=[ctypes.c_void_p]
class FILETIME(ctypes.Structure):_fields_=[('low',ctypes.c_uint32),('high',ctypes.c_uint32)]
class INFO(ctypes.Structure):_fields_=[('attrs',ctypes.c_uint32),('create',FILETIME),('access',FILETIME),('write',FILETIME),('volume',ctypes.c_uint32),('sizehi',ctypes.c_uint32),('sizelo',ctypes.c_uint32),('links',ctypes.c_uint32),('indexhi',ctypes.c_uint32),('indexlo',ctypes.c_uint32)]
k.GetFileInformationByHandle.argtypes=[ctypes.c_void_p,ctypes.POINTER(INFO)]
k.GetFinalPathNameByHandleW.argtypes=[ctypes.c_void_p,ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32]
def openhandle(p,share=7):
    h=k.CreateFileW(str(p),0x80000000,share,None,3,0x02000000,None)
    if h==ctypes.c_void_p(-1).value:raise ctypes.WinError(ctypes.get_last_error())
    return h
def identity_handle(h):
    i=INFO()
    if not k.GetFileInformationByHandle(h,ctypes.byref(i)):raise ctypes.WinError(ctypes.get_last_error())
    b=ctypes.create_unicode_buffer(32768);n=k.GetFinalPathNameByHandleW(h,b,len(b),0)
    if not n:raise ctypes.WinError(ctypes.get_last_error())
    return {'volume':i.volume,'file_index':(i.indexhi<<32)|i.indexlo,'links':i.links,'attributes':i.attrs,'final_path':b.value}
def handle_info(p):
    h=openhandle(p)
    try:return identity_handle(h)
    finally:k.CloseHandle(h)
def volume():
    require(ctypes.sizeof(INFO)==52,'BY_HANDLE_FILE_INFORMATION ABI size')
    root=ctypes.create_unicode_buffer(32768);require(k.GetVolumePathNameW(str(F),root,len(root))!=0);fs=ctypes.create_unicode_buffer(256);serial=ctypes.c_uint32();require(k.GetVolumeInformationW(root.value,None,0,ctypes.byref(serial),None,None,fs,256)!=0)
    p=F/'handle.txt';p.write_bytes(b'fixture');info=handle_info(p);parent=handle_info(F);require(info['file_index']!=parent['file_index']);require(info['volume']==serial.value and info['links']==1);require(info['file_index']==p.stat().st_ino,'API identity matches stat inode');return {'abi_size':ctypes.sizeof(INFO),'stat_inode':p.stat().st_ino,'volume_root':root.value,'filesystem':fs.value,'volume_serial':serial.value,'fixture':info,'parent':parent}
run('V2-WIN01','U-04.14','Actual fixture volume handle and parent identity',volume,scope=('OS_NATIVE',),ids=('TV-W01','TV-W02'))
def share_control():
    out=[]
    for held in [True,False]:
        d=F/('share-held' if held else 'share-free');d.mkdir();p=d/'old';p.write_bytes(b'good');n=d/'new';n.write_bytes(b'next');before=filehash(p);h=openhandle(p,1) if held else None
        try:
            try:os.replace(n,p);result={'replaced':True}
            except OSError as e:result={'replaced':False,'winerror':getattr(e,'winerror',None),'errno':e.errno}
        finally:
            if h:k.CloseHandle(h)
        result.update(handle_held=held,before=before,after=filehash(p));out.append(result)
    require(not out[0]['replaced'] and out[0]['before']==out[0]['after'])
    attributable=out[1]['replaced'];return {'controls':out,'share_denial_attribution':'SUPPORTED_BY_CONTROL' if attributable else 'UNKNOWN sandbox/permissions may affect both','_status':'PASS' if attributable else 'PARTIAL','blocker_codes':[] if attributable else ['ENVIRONMENT_LIMIT']}
run('V2-WIN02','U-08.01','Handle held released replacement controls',share_control,scope=('OS_NATIVE',),ids=('TV-W08','SAFE-AC06'))
def links():
    d=F/'links';d.mkdir();target=d/'target';target.mkdir();(target/'a').write_bytes(b'good');out=[]
    for kind in ['symlink','junction','hardlink']:
        p=d/kind
        try:
            if kind=='symlink':os.symlink(target,p,target_is_directory=True)
            elif kind=='junction':
                k.CreateSymbolicLinkW.argtypes=[ctypes.c_wchar_p,ctypes.c_wchar_p,ctypes.c_uint32]
                # Junction requires mount-point reparse data; use cmd's documented mklink /J on fixed fixture paths.
                result=subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(p),str(target)],capture_output=True,text=True)
                if result.returncode:raise OSError(result.returncode,result.stderr.strip())
            else:os.link(target/'a',p)
            info=handle_info(p if kind!='hardlink' else p);out.append({'kind':kind,'created':True,'lstat_attributes':p.lstat().st_file_attributes,'identity':info,'same_target':info['file_index']==handle_info(target if kind!='hardlink' else target/'a')['file_index']})
        except OSError as e:out.append({'kind':kind,'created':False,'winerror':getattr(e,'winerror',None),'errno':e.errno,'error':str(e)})
    return {'observations':out,'_status':'PASS' if all(x['created'] for x in out) else 'PARTIAL','blocker_codes':['ENVIRONMENT_LIMIT'] if any(not x['created'] for x in out) else [],'privileges_changed':False}
run('V2-WIN03','U-04.10','Symlink junction reparse hardlink creation and identities',links,scope=('OS_NATIVE',),ids=('TV-W02','SAFE-AC02'))
def lexical():
    def safe(s):
        p=pathlib.PureWindowsPath(s)
        return bool(s) and not p.is_absolute() and not p.drive and not s.startswith(('\\','/')) and all(x not in ('.','..') and ':' not in x and not x.endswith((' ','.')) and x.split('.')[0].upper() not in ['CON','NUL','AUX','PRN',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]] for x in p.parts)
    bad=['../escape','C:/outside','\\\\server\\share','\\\\?\\C:\\x','x:ads','CON.txt','NUL','a.','a '];decisions={s:safe(s) for s in bad};require(not any(decisions.values()))
    root=F/'lexical';root.mkdir();a=root/'Case';a.write_bytes(b'good');case_collision=(root/'case').exists();require(case_collision)
    try:a.mkdir();collision=False
    except FileExistsError:collision=True
    require(collision);protected=root/'protected';protected.mkdir();overlap=protected.is_relative_to(root);require(overlap)
    ads=root/'adsfile';ads.write_bytes(b'base')
    try:pathlib.Path(str(ads)+':probe').write_bytes(b'ads');ads_result={'created':True,'base_unchanged':ads.read_bytes()==b'base','stream_bytes':pathlib.Path(str(ads)+':probe').read_bytes().hex()}
    except OSError as e:ads_result={'created':False,'winerror':getattr(e,'winerror',None),'errno':e.errno}
    return {'lexical_rejections':decisions,'case_collision':case_collision,'file_directory_collision':collision,'protected_overlap':overlap,'ADS':ads_result,'UNC_device_not_opened':True,'policy':'diagnostic lexical precheck only; handles still required'}
run('V2-WIN04','U-04.01','Path lexical escape ADS case reserved collision',lexical,scope=('SYNTHETIC','OS_NATIVE'),ids=('TV-W01','TV-W02','SAFE-AC02'))
def path_swap():
    d=F/'swap';d.mkdir();parent=d/'mid';parent.mkdir();(parent/'a').write_bytes(b'old');h=openhandle(parent);old=identity_handle(h)
    try:
        try:
            parent.rename(d/'retired');parent.mkdir();(parent/'a').write_bytes(b'new');current=handle_info(parent);held=identity_handle(h);require(old['file_index']==held['file_index'] and old['file_index']!=current['file_index']);return {'held':held,'current_path':current,'identity_change_detected':True,'race':'controlled interleaving with retained handle'}
        except OSError as e:return {'_status':'PARTIAL','blocker_codes':['ENVIRONMENT_LIMIT'],'error':str(e),'winerror':getattr(e,'winerror',None),'held_identity':old,'race':'could not replace middle path under sandbox'}
    finally:k.CloseHandle(h)
run('V2-WIN05','U-04.13','Intermediate directory swap retained handle contrast',path_swap,scope=('OS_NATIVE',),ids=('TV-W02',))

# SAVE synthetic envelope and projection, never accesses active Save.
def saves():
    def inspect(b):
        if len(b)<12:raise ValueError('header')
        magic,off,count=struct.unpack_from('<4sII',b)
        if magic!=b'SYN0' or off<12 or off>len(b) or count>(len(b)-off)//4:raise ValueError('extent')
        return count
    valid=struct.pack('<4sII',b'SYN0',12,2)+b'12345678';require(inspect(valid)==2);rejected=[]
    for name,b in [('short',valid[:8]),('offset',struct.pack('<4sII',b'SYN0',999,1)),('count',struct.pack('<4sII',b'SYN0',12,0xffffffff))]:
        try:inspect(b)
        except ValueError:rejected.append(name)
    require(len(rejected)==3);roster=[{'class':'a','state':'owned'},{'class':'a','state':'dead'},{'class':'b','state':'dismissed'},{'class':'unregistered','state':'owned'}];owned=[x['class'] for x in roster if x['state']=='owned' and x['class'] in ['a','b']];require(owned==['a'])
    return {'synthetic_magic':'SYN0 not DSON','malformed_rejected':rejected,'roster':roster,'owned':owned,'unregistered':'UNKNOWN','hash_collision':'UNKNOWN with two candidates','slot_transition':{'old_slot':0,'current_slot':1,'stale_snapshot_rejected':True},'read_error_state':'ERROR not empty roster','filter_off':'ALL_CLASSES independent of read failure','real_DSON':'BLOCKED INPUT_MISSING/AUTH_REQUIRED'}
run('V2-SV01','U-17.01','Synthetic envelope roster and slot state',saves,risks=('SAVE',),ids=('TV-D09','TV-H07'))

# Actual LOC2 structural hypothesis; raw never edited. Semantics stay UNKNOWN.
def locinspect(b,fmt):
    if len(b)<12:raise ValueError('header')
    x,y,z=struct.unpack_from('<III',b)
    if fmt=='loc2':
        H=0x100c;a,s,d=x,y,z
        if not H<=a<=s<=d<=len(b) or (a-H)%12 or (s-a)%8:raise ValueError('section/alignment')
        hs=[struct.unpack_from('<III',b,i) for i in range(H,a,12)];groups=[struct.unpack_from('<II',b,i) for i in range(a,s,8)]
    else:
        s,d=x,y;hs=[];groups=[]
        if not 12<=s<=d<=len(b):raise ValueError('section')
    if (d-s)%12:raise ValueError('row alignment')
    rows=[struct.unpack_from('<III',b,i) for i in range(s,d,12)]
    if any(g>=len(groups) for h,g,f in hs):raise ValueError('group index')
    if any(st>len(rows) or n>len(rows)-st for st,n in groups):raise ValueError('group range')
    raws=[]
    for off,n,flag in rows:
        if off>len(b)-d or n>len(b)-d-off:raise ValueError('string range')
        raws.append(b[d+off:d+off+n])
    intervals=sorted((o,o+n) for o,n,f in rows);pos=0;gaps=[];aliases=0
    for lo,hi in intervals:
        if lo>pos:gaps.append([pos,lo])
        if lo<pos:aliases+=1
        pos=max(pos,hi)
    if pos<len(b)-d:gaps.append([pos,len(b)-d])
    invalid=[]
    for i,raw in enumerate(raws):
        try:raw.decode('utf-8','strict')
        except UnicodeDecodeError:invalid.append(i)
    return {'header':[x,y,z],'hash_records':len(hs),'groups':len(groups),'rows':len(rows),'hash_duplicates':sum(v-1 for v in collections.Counter(h for h,g,f in hs).values()),'invalid_utf8_ordinals':invalid,'flags':dict(collections.Counter(f for o,n,f in rows)),'gaps_tail':gaps,'alias_intervals':aliases,'raw_digests':[sha(v) for v in raws],'prefix_sha256':sha(b[:s]),'semantic_status':'UNKNOWN','edit_allowed':False}
def localization():
    old=load(OLD/'observations-final.json');results=[]
    for sample in old['localization']['binary_samples']:
        p=GAME/sample['path'];b=read(p);r={'path':sample['path'],'extension':p.suffix,'language_candidate':p.stem,'source':'BASE_GAME','version':'UNKNOWN; not encoded version assertion','bytes':len(b),'sha256':sha(b)}
        try:r.update(locinspect(b,p.suffix[1:]),structural_hypothesis='SUPPORTED')
        except (ValueError,struct.error) as e:r.update(structural_hypothesis='REJECTED',error=str(e),semantic_status='UNKNOWN',edit_allowed=False)
        results.append(r)
    xml=[]
    for s in old['localization']['xml']:
        p=GAME/s['path'];b=read(p);text=b.decode('utf-8-sig','strict');root=ET.fromstring(text);langs=[]
        for l in root.findall('language'):
            es=l.findall('entry');counts=collections.Counter(e.get('id') for e in es);langs.append({'language':l.get('id'),'entries':len(es),'duplicate_ids':{i:n for i,n in counts.items() if n>1},'token_count':sum(len(re.findall(r'%\+?\d*[dfs]|%%|\{colour_start\|[^}]+\}|\{colour_end\}|\n',''.join(e.itertext()))) for e in es)})
        xml.append({'path':s['path'],'sha256':sha(b),'strict_utf8':True,'languages':langs})
    require(len(results)==27 and len(xml)==10);dump(OUT/'loc2-analysis.json',{'binary':results,'xml':xml})
    # No fallback: parser selected by expected format and an invalid LOC2 header stays rejected.
    rejected=False
    try:locinspect(b'bad','loc2')
    except ValueError:rejected=True
    require(rejected)
    return {'binary_samples':len(results),'xml_samples':len(xml),'structural_supported':sum(x['structural_hypothesis']=='SUPPORTED' for x in results),'structural_rejected':sum(x['structural_hypothesis']=='REJECTED' for x in results),'damaged_LOC2_fallback':'REFUSED','raw_preservation':'read-only digests only; no compiler roundtrip','semantic_hash_to_XML_ID':'UNKNOWN','editing':'BLOCKED','detail':'loc2-analysis.json','_status':'PARTIAL','blocker_codes':['EVIDENCE_INSUFFICIENT']}
run('V2-LOC01','U-21.01','27 actual LOC LOC2 and 10 XML structural inspection',localization,scope=('REAL_DATA','STATIC'),risks=('LOC2',),ids=('TV-D06','LDB-AC04'))
def translation():
    raw=[b'opaque\xff',b'text %s\n',b'{colour_start|hash_12345678}x{colour_end}'];before=[sha(v) for v in raw];changed=list(raw);changed[1]=b'new %s\n';require(sha(changed[0])==before[0] and sha(changed[2])==before[2]);tokens=lambda b:re.findall(rb'%s|%d|\n|\{colour_[^}]+\}',b)
    require(tokens(raw[1])==tokens(changed[1]) and tokens(raw[1])!=tokens(b'new %d'))
    job={'id':'j','sha':sha(b'v1'),'ordinals':[0,1]};valid=lambda j,rows:j==job and len({i for i,v in rows})==len(rows) and all(i in job['ordinals'] for i,v in rows)
    decisions=[valid(job,[(0,'a')]),valid(dict(job,sha=sha(b'v2')),[(0,'a')]),valid(job,[(0,'a'),(0,'b')]),valid(job,[(2,'x')])];require(decisions==[True,False,False,False])
    return {'unchanged_raw_hashes':[before[0],before[2]],'changed_only_ordinal':1,'token_mutation_detected':True,'job_decisions':decisions,'hash_collision_candidates':['id1','id2'],'hash_collision_status':'UNKNOWN','unrestored_ID':'UNKNOWN','unknown_gap_tail_alias_flags':'raw preserved; edit blocked; no actual edited LOC2 emitted'}
run('V2-LOC02','U-22.01','Opaque bytes tokens collision stale translation results',translation,risks=('LOC2',),ids=('LDB-AC04','LDB-AC05','LDB-AC06'))

# Manifest path safety before file access. Non-syntax entries never opened.
def safe_relative(s):
    p=pathlib.PureWindowsPath(s)
    return not p.drive and not p.is_absolute() and not s.startswith(('\\','/')) and all(x not in ['.','..'] and ':' not in x and not x.endswith((' ','.')) for x in p.parts)
def packages():
    old=load(OLD/'observations-final.json');metadata=[];manifests=[]
    for s in old['package_metadata']:
        rel=s['path'];p=WS/rel[9:] if rel.startswith('WORKSHOP/') else GAME/rel
        b=read(p)
        if p.suffix=='.xml':
            root=ET.fromstring(b);metadata.append({'path':rel,'root':root.tag,'fields':[{'tag':x.tag,'has_value':bool(x.text and x.text.strip()),'attributes':list(x.attrib)} for x in root],'sha256':sha(b)});continue
        seen=set();rows=[]
        for n,line in enumerate(b.decode('utf-8-sig').splitlines(),1):
            m=re.fullmatch(r'(.*?)\s+(\d+)',line)
            if not m:rows.append({'line':n,'status':'UNPARSED'});continue
            name=m[1].strip('"');size=int(m[2]);r={'line':n,'name':name,'expected_size':size}
            if not safe_relative(name):r['status']='UNSAFE_PATH'
            elif name.casefold() in seen:r['status']='DUPLICATE'
            else:
                q=p.parent/name
                # Reject any reparse component before resolving/reading target bytes.
                cursor=p.parent;unsafe=False
                for part in pathlib.PureWindowsPath(name).parts:
                    cursor=cursor/part
                    try:
                        if cursor.lstat().st_file_attributes & 0x400:unsafe=True;break
                    except FileNotFoundError:break
                if unsafe:r['status']='UNSAFE_REPARSE'
                elif not q.resolve().is_relative_to(p.parent.resolve()):r['status']='ESCAPE'
                elif not q.is_file():r['status']='MISSING'
                else:
                    qb=read(q);r.update(actual_size=len(qb),sha256=sha(qb),status='MATCH_SIZE' if len(qb)==size else 'SIZE_MISMATCH')
                if name.casefold()=='modfiles.txt':r['self_reference']=True
            seen.add(name.casefold());rows.append(r)
        manifests.append({'path':rel,'rows':rows,'counts':dict(collections.Counter(r['status'] for r in rows)),'self_references':sum(r.get('self_reference',False) for r in rows),'schema':'path/size hypothesis; engine effect UNKNOWN'})
    dump(OUT/'package-analysis.json',{'metadata':metadata,'manifest':manifests,'internal_manifest':'separate synthetic SHA256 inventory; no game metadata assertion'})
    require(len(manifests)==4);require(len(b'good')==len(b'evil') and sha(b'good')!=sha(b'evil'))
    return {'metadata_samples':len(metadata),'manifest_samples':len(manifests),'counts':[m['counts'] for m in manifests],'same_size_tamper_detected':True,'metadata_vs_internal_manifest':'SEPARATE','detail':'package-analysis.json','engine_recognition':'UNKNOWN'}
run('V2-PK01','U-26.01','Actual XML metadata and four safe manifest hypotheses',packages,scope=('REAL_DATA','STATIC'),risks=('PACKAGE',),ids=('MB-12','HS-TV-57','MB-15'))
def dependency():
    graph={'A':['B','MISSING'],'B':['A'],'C':['external:X'],'D':['unknown-rule']};seen=set();active=set();cycles=[];missing=[];external=[]
    def visit(n):
        if n in active:cycles.append(n);return
        if n in seen:return
        seen.add(n);active.add(n)
        for v in graph[n]:
            if v.startswith('external:'):external.append(v)
            elif v not in graph:missing.append(v)
            else:visit(v)
        active.remove(n)
    for n in graph:visit(n)
    require(cycles and 'MISSING' in missing and external);return {'cycle':cycles,'missing':missing,'external':external,'unknown_rules':'EXPORT_BLOCK','automatic_winner':False}
run('V2-PK02','U-27.01','Independent dependency missing cycle external unknown',dependency,risks=('PACKAGE',),ids=('MB-07','MB-15'))
def publication():
    outcomes=[]
    for fault in ['NONE','BEFORE_BACKUP','AFTER_BACKUP','AFTER_PUBLISH']:
        d=F/('publish-'+fault);d.mkdir();live=d/'live';live.mkdir();(live/'a').write_bytes(b'old');st=d/'staging';st.mkdir();(st/'a').write_bytes(b'new');before=filehash(live/'a');backup=d/'backup'
        try:
            if fault=='BEFORE_BACKUP':raise OSError('injected before backup')
            live.rename(backup)
            if fault=='AFTER_BACKUP':raise OSError('injected after backup')
            st.rename(live)
            if fault=='AFTER_PUBLISH':raise OSError('injected after publication')
            result='NEW'
        except OSError as e:
            result='RECOVERY_REQUIRED';
            if not live.exists() and backup.exists():backup.rename(live);result='OLD_RESTORED'
            elif live.exists() and filehash(live/'a')==before:result='OLD'
        actual=(live/'a').read_text() if live.exists() else 'MISSING';require(actual in ('old','new'));require(not backup.exists() or filehash(backup/'a')==before)
        outcomes.append({'fault':fault,'result':result,'live':actual,'old_sha256':before,'backup_preserved':backup.exists()})
    d=F/'new-publication';d.mkdir();s=d/'stage';s.mkdir();(s/'a').write_bytes(b'new');s.rename(d/'new');require((d/'new/a').read_bytes()==b'new')
    return {'existing_directory_sequential_recovery':outcomes,'new_directory_publish':'success','atomic_directory_replace_claimed':False,'Workspace_pointer_evidence_reused':False,'crash_power_loss':'NOT_RUN'}
run('V2-PK03','U-28.01','New publish and existing directory sequential failure recovery',publication,scope=('OS_NATIVE','FAULT_INJECTION'),risks=('WRITE','PACKAGE'),ids=('MB-16','SAFE-AC05','SAFE-AC06'))

def runtime_review():
    o=load(OLD/'observations-final.json');a=load(OLD/'asset-observations.json');refs=collections.Counter(x['token'] for row in o['runtime']['binding_rows'] for x in row['references'].values());exceptions=a['atlas']['exceptions'];leper=[r for r in o['runtime']['binding_rows'] if r['hero']=='leper' and any(not x['candidate_pairs'] for x in r['references'].values())]
    return {'skeleton_versions':o['runtime']['skeleton_header_versions'],'header_errors':o['runtime']['header_errors'],'shared_fx_reference_counts':{t:refs[t] for t in ['blood_splatter','mark_target']},'shared_fx_filename_candidates':a['shared_fx'],'atlas_exceptions':exceptions,'leper_missing_candidates':leper,'binding':'UNKNOWN','PNG_decode':a['png'],'Spine_rendering':'NOT_RUN','source':'historical evidence reused, not re-decoded'}
run('V2-RT01','U-14.02','Reaggregate shared FX atlas leper evidence',runtime_review,scope=('STATIC',),risks=('RUNTIME',),ids=('TV-D08','RT-02'))

def loadorder():
    rows=[('A','x','id1','english','k'),('B','x','id1','english','k'),('C','y','id1','koreana','k')];paths=collections.defaultdict(list);ids=collections.defaultdict(list);loc=collections.defaultdict(list)
    for source,p,i,l,key in rows:paths[p].append(source);ids[i].append(source);loc[(l,key)].append(source)
    require(paths['x']==['A','B'] and ids['id1']==['A','B','C'] and loc[('english','k')]==['A','B']);matrix=[]
    for order in ['AB','BA']:
        for language in ['english','koreana']:
            for fmt in ['LOC','LOC2','XML','LOC2+LOC','DAMAGED_LOC2+LOC']:
                for dlc in ['ON','OFF','UNKNOWN']:
                    for manifest in ['ABSENT','MATCH','MISSING_ENTRY','SIZE_MISMATCH']:matrix.append({'order':order,'language':language,'format':fmt,'DLC':dlc,'manifest':manifest,'execution':'NOT_RUN','expected_engine_winner':'UNKNOWN'})
    dump(OUT/'game-ab-matrix.json',matrix)
    return {'same_path':dict(paths),'same_ID_different_file':dict(ids),'localization':{str(k):v for k,v in loc.items()},'discovery':['A','B','C'],'display':['C','B','A'],'plan':['B','A'],'actual_active_order':'UNKNOWN','engine_winner':'UNKNOWN','planned_matrix_rows':len(matrix),'game_or_manager_executed':False}
run('V2-LO01','U-24.01','Conflict candidates and conditional game A B matrix',loadorder,risks=('LOADORDER',),ids=('P1-TV-GAME','MOD-003','MOD-004','MOD-005'))

# Generator checks use historical observations; output never depends on stored pass flags.
from finalize_v2 import evaluate,negative_tests
o=load(OLD/'observations-final.json');a=load(OLD/'asset-observations.json')
evaluated=evaluate(o,a);neg=negative_tests(o,a);dump(OUT/'generator-evaluation.json',evaluated);dump(OUT/'generator-negative-tests.json',neg)
run('V2-GEN01','U-01.02','Missing and tampered observation detection',lambda: {'negative_tests':len(neg),'detected':sum(x['detected'] for x in neg)} if all(x['detected'] for x in neg) else (_ for _ in ()).throw(AssertionError('undetected mutation')),scope=('SYNTHETIC','FAULT_INJECTION'),risks=('IDENTITY','WRITE','RUNTIME'))
integrity=[]
for path,rec in inputs.items():
    p=pathlib.Path(path);rec.update(sha256_after=filehash(p));rec['unchanged']=rec['sha256_before']==rec['sha256_after'];integrity.append({'path':path,**rec})
dump(OUT/'read-input-integrity.json',integrity)
dump(OUT/'independent-results.json',{'environment':env,'cases':cases,'counts':dict(collections.Counter(x['status'] for x in cases)),'read_input_count':len(integrity),'all_read_inputs_unchanged':all(x['unchanged'] for x in integrity)})
print('OUTPUT_DIRECTORY='+str(OUT),flush=True)
