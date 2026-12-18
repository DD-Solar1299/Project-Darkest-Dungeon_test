# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Read-only source preparation. Never derive expected inventory from observations."""
import pathlib,json,hashlib,re,collections,subprocess,sys,os,tempfile
R=pathlib.Path(__file__).resolve().parent; BASE=R.parent; OLD=BASE/'plan-06-verification-20261205'; V2=BASE/'plan-06-verification-v2-20261205'
GAME=pathlib.Path('<GAME_ROOT>')
def h(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
OUT=pathlib.Path(os.environ.get('DD_V3_OUT',tempfile.gettempdir()))/'dd-plan06-v3-output'
def dump(p,x):
    if p.is_relative_to(R):p=OUT/p.relative_to(R)
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':
    preserved={str(p.relative_to(BASE)):h(p.read_bytes()) for d in [OLD,V2] for p in d.rglob('*') if p.is_file()}
    dump(R/'original-before.json',preserved)
    tree=load(OLD/'references/github-tree.json');bundle=[]
    for e in tree['tree']:
        if e['type']!='blob' or not e['path'].startswith('docs/verification/plan-06/'):continue
        rel='references/bundle/'+e['path'].split('plan-06/',1)[1];b=(OLD/rel).read_bytes()
        blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        if blob!=e['sha']:raise ValueError('pinned bundle mismatch '+rel)
        bundle.append({'path':rel,'sha256':h(b),'expected_blob':e['sha'],'actual_blob':blob,'match':True})
    paths=sorted(p for p in (GAME/'heroes').rglob('*') if p.is_file())
    # Current fixed-input inventory is independently scanned, then matched against historical per-file fingerprints.
    previous={x['path']:x for x in load(OLD/'observations-final.json')['input_integrity']}
    skels=[];bindings=[];inputs=[]
    def read(p):
        b=p.read_bytes();rel=p.relative_to(GAME).as_posix();sha=h(b);old=previous.get(rel)
        inputs.append({'path':rel,'size':len(b),'sha256':sha,'historical_match':bool(old and sha==old.get('sha256_before')==old.get('sha256_after'))})
        return b
    def header(b):
        pos=0;out=[]
        for _ in range(2):
            n=0
            for shift in range(0,35,7):
                v=b[pos];pos+=1;n|=(v&127)<<shift
                if v<128:break
            else:raise ValueError('varint')
            n-=1
            if n<0:out.append(None);continue
            out.append(b[pos:pos+n].decode('utf-8'));pos+=n
        return out[1]
    for p in paths:
        if p.suffix=='.skel':
            b=read(p);skels.append({'path':p.relative_to(GAME).as_posix(),'size':len(b),'sha256':h(b),'version':header(b)})
    for p in paths:
        if not p.name.endswith('.art.darkest'):continue
        for ln,line in enumerate(read(p).decode('utf-8-sig').splitlines(),1):
            if not line.strip().startswith(('combat_skill:','combat_move_skill:')):continue
            f=dict(re.findall(r'\.(\w+)\s+"([^"]*)"',line));row={'hero':p.parent.name,'skill':f.get('id'),'references':{}}
            for field in ['anim','fx','targfx','targchestfx','targheadfx']:
                if field not in f:continue
                role='anim' if field=='anim' else 'fx';token=f[field]
                candidates=[q.relative_to(GAME).as_posix() for q in paths if q.suffix=='.skel' and q.stem.endswith('.'+token) and q.parent==p.parent/role and q.with_suffix('.atlas').is_file()]
                row['references'][field]={'token':token,'candidate_pairs':candidates}
            bindings.append({'source':p.relative_to(GAME).as_posix(),'line':ln,'row':row})
    fixture={'a':{'size':3,'sha256':h(b'old')},'b':{'size':3,'sha256':h(b'old')}}
    expected={'schema':3,'source':'pinned Git tree + separately scanned fixed game input + probe.py literal fixture specification','bundle':bundle,'checkpoints':['PREPARING','staging','PREPARED','promote','pointer','COMMITTED'],'snapshot_old':fixture,'replacement_old':{'a':fixture['a']},'skeletons':skels,'bindings':bindings,'input_fingerprints':inputs,'fixed_input_eligible':all(x['historical_match'] for x in inputs),'limitations':'Historical skeleton observations contain counts only. Per-file historical completeness cannot be retroactively proved; historical U-13.01 BLOCKED. Current independent scan is new evidence, not a fabricated historical list.'}
    expected['qt_legacy_evidence']={name:h((OLD/name).read_bytes()) for name in ['asset_probe.py','asset-observations.json','asset-stderr.log','execution-transcript.md']}
    dump(R/'expected-inventory-v3.json',expected)
    print(json.dumps({'output':str(OUT),'bundle':len(bundle),'skeletons':len(skels),'bindings':len(bindings),'historical_fingerprint_matches':sum(x['historical_match'] for x in inputs),'inputs':len(inputs)}))
    import gzip,base64
    print('TRANSFER:'+base64.b64encode(gzip.compress(json.dumps({p.name:p.read_text(encoding='utf-8') for p in OUT.glob('*.json')}).encode())).decode())
