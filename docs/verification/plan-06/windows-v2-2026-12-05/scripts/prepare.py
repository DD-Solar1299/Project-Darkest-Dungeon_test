# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
import pathlib,json,hashlib,shutil,subprocess,datetime,tempfile
R=pathlib.Path(__file__).resolve().parent
OLD=R.parent/'plan-06-verification-20261205'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
OUT=pathlib.Path(tempfile.mkdtemp(prefix='dd-v2-prep-'))
def write(p,o):
    p=OUT/p.relative_to(R);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf-8')
before={str(p.relative_to(OLD)):sha(p) for p in OLD.rglob('*') if p.is_file()}
write(R/'references/original-before.json',before)
tree=json.loads((R/'references/pinned-tree.json').read_text(encoding='utf-8'))
checks=[]
for e in tree['tree']:
    prefix='docs/verification/plan-06/windows-2026-12-05/'
    if e['type']=='blob' and e['path'].startswith(prefix):
        rel=e['path'][len(prefix):];p=OLD/'publication-final'/rel
        if not p.exists():checks.append({'path':rel,'missing':True});continue
        b=p.read_bytes();actual=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        checks.append({'path':rel,'expected_blob':e['sha'],'actual_blob':actual,'sha256':sha(p),'match':actual==e['sha']})
write(R/'references/pinned-local-comparison.json',checks)
for name in ['verification-results.json','verification-report.md','finalize.py','observations-final.json','asset-observations.json']:
    dest=OUT/'originals'/name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(OLD/name,dest)
for p in (R/'references').glob('*.json'):
    if p.name in ['pinned-tree.json','original-before.json','pinned-local-comparison.json']:continue
    o=json.loads(p.read_text(encoding='utf-8'));sc=o.get('structuredContent',{})
    # Connector wrappers can contain the page in either result or nested result.
    if 'result' in sc and isinstance(sc['result'],dict):sc=sc['result']
    text=sc.get('text','')
    if not text:
        for c in o.get('content',[]):
            if c.get('type')=='text':
                try:q=json.loads(c['text']);text=q.get('text','');break
                except (ValueError,AttributeError):pass
    if text:
        dest=OUT/'references'/p.with_suffix('.md').name;dest.write_text(text,encoding='utf-8')
print(OUT)
