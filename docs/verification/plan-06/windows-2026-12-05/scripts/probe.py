# DEIDENTIFIED ARCHIVAL SOURCE: replace <GAME_ROOT>, <LOCAL_REPO>, <GIT_EXE> locally before use.
# This copy was not rerun; original executed script remains local.
"""PLAN-06 independent diagnostics. Writes only this newly created run directory.
No product imports, external code, game execution, Save access or network.
"""
import collections, ctypes, hashlib, importlib.metadata, json, os, platform, re
import sqlite3, struct, subprocess, sys, time, uuid, tempfile, xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parent
GAME=Path('<GAME_ROOT>')
REPO=Path('<LOCAL_REPO>')
WORKSHOP=GAME.parents[1]/'workshop/content/262060'
GIT=Path('<GIT_EXE>')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,indent=2)
def git(*args):return subprocess.check_output([str(GIT),'-C',str(REPO),*args],text=True).strip()
def inventory(base):
    return {p.relative_to(base).as_posix():{'size':p.stat().st_size,'sha256':sha(p)} for p in sorted(base.rglob('*')) if p.is_file()}
def snapshot_child(folder,point):
    d=Path(folder); (d/'journal').write_text('PREPARING')
    if point=='PREPARING':os._exit(17)
    stage=d/'staging';stage.mkdir()
    for name in ['a','b']:
        with (stage/name).open('xb') as f:f.write(b'new');f.flush();os.fsync(f.fileno())
    if point=='staging':os._exit(17)
    (d/'journal').write_text('PREPARED')
    if point=='PREPARED':os._exit(17)
    stage.rename(d/'new')
    if point=='promote':os._exit(17)
    with (d/'next').open('xb') as f:f.write(b'new');f.flush();os.fsync(f.fileno())
    os.replace(d/'next',d/'pointer')
    if point=='pointer':os._exit(17)
    (d/'journal').write_text('COMMITTED');os._exit(17)
def lock_child(filename):
    import msvcrt
    with open(filename,'r+b') as f:
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError as e:print(json.dumps({'blocked':True,'errno':e.errno,'winerror':getattr(e,'winerror',None)}));return
        print(json.dumps({'blocked':False}));msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

if len(sys.argv)>1 and sys.argv[1]=='child':snapshot_child(sys.argv[2],sys.argv[3])
if len(sys.argv)>1 and sys.argv[1]=='lock':lock_child(sys.argv[2]);sys.exit()

out={'scope':'independent Windows experiments and read-only static actual-file observations; no product acceptance','environment':{},'diagnostics':{},'errors':[]}
env=out['environment'];env.update(os=platform.platform(),python=sys.version,sqlite=sqlite3.sqlite_version,architecture=platform.machine(),git_before={'head':git('rev-parse','HEAD'),'status':git('status','--short','--branch')})
for n in ['PySide6','pytest','Pillow']:
    try:env[n]=importlib.metadata.version(n)
    except importlib.metadata.PackageNotFoundError:env[n]=None
k32=ctypes.WinDLL('kernel32',use_last_error=True)
fs=ctypes.create_unicode_buffer(256)
ok=k32.GetVolumeInformationW('<VOLUME_ROOT>',None,0,None,None,None,fs,256)
env['filesystem']={'api_success':bool(ok),'type':fs.value,'last_error':ctypes.get_last_error() if not ok else 0}
env['time_kst']=__import__('datetime').datetime.now(__import__('datetime').timezone(__import__('datetime').timedelta(hours=9))).isoformat()
fixture=Path(tempfile.mkdtemp(prefix='dd-plan06-fixture-'))
env['fixture_location']='OS sandbox temporary directory; local path withheld'
for n in ['ro','workspace','export']:(fixture/n).mkdir()
(fixture/'ro/original').write_bytes(b'protected-synthetic-original')
protected_before=inventory(fixture/'ro')

# Source bundle identity checked against pinned Git blobs, not old PASS counts.
tree=json.loads((ROOT/'references/github-tree.json').read_text(encoding='utf-8'))
bundle=[]
for x in tree['tree']:
    if x['type']!='blob' or not x['path'].startswith('docs/verification/plan-06/'):continue
    p=ROOT/'references/bundle'/x['path'].split('plan-06/',1)[1];b=p.read_bytes()
    actual=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    bundle.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'expected_blob':x['sha'],'actual_blob':actual,'match':actual==x['sha']})
out['bundle_integrity']=bundle
out['historical_sha_list']=(ROOT/'references/bundle/PLAN-06-EVIDENCE-SHA256.txt').read_text()

# Read local product declarations without importing or executing them.
product=[]
for folder in ['src','backend']:
    for p in sorted((REPO/folder).rglob('*.py')):
        if '__pycache__' in p.parts:continue
        s=p.read_text(encoding='utf-8-sig');product.append({'path':p.relative_to(REPO).as_posix(),'sha256':sha(p),'not_implemented_count':s.count('NotImplementedError'),'definitions':re.findall(r'^\s*(?:class|def)\s+(\w+)',s,re.M)})
out['product_static']=product

# Independent two-file publication experiment: child process termination, not power loss.
crashes=[]
for checkpoint in ['PREPARING','staging','PREPARED','promote','pointer','COMMITTED']:
    d=fixture/'workspace'/checkpoint;d.mkdir();(d/'old').mkdir()
    for n in ['a','b']:(d/'old'/n).write_bytes(b'old')
    old=inventory(d/'old');(d/'pointer').write_text('old')
    rc=subprocess.run([sys.executable,'-B',str(__file__),'child',str(d),checkpoint]).returncode
    reads=[]
    for _ in range(2):
        ptr=(d/'pointer').read_text();reads.append([ptr,[(d/ptr/n).read_text() for n in ['a','b']]])
    expected='new' if checkpoint in ['pointer','COMMITTED'] else 'old'
    crashes.append({'checkpoint':checkpoint,'exit_code':rc,'expected':expected,'observed':reads,'old_before':old,'old_after':inventory(d/'old'),'pass':rc==17 and reads==[[expected,[expected,expected]]]*2 and old==inventory(d/'old')})
out['diagnostics']['snapshot_process_exit']=crashes

# Actual Windows byte range lock and actual share-denial replacement errors.
import msvcrt
lp=fixture/'workspace/writer.lock';lp.write_bytes(b'0')
with lp.open('r+b') as f:
    msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
    competing=json.loads(subprocess.check_output([sys.executable,'-B',str(__file__),'lock',str(lp)],text=True))
    msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
released=json.loads(subprocess.check_output([sys.executable,'-B',str(__file__),'lock',str(lp)],text=True))
out['diagnostics']['writer_lock']={'competing':competing,'released':released,'pass':competing['blocked'] and not released['blocked'],'limits':'No product writer lock, killed owner or reader lease/GC acceptance.'}
cf=k32.CreateFileW;cf.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p];cf.restype=ctypes.c_void_p
k32.CloseHandle.argtypes=[ctypes.c_void_p]
locks=[]
for boundary in ['workspace','export']:
    d=fixture/boundary;target=d/'last-good';target.write_bytes(b'last-good');stage=d/'replacement';stage.write_bytes(b'new')
    before=sha(target);h=cf(str(target),0x80000000,1,None,3,0x80,None)
    rec={'boundary':boundary,'handle_open':h not in (None,ctypes.c_void_p(-1).value),'before':before}
    if rec['handle_open']:
        try:os.replace(stage,target);rec['error']=None
        except OSError as e:rec.update(error=type(e).__name__,winerror=e.winerror,errno=e.errno)
        finally:k32.CloseHandle(h)
    rec['after']=sha(target);rec['pass']=rec.get('winerror') in [5,32,33] and rec['after']==before;locks.append(rec)
out['diagnostics']['actual_share_lock_errors']=locks

# Hardlink hazard demonstrated only between disposable synthetic files.
hp=fixture/'workspace/hardlink'
try:
    os.link(lp,hp)
    out['diagnostics']['hardlink']={'samefile':os.path.samefile(lp,hp),'link_count':lp.stat().st_nlink,'note':'Lexical disjointness does not establish independent storage. No writes through alias; no product path gate.'}
except OSError as e:out['diagnostics']['hardlink']={'status':'BLOCKED','winerror':e.winerror,'errno':e.errno}

# Actual directory replace behavior is separate from pointer publication.
pub=fixture/'export/directory';pub.mkdir();(pub/'old').mkdir();(pub/'old/a').write_bytes(b'old');(pub/'new').mkdir();(pub/'new/a').write_bytes(b'new')
pb=inventory(pub/'old')
try:os.replace(pub/'new',pub/'old');dr={'replaced':True}
except OSError as e:dr={'replaced':False,'winerror':e.winerror,'errno':e.errno}
dr.update(old_before=pb,old_after=inventory(pub/'old'),note='Independent OS observation only; no safe replacement or rollback implementation.')
out['diagnostics']['nonempty_directory_replace']=dr

# Actual assets read only, with per-file before/after hashes and complete path inventory.
paths=sorted(p for p in GAME.rglob('*') if p.is_file());out['game_inventory']=[{'path':p.relative_to(GAME).as_posix(),'size':p.stat().st_size} for p in paths]
selected={};after={}
def read(p):
    rel=p.relative_to(GAME).as_posix() if p.is_relative_to(GAME) else 'WORKSHOP/'+p.relative_to(WORKSHOP).as_posix()
    b=p.read_bytes();selected.setdefault(rel,{'sha256_before':hashlib.sha256(b).hexdigest(),'bytes':len(b)})
    after[rel]=p;return b
def spine_header(b):
    pos=0;values=[]
    for _ in range(2):
        n=0
        for shift in range(0,35,7):
            v=b[pos];pos+=1;n|=(v&127)<<shift
            if v<128:break
        else:raise ValueError('varint')
        if n==0:values.append(None);continue
        n-=1;v=b[pos:pos+n]
        if len(v)!=n:raise ValueError('short')
        values.append(v.decode('utf-8'));pos+=n
    return values[1]
versions=collections.Counter();skel_errors=[]
for p in paths:
    if p.suffix=='.skel' and p.is_relative_to(GAME/'heroes'):
        try:versions[spine_header(read(p))]+=1
        except Exception as e:skel_errors.append({'path':p.relative_to(GAME).as_posix(),'error':type(e).__name__})
out['runtime']={'skeleton_header_versions':dict(versions),'header_errors':skel_errors,'body_parse':'NOT_RUN','rendering':'NOT_RUN','binding_rows':[]}
for p in paths:
    if p.suffix!='.darkest' or not p.name.endswith('.art.darkest') or not p.is_relative_to(GAME/'heroes'):continue
    for line in read(p).decode('utf-8-sig').splitlines():
        if not line.strip().startswith(('combat_skill:','combat_move_skill:')):continue
        fields=dict(re.findall(r'\.(\w+)\s+"([^"]*)"',line))
        row={'hero':p.parent.name,'skill':fields.get('id'),'references':{}}
        for field in ['anim','fx','targfx','targchestfx','targheadfx']:
            if field not in fields:continue
            token=fields[field];role='anim' if field=='anim' else 'fx'
            candidates=[q for q in paths if q.suffix=='.skel' and q.stem.endswith('.'+token) and (q.parent==p.parent/role or (field.startswith('targ') and q.is_relative_to(GAME/'fx')))]
            row['references'][field]={'token':token,'candidate_pairs':[q.relative_to(GAME).as_posix() for q in candidates if q.with_suffix('.atlas').is_file()]}
        out['runtime']['binding_rows'].append(row)

# Atlas rectangular bounds from actual skin PNG header, no UV/mesh/render claim.
atlas_obs=[]
for hero,motion in [('bounty_hunter','attack_axe'),('grave_robber','attack_fade'),('grave_robber','attack_throw'),('leper','attack_hew')]:
    for p in (GAME/'heroes'/hero/'anim').glob('*'+motion+'*.atlas'):
        text=read(p).decode('utf-8-sig');lines=text.splitlines();page=next((s.strip() for s in lines if s.strip().endswith('.png')),None)
        declared=re.search(r'^size:\s*(\d+),\s*(\d+)',text,re.M);candidates=[]
        for q in (GAME/'heroes'/hero).rglob(page or '__absent__'):
            if q.parent.name!='anim':continue
            b=read(q);sz=list(struct.unpack('>II',b[16:24])) if b[:8]==b'\x89PNG\r\n\x1a\n' else None
            candidates.append({'path':q.relative_to(GAME).as_posix(),'png_header_size':sz})
        atlas_obs.append({'path':p.relative_to(GAME).as_posix(),'declared_size':list(map(int,declared.groups())) if declared else None,'role_texture_candidates':candidates,'limits':'PNG header only; no PNG decode or region/UV/mesh validation.'})
out['runtime']['atlas_observations']=atlas_obs

loc=[]
for p in paths:
    if p.suffix not in ['.loc','.loc2'] or not p.is_relative_to(GAME/'localization'):continue
    b=read(p);loc.append({'path':p.relative_to(GAME).as_posix(),'bytes':len(b),'header_hex':b[:32].hex(),'u32_header':list(struct.unpack('<'+'I'*(min(len(b),32)//4),b[:min(len(b),32)//4*4])),'limits':'Raw header observation; format and offset semantics unverified.'})
out['localization']={'binary_samples':loc,'xml':[]}
for p in (GAME/'localization').glob('*.xml'):
    b=read(p);rec={'path':p.relative_to(GAME).as_posix()}
    try:
        text=b.decode('utf-8-sig','strict');root=ET.fromstring(text);languages=[]
        for lang in root.findall('language'):
            entries=lang.findall('entry');ids=collections.Counter(e.get('id') for e in entries);tokens=collections.Counter()
            for e in entries:tokens.update(re.findall(r'%(?:\+?\d*(?:\.\d+)?[dfs]|%)',''.join(e.itertext())))
            languages.append({'id':lang.get('id'),'entries':len(entries),'duplicate_id_count':sum(v-1 for v in ids.values()),'printf_tokens':dict(tokens),'newline_entries':sum('\n' in ''.join(e.itertext()) for e in entries)})
        rec.update(strict_utf8=True,root=root.tag,languages=languages,cdata_sections=text.count('<![CDATA['),entity_references=len(re.findall(r'&(?:amp|lt|gt|quot|apos|#\d+);',text)))
    except Exception as e:rec.update(error=type(e).__name__)
    out['localization']['xml'].append(rec)

metadata=[]
samples=[GAME/'_windows/sample_project.xml']
for base in [GAME/'mods',WORKSHOP]:
    samples.extend(sorted(base.glob('*/project.xml'))[:4]);samples.extend(sorted(base.glob('*/modfiles.txt'))[:4])
for p in samples:
    if not p.is_file():continue
    b=read(p);rec={'path':p.relative_to(GAME).as_posix() if p.is_relative_to(GAME) else 'WORKSHOP/'+p.relative_to(WORKSHOP).as_posix(),'bytes':len(b)}
    if p.suffix=='.xml':
        try:r=ET.fromstring(b);rec.update(root=r.tag,field_tags=[c.tag for c in r],nonempty_tags=[c.tag for c in r if c.text and c.text.strip()])
        except Exception as e:rec['error']=type(e).__name__
    else:
        lines=b.decode('utf-8-sig').splitlines();rec.update(line_count=len(lines),blank_count=sum(not x for x in lines),first_line_shape=re.sub(r'[A-Za-z0-9가-힣_./\\-]+','X',lines[0]) if lines else '')
        checks=[]
        for line in lines:
            m=re.fullmatch(r'(.*?)\s+(\d+)',line)
            if not m:continue
            name=m[1].strip('"');q=p.parent/name
            if q.is_relative_to(p.parent) and '..' not in Path(name).parts and q.is_file():checks.append(q.stat().st_size==int(m[2]))
        rec['whitespace_path_size_hypothesis']={'parsed_existing':len(checks),'size_match':sum(checks),'note':'Hypothesis only; no game engine schema assertion.'}
    metadata.append(rec)
out['package_metadata']=metadata
executables=[p for p in paths if p.suffix.lower()=='.exe' and ('localization' in p.name.lower() or p.parent==GAME or p.parent==GAME/'_windows')]
out['executables']=[{'path':p.relative_to(GAME).as_posix(),'bytes':len(read(p))} for p in executables]
for p in [GAME/'manifest.json',GAME/'svn_revision.txt',GAME.parent.parent/'appmanifest_262060.acf']:
    if not p.is_file():continue
    if p.is_relative_to(GAME):b=read(p)
    else:b=p.read_bytes()
    if p.suffix=='.acf':
        t=b.decode('utf-8-sig');env['steam_buildid']=re.search(r'"buildid"\s+"(\d+)"',t).group(1)
        env['steam_manifest_sha256']=hashlib.sha256(b).hexdigest()
    elif p.name=='manifest.json':
        try:obj=json.loads(b);env['game_manifest_keys']=list(obj) if isinstance(obj,dict) else type(obj).__name__
        except Exception:env['game_manifest_format']='not JSON'
    else:env['svn_revision_raw_hex']=b.hex()
out['input_integrity']=[]
for rel,p in after.items():
    rec={'path':rel,**selected[rel],'sha256_after':sha(p)};rec['unchanged']=rec['sha256_before']==rec['sha256_after'];out['input_integrity'].append(rec)
out['protected_fixture']={'before':protected_before,'after':inventory(fixture/'ro'),'unchanged':protected_before==inventory(fixture/'ro')}
env['git_after']={'head':git('rev-parse','HEAD'),'status':git('status','--short','--branch')}
out['game_path_inventory_unchanged']=[{'path':p.relative_to(GAME).as_posix(),'size':p.stat().st_size} for p in sorted(GAME.rglob('*')) if p.is_file()]==out['game_inventory']
print(json.dumps(out,ensure_ascii=True,indent=2))
