"""Independent synthetic diagnostic. Not a product parser/compiler or game override engine.
No original game writes, no game execution, no imported third-party application code.
LOC table layout from user-supplied loc2_translator_wizard.html, lines 897-1105.
"""
import struct, hashlib, json, platform, re, zipfile, sys
from pathlib import Path, PurePosixPath
from collections import Counter, defaultdict
from defusedxml import ElementTree as ET
H=0x100c
sha=lambda b: hashlib.sha256(b).hexdigest()
def pack(*x): return struct.pack('<'+'I'*len(x),*x)
def u(b,o,n): return struct.unpack_from('<'+'I'*n,b,o)
results=[]
def run(id, desc, fn):
    try: results.append(dict(id=id,description=desc,status='PASS',observed=fn()))
    except Exception as e: results.append(dict(id=id,description=desc,status='FAIL',observed=repr(e)))
def require(c,m='condition failed'):
    if not c: raise ValueError(m)
def fixture(fmt='loc2', raws=None, flags=(3,7,11), gap=b'', tail=b''):
    if raws is None: raws=['First %s\n'.encode()+b'\0','둘째 %+d %%'.encode()+b'\0',b'<c>'+b'ABCDEF'+b'Color</c>']
    if fmt=='loc2':
        # Arbitrary synthetic hash values, two hash records share group 0; group 1 singleton.
        hr=pack(10,0,99,20,0,88,30,1,77); vl=pack(0,2,2,1)
        a=H+len(hr); b=a+len(vl); d=b+12*len(raws)
        prefix=pack(a,b,d)+bytes(H-12)+hr+vl
    else:
        b=24; d=b+12*len(raws); prefix=pack(b,d,123)+pack(10,20,30)
    data=bytearray(gap); infos=[]
    for raw,flag in zip(raws,flags,strict=True):
        infos.append(pack(len(data),len(raw),flag));data.extend(raw)
    return prefix+b''.join(infos)+data+tail

def inspect(blob, fmt):
    # Explicit format, no automatic damaged-LOC2 -> LOC fallback.
    require(len(blob)>=12,'header'); x,y,z=u(blob,0,3)
    if fmt=='loc2':
        a,b,d=x,y,z; require(H<=a<=b<=d<=len(blob),'sections');require((a-H)%12==0 and (b-a)%8==0,'table alignment')
        hs=[u(blob,i,3) for i in range(H,a,12)]; ls=[u(blob,i,2) for i in range(a,b,8)]
    else:
        b,d=x,y; require(12<=b<=d<=len(blob) and (b-12)%12==0,'sections');hs=[];ls=[]
    require((d-b)%12==0,'string alignment'); rows=[u(blob,i,3) for i in range(b,d,12)]
    for h,j,k in hs: require(j<len(ls),'hash group')
    for start,count in ls: require(start<=len(rows) and count<=len(rows)-start,'group extent')
    raw=[]; intervals=[]
    for o,n,f in rows:
        require(o<=len(blob)-d and n<=len(blob)-d-o,'string extent');raw.append(blob[d+o:d+o+n]);intervals.append((o,o+n))
    pos=0; compact=True
    for lo,hi in sorted(intervals):
        if lo!=pos: compact=False
        pos=max(pos,hi)
    compact=compact and pos==len(blob)-d
    return dict(fmt=fmt,prefix=blob[:b],base=d,rows=rows,raw=raw,hs=hs,ls=ls,compact=compact)

def replace(blob,fmt,changes):
    v=inspect(blob,fmt)
    if not changes: return blob # original bytes exact; not a recompilation
    require(v['compact'],'unknown gaps/alias/tail: no edits')
    out=[];data=bytearray()
    for i,(o,n,f) in enumerate(v['rows']):
        raw=changes.get(i,v['raw'][i]);out.append(pack(len(data),len(raw),f));data.extend(raw)
    require(all(isinstance(k,int) and 0<=k<len(out) for k in changes),'bad index')
    return v['prefix']+b''.join(out)+data

def roundtrip(fmt):
    b=fixture(fmt);v=inspect(b,fmt); require(replace(b,fmt,{})==b)
    c=replace(b,fmt,{1:'새로운 문장 %+d %%'.encode()+b'\0'});w=inspect(c,fmt)
    require(v['prefix']==w['prefix'] and v['hs']==w['hs'] and v['ls']==w['ls'])
    require([r[2] for r in v['rows']]==[r[2] for r in w['rows']]);require([i for i in range(3) if v['raw'][i]!=w['raw'][i]]==[1]);require(w['rows'][2][0]!=v['rows'][2][0]);return {'format':fmt,'rows':3,'changed_rows':[1],'flags':[r[2] for r in w['rows']],'hash_records':len(v['hs']),'groups':len(v['ls']),'noop_sha256':sha(b),'edited_sha256':sha(c)}
run('LL-L01','Synthetic LOC2 selected edit, offsets, flags, alias group, untouched bytes',lambda:roundtrip('loc2'))
run('LL-L02','Synthetic legacy LOC selected edit and preserved prefix',lambda:roundtrip('loc'))
def reject_cases():
    b=fixture();a,s,d=u(b,0,3)
    cases={'truncated':b[:11],'bad_section':pack(4,s,d)+b[12:],'hash_group':b[:H+4]+pack(999)+b[H+8:],'value_range':b[:a]+pack(99,2)+b[a+8:],'string_length':b[:s+4]+pack(0xffffffff)+b[s+8:],'short_data':b[:-1]}
    rejects=[]
    for name,v in cases.items():
        try: inspect(v,'loc2')
        except (ValueError,struct.error): rejects.append(name)
    require(len(rejects)==len(cases));return rejects
run('LL-L03','Malformed LOC2 structures rejected',reject_cases)
def opaque():
    b=fixture(raws=[b'\xff\x80\0',b'unchanged\0',b'<c>ABCDEFColor</c>']);v=inspect(b,'loc2');c=replace(b,'loc2',{1:b'edited\0'});require(inspect(c,'loc2')['raw'][0]==v['raw'][0]);require(v['raw'][0].decode('utf-8',errors='replace').encode()!=v['raw'][0]);g=fixture(gap=b'\xaa',tail=b'\xbb');require(replace(g,'loc2',{})==g)
    try:replace(g,'loc2',{0:b'edit'});raise AssertionError('edit allowed')
    except ValueError:pass
    return {'invalid_utf8_raw_preserved':True,'replacement_decode_is_lossy':True,'gap_tail_edit_blocked':True,'noop_byte_equal':True}
run('LL-L04','Opaque raw bytes and unsupported gaps/tail',opaque)
TOKEN=re.compile(r'\{colour_start\|hash_[0-9a-fA-F]{8}\}|\{colour_end\}|%%|%\+d|%d|%s|\n')
def signature(t):return TOKEN.findall(t)
def xml_tests():
    xml=b'<root><language id="english"><entry id="dialogue"><![CDATA[First %s\n]]></entry><entry id="dialogue"><![CDATA[Second %+d %%]]></entry></language><language id="koreana"><entry id="dialogue">First</entry></language></root>'
    root=ET.fromstring(xml);rows=[(l.attrib['id'],e.attrib['id'],e.text) for l in root for e in l];require(len(rows)==3 and rows[0][1]==rows[1][1]);
    require(signature('First %s\n')==signature('첫째 %s\n'));require(signature('First %s\n')!=signature('첫째 %d'));require(signature('%+d %%')!=signature('%d %%'))
    require(signature('{colour_start|hash_12345678}X{colour_end}')!=signature('{colour_start|hash_12345679}X{colour_end}'))
    try: ET.fromstring(b'<!DOCTYPE root [<!ENTITY x "boom">]><root>&x;</root>');raise AssertionError('entity accepted')
    except ET.EntitiesForbidden if hasattr(ET,'EntitiesForbidden') else Exception as e:
        require(type(e).__name__=='EntitiesForbidden','unexpected XML result')
    return {'ordered_english_duplicates':2,'koreana_count':1,'group_cardinality_mismatch':True,'token_negative_cases':3,'entity_blocked':True}
run('LL-L05','XML repeated entries, language count and known token signatures',xml_tests)
def import_gate():
    job={'id':'job1','source_sha':sha(b'old'),'indices':{0,1}}
    def validate(j,rows):
        if j['id']!=job['id'] or j['source_sha']!=job['source_sha']:return False
        ix=[i for i,t in rows];return len(ix)==len(set(ix)) and set(ix)<=job['indices'] and all(isinstance(t,str) for i,t in rows)
    cases=[validate(job,[(0,'A')]),validate(dict(job,source_sha=sha(b'new')),[(0,'A')]),validate(job,[(0,'A'),(0,'B')]),validate(job,[(2,'A')])];require(cases==[True,False,False,False]);return cases
run('LL-L06','Translation result scope, stale source, duplicate and out-of-range index',import_gate)
def hash_candidate():
    groups={10:['key.one','key.two'],20:['key.three']};res=lambda h:('UNRESOLVED' if not groups.get(h) else 'AMBIGUOUS' if len(groups[h])>1 else 'CANDIDATE_ONLY');out={str(h):res(h) for h in (10,20,30)};require(list(out.values())==['AMBIGUOUS','CANDIDATE_ONLY','UNRESOLVED']);return out
run('LL-L07','Synthetic hash collision and missing ID classification',hash_candidate)
# The following model is only internal planning/candidate detection, not the game engine.
def profile():
    mods={'A':{'path':'heroes/x.info.darkest','id':'hero_x','bytes':'A'},'B':{'path':'heroes/x.info.darkest','id':'hero_x','bytes':'B'},'C':{'path':'heroes/y.info.darkest','id':'hero_x','bytes':'C'}}
    def plan(order,active):
        require(len(order)==len(set(order)),'duplicate mod');return [m for m in order if m in active]
    a=plan(['A','B','C'],{'A','B'});b=plan(['B','A','C'],{'A','B'});require(a==['A','B'] and b==['B','A']);return {'plan_AB':a,'plan_BA':b,'documented_same_path_priority_hypothesis':[a[0],b[0]],'game_winner':'UNKNOWN','inactive_C_excluded':True}
run('LL-O01','Profile order reversal; separate expected official same-file priority from actual result',profile)
def conflicts():
    rows=[('A','x.info.darkest','hero_x',b'A'),('B','x.info.darkest','hero_x',b'B'),('C','y.info.darkest','hero_x',b'C'),('D','z.info.darkest','hero_z',b'A')]
    p=defaultdict(list);i=defaultdict(list);h=defaultdict(list)
    for source,path,key,raw in rows:p[path].append(source);i[key].append(source);h[sha(raw)].append(source)
    require(p['x.info.darkest']==['A','B'] and i['hero_x']==['A','B','C'] and h[sha(b'A')]==['A','D']);return {'same_path':p['x.info.darkest'],'same_id':i['hero_x'],'same_bytes':h[sha(b'A')],'confirmed_game_conflict':False}
run('LL-O02','Same path, same ID and same bytes independent evidence',conflicts)
def manifest():
    disk={'data/a.txt':b'abc','data/b.txt':b'xyz','data/unlisted.txt':b'x'};entries=[('data/a.txt',3),('data/b.txt',4),('data/missing.txt',1),('../outside',1),('data/a.txt',3)];seen=set();status=[]
    for name,n in entries:
        path=PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts: s='INVALID_PATH'
        elif name in seen:s='DUPLICATE'
        elif name not in disk:s='MISSING_ON_DISK'
        elif len(disk[name])!=n:s='SIZE_MISMATCH'
        else:s='MATCH_SIZE'
        status.append(s);seen.add(name)
    require(status==['MATCH_SIZE','SIZE_MISMATCH','MISSING_ON_DISK','INVALID_PATH','DUPLICATE']);return {'status':status,'unlisted':sorted(set(disk)-seen),'game_exposure':'UNKNOWN'}
run('LL-O03','Synthetic manifest candidate diagnostics',manifest)
def localization_conflicts():
    rows=[('A','english','k',0,'a1'),('A','english','k',1,'a2'),('B','koreana','k',0,'b1'),('B','english','k',0,'b2')]
    keys=defaultdict(list)
    for s,l,k,o,v in rows: keys[(l,k)].append((s,o,v))
    require(len(keys['english','k'])==3 and len(keys['koreana','k'])==1);return {'english_candidates':keys['english','k'],'koreana_candidates':keys['koreana','k'],'winner':'UNKNOWN','duplicate_dialogue_not_overwritten':True}
run('LL-O04','Localization language and occurrence scoped conflict inventory',localization_conflicts)
def dlc_profile():
    roots=[('base',True),('dlc_x',False),('dlc_y',None),('A',True)];states={k:'CANDIDATE' if v is True else 'INACTIVE' if v is False else 'UNKNOWN' for k,v in roots};require(states['dlc_y']=='UNKNOWN' and states['dlc_x']=='INACTIVE');return states
run('LL-O05','Disabled and unknown DLC state not treated as active',dlc_profile)
zip_path=Path('/mnt/data/heroes.zip');tree_path=Path('/mnt/data/DD_FolderTree.txt'); source={}
for p in (zip_path,tree_path):
    if p.exists():source[p.name]=sha(p.read_bytes())
if zip_path.exists():
    with zipfile.ZipFile(zip_path) as z:
        names=z.namelist();source['zip_entries']=len(names);source['loc_xml_manifest_entries']=[n for n in names if re.search(r'\.loc2?$|\.xml$|modfiles\.txt$',n,re.I)]
if tree_path.exists():
    t=tree_path.read_bytes().decode('cp949');source['tree_file_name_matches']=len(re.findall(r'\.loc2?\b|\.string_table\.xml|modfiles\.txt|project\.xml',t,re.I));source['tree_localization_folder_mentions']=sum('localization' in l.lower() for l in t.splitlines())
print(json.dumps({'environment':{'platform':platform.platform(),'python':sys.version.split()[0]},'scope':'synthetic diagnostics only; no native game LOC/LOC2 compilation, no game engine','source':source,'results':results,'pass':sum(r['status']=='PASS' for r in results),'fail':sum(r['status']=='FAIL' for r in results)},ensure_ascii=False,indent=2))
if any(r['status']=='FAIL' for r in results):sys.exit(1)
