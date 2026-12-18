# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Targeted independent diagnostics. All execution writes are in sandbox temporary output."""
from prepare_v3 import *
import copy,os,platform,ctypes,struct,tempfile,time,importlib.util,base64,gzip
from finalize_v3 import evaluate,negative_tests
OUT=pathlib.Path(tempfile.mkdtemp(prefix='dd-v3-run-'));results=load(R/'new-independent-results-v3.json') if '--generator-only' in sys.argv else []
def write(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def case(cid,parent,name,fn,scope='OS_NATIVE'):
    if '--generator-only' in sys.argv:return
    try:actual=fn();status=actual.pop('_status','PASS')
    except Exception as e:actual={'error':type(e).__name__,'message':str(e)};status='FAIL'
    results.append({'id':cid,'parent':parent,'name':name,'status':status,'scope':scope,'actual':actual,'product_acceptance':'NOT_RUN'})
def native_environment():
    k=ctypes.WinDLL('kernel32',use_last_error=True);u=ctypes.WinDLL('user32',use_last_error=True);vol=ctypes.create_unicode_buffer(261);fs=ctypes.create_unicode_buffer(261)
    ok=k.GetVolumePathNameW(str(OUT),vol,261);ok2=k.GetVolumeInformationW(vol.value,None,0,None,None,None,fs,261)
    sid=ctypes.c_ulong();k.ProcessIdToSessionId(os.getpid(),ctypes.byref(sid));u.OpenInputDesktop.restype=ctypes.c_void_p;desk=u.OpenInputDesktop(0,False,0x0100);err=ctypes.get_last_error()
    if desk:u.CloseDesktop(ctypes.c_void_p(desk))
    return {'os':platform.platform(),'python':sys.version,'fixture_volume':vol.value,'filesystem':fs.value,'volume_success':bool(ok and ok2),'process_session':sid.value,'input_desktop_access':bool(desk),'desktop_error':0 if desk else err,'is_admin':bool(ctypes.windll.shell32.IsUserAnAdmin()),'VM_isolation':'UNKNOWN; no approved VM identified or launched','ACL_ENOSPC':'NOT_RUN; no ACL/policy/volume changes','power_loss':'NOT_RUN forbidden on host'}
env=native_environment();write('environment-native.json',env)
def links():
    d=OUT/'links';d.mkdir();(d/'target').mkdir();(d/'target/a').write_bytes(b'old');r={}
    for kind in ['symlink','junction','hardlink']:
        try:
            if kind=='symlink':os.symlink(d/'target',d/kind,target_is_directory=True)
            elif kind=='hardlink':os.link(d/'target/a',d/kind)
            else:
                p=subprocess.run(['cmd','/c','mklink','/J',str(d/kind),str(d/'target')],capture_output=True);r[kind]={'exit_code':p.returncode,'stdout':p.stdout.decode('utf-8',errors='replace'),'stderr':p.stderr.decode('utf-8',errors='replace')}
                if p.returncode:continue
            attrs=(d/kind).lstat().st_file_attributes
            r[kind]={'created':True,'reparse':bool(attrs&0x400),'samefile':os.path.samefile(d/kind,d/'target/a' if kind=='hardlink' else d/'target')}
        except OSError as e:r[kind]={'created':False,'winerror':e.winerror,'errno':e.errno}
    return {'attempts':r,'safe_path_effect':'NOT_RUN if link creation unavailable','_status':'PARTIAL' if any(not x.get('created') for x in r.values()) else 'PASS'}
case('V3-W01','U-04.10','Isolated native link capability with target present',links)
def handle_swap():
    from ctypes import wintypes
    k=ctypes.WinDLL('kernel32',use_last_error=True);k.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE];k.CreateFileW.restype=wintypes.HANDLE
    d=OUT/'identity';d.mkdir();p=d/'file';p.write_bytes(b'old');handle=k.CreateFileW(str(p),0x80000000,7,None,3,0,None)
    if handle==ctypes.c_void_p(-1).value:raise ctypes.WinError(ctypes.get_last_error())
    class INFO(ctypes.Structure):_fields_=[('volume',ctypes.c_ulonglong),('id',ctypes.c_ubyte*16)]
    k.GetFileInformationByHandleEx.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD];k.CloseHandle.argtypes=[wintypes.HANDLE]
    info=INFO();ok=k.GetFileInformationByHandleEx(handle,18,ctypes.byref(info),ctypes.sizeof(info));before=bytes(info.id).hex()
    q=d/'replacement';q.write_bytes(b'new')
    try:os.replace(q,p);swapped=True;error=None
    except OSError as e:swapped=False;error=e.winerror
    info2=INFO();ok2=k.GetFileInformationByHandleEx(handle,18,ctypes.byref(info2),ctypes.sizeof(info2));k.CloseHandle(handle)
    assert ok and ok2 and before==bytes(info2.id).hex()
    new=k.CreateFileW(str(p),0x80000000,7,None,3,0,None);info3=INFO();ok3=k.GetFileInformationByHandleEx(new,18,ctypes.byref(info3),ctypes.sizeof(info3));k.CloseHandle(new)
    assert ok3
    return {'_status':'PASS' if swapped else 'PARTIAL','held_identity':before,'held_identity_after':bytes(info2.id).hex(),'reopened_identity':bytes(info3.id).hex(),'replace_succeeded':swapped,'replace_error':error,'identity_changed':before!=bytes(info3.id).hex(),'scope_limit':'single file handle only; parent/intermediate replacement protocol and product pre/post-open guard remain NOT_RUN'}
case('V3-W02','U-04.11','Held handle versus reopened path identity after replacement attempt',handle_swap)
def response_loss():
    d=OUT/'receipt';d.mkdir();(d/'old').write_bytes(b'old');effects=[]
    def op(opid,lose=False):
        receipt=d/opid
        if receipt.exists():return json.loads(receipt.read_text())
        effects.append(opid);receipt.write_text(json.dumps({'id':opid,'state':'COMMITTED'}))
        if lose:raise TimeoutError('injected lost response, not disk/ACL fault')
        return json.loads(receipt.read_text())
    try:op('one',True)
    except TimeoutError:pass
    a=op('one');b=op('one');assert a==b and effects==['one'] and (d/'old').read_bytes()==b'old'
    return {'effects':len(effects),'query':a,'retry':b,'old_sha256':h((d/'old').read_bytes()),'limit':'single-process file-backed miniature; no product receipt service or crash durability'}
case('V3-W03','U-08.05','Response loss and receipt retry separated from ACL ENOSPC',response_loss,'SYNTHETIC')
def corrupt_recovery():
    expected={'a':{'size':3,'sha256':h(b'old')}};d=OUT/'recovery';d.mkdir();(d/'a').write_bytes(b'old');before=h((d/'a').read_bytes())
    def strict(s):
        def pairs(xs):
            z={}
            for k,v in xs:
                if k in z:raise ValueError('duplicate key')
                z[k]=v
            return z
        return json.loads(s,object_pairs_hook=pairs)
    def inspect(j,p,m):
        try:
            journal=strict(j);pointer=strict(p);manifest=strict(m)
            if journal['state'] not in ['PREPARING','PREPARED','COMMITTED'] or pointer['revision']!='old' or manifest!=expected:raise ValueError('mismatch')
            actual={x.name:{'size':x.stat().st_size,'sha256':h(x.read_bytes())} for x in d.iterdir()}
            if actual!=manifest:raise ValueError('file set')
            return 'PRESERVE_OLD'
        except (ValueError,TypeError,KeyError):return 'READ_ONLY_BLOCKED'
    good=[json.dumps({'state':'PREPARED'}),json.dumps({'revision':'old'}),json.dumps(expected)];observed={}
    for i in range(3):
        for label,bad in [('missing',''),('truncated','{'),('duplicate','{"state":"PREPARED","state":"COMMITTED"}' if i==0 else '{"revision":"old","revision":"new"}' if i==1 else '{"a":{},"a":{}}')]:
            x=good.copy();x[i]=bad;key=f'{i}-{label}';observed[key]=inspect(*x);assert observed[key]=='READ_ONLY_BLOCKED'
    wrong=good.copy();wrong[2]='{}';observed['manifest-set-mismatch']=inspect(*wrong);assert observed['manifest-set-mismatch']=='READ_ONLY_BLOCKED'
    for iteration in range(2):assert inspect(*good)=='PRESERVE_OLD'
    assert before==h((d/'a').read_bytes())
    return {'rejected':observed,'rerun_results':['PRESERVE_OLD']*2,'old_hash_unchanged':True,'limit':'independent conservative inspection model; no full product recovery, pointer promotion, GC or power-loss test'}
case('V3-W04','U-11.01','Missing corrupt duplicate journal pointer manifest and rerun',corrupt_recovery,'SYNTHETIC')
def external_checkpoint_matrix():
    rows=[]
    for point in ['PREPARING','staging','PREPARED','promote','pointer','COMMITTED']:
        d=OUT/('external-'+point);d.mkdir();(d/'old').mkdir()
        for n in ['a','b']:(d/'old'/n).write_bytes(b'old')
        (d/'pointer').write_bytes(b'old');pre={n:h((d/'old'/n).read_bytes()) for n in ['a','b']}
        p=subprocess.Popen([sys.executable,str(R/'external_checkpoint_child.py'),str(d),point],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        import concurrent.futures
        try:
            with concurrent.futures.ThreadPoolExecutor() as ex:
                f=ex.submit(p.stdout.readline)
                try:ready=f.result(timeout=8).strip()
                except concurrent.futures.TimeoutError:p.kill();p.wait();raise AssertionError('checkpoint signal timeout')
            assert ready=='READY:'+point,ready
            p.kill();p.wait(timeout=8)
        finally:
            if p.poll() is None:p.kill();p.wait()
        expected='new' if point in ['pointer','COMMITTED'] else 'old';reads=[]
        for _ in range(2):
            selected=(d/'pointer').read_text();values=[(d/selected/n).read_text() for n in ['a','b']];reads.append([selected,values]);assert selected==expected and values==[expected,expected]
        after={n:h((d/'old'/n).read_bytes()) for n in ['a','b']};assert after==pre
        rows.append({'checkpoint':point,'ready':ready,'termination':'parent Popen.kill / Windows TerminateProcess','exit_code':p.returncode,'observed_twice':reads,'old_before':pre,'old_after':after,'last_good_unchanged':True})
    return {'rows':rows,'scope':'external process kill at six checkpoints; independent fixture only; pointer read twice is not full recovery service or power-loss proof'}
case('V3-W05','U-07.01','External termination at six checkpoint signals with last-good protection',external_checkpoint_matrix)
e=load(R/'expected-inventory-v3.json');o=load(OLD/'observations-final.json');a=load(OLD/'asset-observations.json')
a['qt_legacy_evidence']=e['qt_legacy_evidence']
historical=evaluate(o,a,e);write('historical-reassessment-v3.json',historical)
# Fresh per-file header results from an independent read, compared with prepared inventory.
rows=[]
for x in e['skeletons']:
    b=(GAME/x['path']).read_bytes();pos=0;values=[]
    for _ in range(2):
        n=0
        for shift in range(0,35,7):
            v=b[pos];pos+=1;n|=(v&127)<<shift
            if v<128:break
        n-=1;values.append(b[pos:pos+n].decode('utf-8') if n>=0 else None);pos+=max(n,0)
    rows.append({'path':x['path'],'size':len(b),'sha256':h(b),'version':values[1]})
o['runtime']['skeleton_results']=rows
q=subprocess.run([sys.executable,'-c',"print('before_import',flush=True); import PySide6.QtWebEngineWidgets; print('after_import',flush=True)"],capture_output=True,text=True,timeout=15)
a['qt_import_execution']={'events':q.stdout.splitlines(),'exit_code':q.returncode,'stderr':q.stderr};write('qt-import-execution.json',a['qt_import_execution'])
normal=evaluate(o,a,e);tests=negative_tests(o,a,e)
assert len(tests)>=47 and all(x['detected'] for x in tests),[(x['name'],x['result']) for x in tests if not x['detected']]
assert all(x['status']=='PASS' for x in normal.values()),normal
write('generator-negative-tests-v3.json',{'normal_control':normal,'negative_tests':tests,'detected':sum(x['detected'] for x in tests),'total':len(tests),'normal_scope':'historical evidence supplemented by NEW per-file headers and NEW Qt import execution; historical gaps remain BLOCKED separately'})
write('skeleton-observations-v3.json',rows);write('new-independent-results-v3.json',results)
write('run-summary.json',{'output':str(OUT),'new_tests':len(results),'generator_negatives':len(tests),'normal_pass':len(normal)})
print('TRANSFER:'+base64.b64encode(gzip.compress(json.dumps({p.name:p.read_text(encoding='utf-8') for p in OUT.glob('*.json')}).encode())).decode())
