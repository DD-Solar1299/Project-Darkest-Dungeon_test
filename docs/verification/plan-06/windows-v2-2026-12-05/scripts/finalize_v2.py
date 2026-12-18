# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Independent observation evaluator. No product code. Missing evidence never passes."""
import copy,hashlib,json,pathlib
R=pathlib.Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
def evaluate(o,a):
    out={}
    def check(cid,fn):
        try:
            ok,actual=fn();out[cid]={'status':'PASS' if ok else 'FAIL','actual_result':actual}
        except (KeyError,TypeError,IndexError,ValueError,AttributeError,OSError) as e:
            out[cid]={'status':'BLOCKED','blocker_codes':['EVIDENCE_INSUFFICIENT'],'actual_result':{'error':type(e).__name__,'missing_or_invalid':str(e)}}
    def bundle():
        rows=o['bundle_integrity'];actual=[]
        for x in rows:
            p=R.parent/'plan-06-verification-20261205'/x['path'];b=p.read_bytes();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();s=digest(b)
            actual.append({'path':x['path'],'blob':blob,'sha256':s,'match':blob==x['expected_blob']==x['actual_blob'] and s==x['sha256']})
        assertion=len(rows)==14 and all(x['match'] for x in actual)
        return assertion,{'files':len(rows),'blob_matches':sum(x['match'] for x in actual),'inspected_files':actual,'inspection_time':'v2 generator execution, historical source bundle re-read'}
    check('U-01.02',bundle)
    for i in range(6):
        def snapshot(i=i):
            x=o['diagnostics']['snapshot_process_exit'][i];expected='new' if x['checkpoint'] in ('pointer','COMMITTED') else 'old'
            reads=x['observed'];ok=x['exit_code']==17 and len(reads)==2 and all(v[0]==expected and v[1]==[expected,expected] for v in reads) and bool(x['old_before']) and x['old_before']==x['old_after']
            return ok,{k:x[k] for k in ['checkpoint','exit_code','observed','old_before','old_after']}
        check(f'U-07.{i+1:02}',snapshot)
    def writer():
        x=o['diagnostics']['writer_lock'];c=x['competing'];r=x['released']
        return c['blocked'] is True and c['errno']==13 and r['blocked'] is False,{'competing':c,'released':r}
    check('U-09.01',writer)
    def header():
        x=o['runtime'];vs=x['skeleton_header_versions'];es=x['header_errors'];n=sum(vs.values())
        return n>0 and len(es)==0 and set(vs)<= {'2.1.25','2.1.27'}, {'versions':vs,'parsed':n,'errors':es,'body_parse':x['body_parse']}
    check('U-13.01',header)
    def bindings():
        rows=o['runtime']['binding_rows'];refs=[(r['hero'],r['skill'],f,x['token'],x['candidate_pairs']) for r in rows for f,x in r['references'].items()]
        missing=[{'hero':h,'skill':s,'field':f,'token':t} for h,s,f,t,ps in refs if not ps]
        return bool(rows) and bool(refs),{'rows':len(rows),'references':len(refs),'candidate_refs':sum(bool(x[4]) for x in refs),'missing_count':len(missing),'missing':missing,'binding':'UNKNOWN'}
    check('U-14.01',bindings)
    check('U-16.01',lambda:(a['qt_webengine_import']=='PASS',{'import_result':a['qt_webengine_import'],'creation_rendering':'NOT_RUN in historical evidence'}))
    def replacement():
        x=o['diagnostics']['nonempty_directory_replace'];ok=x['replaced'] is False and isinstance(x['winerror'],int) and x['winerror']!=0 and bool(x['old_before']) and x['old_before']==x['old_after']
        return ok,{k:x[k] for k in ['replaced','winerror','errno','old_before','old_after']}
    check('U-28.01',replacement)
    return out

def negative_tests(o,a):
    tests=[]
    def trial(name,cid,mut):
        x,y=copy.deepcopy(o),copy.deepcopy(a);mut(x,y);r=evaluate(x,y)[cid]
        tests.append({'name':name,'case_id':cid,'detected':r['status']!='PASS','result':r})
    for key,cid in [('bundle_integrity','U-01.02'),('runtime','U-13.01'),('runtime','U-14.01')]:trial('missing '+key+' '+cid,cid,lambda x,y,k=key:x.pop(k))
    for key,cid in [('writer_lock','U-09.01'),('nonempty_directory_replace','U-28.01'),('snapshot_process_exit','U-07.01')]:trial('missing '+key,cid,lambda x,y,k=key:x['diagnostics'].pop(k))
    trial('missing import','U-16.01',lambda x,y:y.pop('qt_webengine_import'))
    trial('blob mismatch','U-01.02',lambda x,y:x['bundle_integrity'][0].update(actual_blob='0'*40))
    trial('missing sha256','U-01.02',lambda x,y:x['bundle_integrity'][0].pop('sha256'))
    for i in range(6):
        cid=f'U-07.{i+1:02}'
        trial('wrong observed pointer '+cid,cid,lambda x,y,i=i:x['diagnostics']['snapshot_process_exit'][i]['observed'][0].__setitem__(0,'wrong'))
        trial('missing observed '+cid,cid,lambda x,y,i=i:x['diagnostics']['snapshot_process_exit'][i].pop('observed'))
        trial('wrong generation '+cid,cid,lambda x,y,i=i:x['diagnostics']['snapshot_process_exit'][i]['observed'][0][1].__setitem__(0,'torn'))
    trial('race unexpectedly acquired','U-09.01',lambda x,y:x['diagnostics']['writer_lock']['competing'].update(blocked=False))
    trial('release still blocked','U-09.01',lambda x,y:x['diagnostics']['writer_lock']['released'].update(blocked=True))
    trial('header error','U-13.01',lambda x,y:x['runtime']['header_errors'].append({'error':'injected'}))
    trial('empty versions','U-13.01',lambda x,y:x['runtime'].update(skeleton_header_versions={}))
    trial('missing binding candidates','U-14.01',lambda x,y:next(iter(x['runtime']['binding_rows'][0]['references'].values())).pop('candidate_pairs'))
    trial('empty bindings','U-14.01',lambda x,y:x['runtime'].update(binding_rows=[]))
    trial('import failure','U-16.01',lambda x,y:y.update(qt_webengine_import='ImportError'))
    trial('normal hash changed','U-28.01',lambda x,y:x['diagnostics']['nonempty_directory_replace'].update(old_after={}))
    trial('replacement unexpectedly succeeded','U-28.01',lambda x,y:x['diagnostics']['nonempty_directory_replace'].update(replaced=True))
    return tests
