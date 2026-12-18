# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Independent diagnostic evaluator, not product implementation.
Expected inventory is a separate, fingerprinted input; never infer it from observations.
Missing required evidence -> BLOCKED; present contradictions -> FAIL.
"""
import copy,hashlib,json,pathlib,importlib.util,collections
R=pathlib.Path(__file__).resolve().parent;OLD=R.parent/'plan-06-verification-20261205'
def strict_json(text):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError('duplicate JSON key '+k)
            out[k]=v
        return out
    return json.loads(text,object_pairs_hook=pairs)
def load_inventory(path,expected_sha256):
    """The caller supplies the reviewed digest; never calculate its expected value from this file."""
    if not expected_sha256:raise ValueError('reviewed inventory digest required')
    b=pathlib.Path(path).read_bytes()
    if hashlib.sha256(b).hexdigest()!=expected_sha256:raise ValueError('inventory provenance mismatch')
    e=strict_json(b.decode('utf-8-sig'))
    if e['schema']!=3:raise ValueError('unsupported inventory schema')
    return e
def required(x,key):return x[key]
def unique(rows,key):
    ks=[key(x) for x in rows]
    return len(ks)==len(set(ks))
def evaluate(o,a,expected=None):
    out={}
    def check(cid,fn):
        try:
            if not expected:raise KeyError('trusted expected inventory')
            ok,detail=fn();out[cid]={'status':'PASS' if ok else 'FAIL','actual_result':detail}
        except (KeyError,TypeError,IndexError,ValueError,AttributeError,OSError) as e:
            out[cid]={'status':'BLOCKED','reason':'required evidence missing or malformed','error':str(e)}
    def bundle():
        rows=o['bundle_integrity'];exp=expected['bundle']
        # Read the pinned files; equality includes unique path, expected blob and content hash.
        actual=[]
        for x in rows:
            p=pathlib.PurePosixPath(x['path'])
            if p.is_absolute() or '..' in p.parts:return False,{'unsafe_path':x['path']}
            b=(OLD/p).read_bytes();actual.append((x['path'],hashlib.sha256(b).hexdigest(),hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()))
            for k in ['sha256','expected_blob','actual_blob']:required(x,k)
        target={x['path']:(x['sha256'],x['expected_blob']) for x in exp}
        ok=unique(rows,lambda x:x['path']) and set(target)=={x['path'] for x in rows} and all(target[p]==(s,b) for p,s,b in actual)
        ok=ok and all((x['sha256'],x['expected_blob'])==target.get(x['path']) and x['actual_blob']==x['expected_blob'] for x in rows)
        return ok,{'files':len(rows),'expected_files':len(target)}
    check('U-01.02',bundle)
    for i in range(6):
        def snap(i=i):
            xs=o['diagnostics']['snapshot_process_exit'];x=xs[i];cps=expected['checkpoints']
            for k in ['checkpoint','exit_code','observed','old_before','old_after']:required(x,k)
            sequence=[r['checkpoint'] for r in xs];v='new' if i>=4 else 'old'
            ok=sequence==cps and x['checkpoint']==cps[i] and x['exit_code']==17 and x['observed']==[[v,[v,v]]]*2
            ok=ok and x['old_before']==x['old_after']==expected['snapshot_old']
            return ok,{'checkpoint':x['checkpoint'],'sequence':sequence,'preimage_matches':x['old_before']==expected['snapshot_old']}
        check(f'U-07.{i+1:02}',snap)
    def writer():
        x=o['diagnostics']['writer_lock'];c=x['competing'];r=x['released']
        return c['blocked'] is True and c['errno']==13 and r['blocked'] is False,x
    check('U-09.01',writer)
    def header():
        if expected['fixed_input_eligible'] is not True:raise ValueError('fixed input historical fingerprint mismatch')
        x=o['runtime'];rows=x['skeleton_results'];exp=expected['skeletons']
        for r in rows:
            for k in ['path','size','sha256','version']:required(r,k)
        counts=dict(collections.Counter(r['version'] for r in exp))
        ok=unique(rows,lambda r:r['path']) and sorted(rows,key=lambda r:r['path'])==sorted(exp,key=lambda r:r['path'])
        return ok and x['skeleton_header_versions']==counts and x['header_errors']==[],{'files':len(rows),'expected':len(exp),'counts':x['skeleton_header_versions'],'scope':'headers only; no runtime body/render claim'}
    check('U-13.01',header)
    def bindings():
        if expected['fixed_input_eligible'] is not True:raise ValueError('fixed input historical fingerprint mismatch')
        rows=o['runtime']['binding_rows'];exp=[x['row'] for x in expected['bindings']]
        for row in rows:
            required(row,'hero');required(row,'skill')
            for ref in row['references'].values():
                required(ref,'token');required(ref,'candidate_pairs')
        # Source-order preserves separate Action occurrences; full field/candidate equality catches substitution.
        return rows==exp,{'rows':len(rows),'expected_rows':len(exp),'scope':'exact historical candidate-search mapping, engine binding UNKNOWN'}
    check('U-14.01',bindings)
    def qt():
        import_result=a['qt_webengine_import']
        if 'qt_import_execution' in a:
            x=a['qt_import_execution'];events=x['events'];code=x['exit_code']
            return import_result=='PASS' and code==0 and events==['before_import','after_import'],x
        # Historical adapter: verify preserved source, actual stdout, empty stderr and exit transcript.
        # Do not invent before/after log events that were never recorded.
        proof=a['qt_legacy_evidence'];expected_proof=expected['qt_legacy_evidence']
        if proof!=expected_proof:return False,{'error':'legacy provenance mismatch'}
        data={}
        for name,digest in expected_proof.items():
            raw=(OLD/name).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=digest:return False,{'error':'legacy file fingerprint mismatch','path':name}
            data[name]=raw.decode('utf-8-sig')
        source=data['asset_probe.py'];transcript=data['execution-transcript.md'];stdout=strict_json(data['asset-observations.json'])
        ok=source.index('from PySide6.QtWebEngineWidgets import QWebEngineView')<source.index("'qt_webengine_import':'PASS'")
        ok=ok and '위 최종 4회 실행 exit 0' in transcript and data['asset-stderr.log']=='' and stdout['qt_webengine_import']==import_result=='PASS'
        return ok,{'scope':'historical import only; no view/render claim','exit_evidence':'preserved execution-transcript.md final four runs exit0','source_and_stdout_provenance_verified':True,'legacy_files':list(expected_proof)}
    check('U-16.01',qt)
    def replacement():
        x=o['diagnostics']['nonempty_directory_replace']
        ok=x['replaced'] is False and type(x['winerror']) is int and x['winerror']!=0 and x['old_before']==x['old_after']==expected['replacement_old']
        return ok,{'winerror':x['winerror'],'preimage_matches':x['old_before']==expected['replacement_old']}
    check('U-28.01',replacement)
    return out

def negative_tests(o,a,e):
    spec=importlib.util.spec_from_file_location('preserved_v2',R.parent/'plan-06-verification-v2-20261205/finalize_v2.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    m.evaluate=lambda x,y:evaluate(x,y,e)
    tests=m.negative_tests(o,a)
    def trial(name,cid,fn):
        x,y,z=copy.deepcopy(o),copy.deepcopy(a),copy.deepcopy(e);fn(x,y,z);r=evaluate(x,y,z)[cid]
        tests.append({'name':name,'case_id':cid,'detected':r['status']!='PASS','result':r})
    trial('11-01 repeated bundle 14 times','U-01.02',lambda x,y,z:x.update(bundle_integrity=[x['bundle_integrity'][0]]*14))
    def swap(x,y,z):xs=x['diagnostics']['snapshot_process_exit'];xs[0],xs[1]=xs[1],xs[0]
    trial('11-02 swapped PREPARING staging','U-07.01',swap)
    trial('11-03 duplicate PREPARING','U-07.02',lambda x,y,z:x['diagnostics']['snapshot_process_exit'][1].update(checkpoint='PREPARING'))
    def delete_b(x,y,z):
        for k in ['old_before','old_after']:x['diagnostics']['snapshot_process_exit'][0][k].pop('b')
    trial('11-04 delete b in both inventories','U-07.01',delete_b)
    trial('11-05 header count 411 to 1','U-13.01',lambda x,y,z:x['runtime'].update(skeleton_header_versions={'2.1.27':1}))
    trial('11-06 remove first Action','U-14.01',lambda x,y,z:x['runtime']['binding_rows'].pop(0))
    trial('11-07 remove reference field','U-14.01',lambda x,y,z:x['runtime']['binding_rows'][0]['references'].pop('anim'))
    def empty(x,y,z):
        for r in x['runtime']['binding_rows']:
            for f in r['references'].values():f['candidate_pairs']=[]
    trial('11-08 empty all candidates','U-14.01',empty)
    trial('11-09 duplicate Action replaces second','U-14.01',lambda x,y,z:x['runtime']['binding_rows'].__setitem__(1,copy.deepcopy(x['runtime']['binding_rows'][0])))
    trial('11-10 wrong candidate filename','U-14.01',lambda x,y,z:x['runtime']['binding_rows'][0]['references']['anim']['candidate_pairs'].__setitem__(0,'heroes/wrong.skel'))
    def wrong_hash(x,y,z):
        for k in ['old_before','old_after']:x['diagnostics']['nonempty_directory_replace'][k]['a']['sha256']='0'*64
    trial('11-11 same wrong hash before and after','U-28.01',wrong_hash)
    trial('no expected inventory','U-13.01',lambda x,y,z:z.clear())
    trial('missing skeleton row','U-13.01',lambda x,y,z:x['runtime']['skeleton_results'].pop())
    trial('duplicate skeleton substitutes row','U-13.01',lambda x,y,z:x['runtime']['skeleton_results'].__setitem__(1,copy.deepcopy(x['runtime']['skeleton_results'][0])))
    trial('Qt contradictory exit','U-16.01',lambda x,y,z:y['qt_import_execution'].update(exit_code=1))
    trial('Qt missing after log','U-16.01',lambda x,y,z:y['qt_import_execution'].update(events=['before_import']))
    trial('missing provenance sha','U-13.01',lambda x,y,z:x['runtime']['skeleton_results'][0].pop('sha256'))
    trial('fixed-input provenance mismatch','U-13.01',lambda x,y,z:z.update(fixed_input_eligible=False))
    def legacy_missing(x,y,z):y.pop('qt_import_execution');y.pop('qt_legacy_evidence')
    trial('missing all historical import execution proof','U-16.01',legacy_missing)
    def legacy_wrong(x,y,z):y.pop('qt_import_execution');y['qt_legacy_evidence']['asset_probe.py']='0'*64
    trial('historical import proof fingerprint tampered','U-16.01',legacy_wrong)
    def legacy_contradiction(x,y,z):y.pop('qt_import_execution');y['qt_webengine_import']='ImportError'
    trial('historical import claim contradicts completed stdout','U-16.01',legacy_contradiction)
    return tests
