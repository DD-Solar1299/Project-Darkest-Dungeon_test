"""Independent read-only static diagnostics. Not a Spine renderer or DSON decoder.
DSON envelope reference: https://github.com/robojumper/DarkestDungeonSaveEditor/blob/master/docs/dson.md
"""
import collections as C, hashlib, json, pathlib, re, struct, sys, zipfile, platform
from PIL import Image
from io import BytesIO
p=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data/heroes.zip')
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def pair(s): return tuple(map(int,s.split(',')))
def atlas(b):
    lines=b.decode('utf-8-sig').strip().splitlines(); page=lines[0].strip(); meta={}; rs=[]; cur=None
    for l in lines[1:]:
        if not l.strip(): continue
        if ':' not in l:
            cur={'name':l.strip()}; rs.append(cur)
        else:
            k,v=l.strip().split(':',1); (meta if cur is None else cur)[k]=v.strip()
    if not page.endswith('.png') or any(r['name'].endswith('.png') for r in rs): raise ValueError('not observed single page legacy format')
    boxes=[]
    for r in rs:
        x,y=pair(r['xy']); w,h=pair(r['size']); rot=r['rotate']
        if rot=='true': w,h=h,w
        elif rot!='false': raise ValueError('unknown rotation')
        boxes.append((r['name'],x,y,w,h,rot=='true'))
    return page,pair(meta['size']),boxes
def bad(boxes,size): return [k for k,x,y,w,h,_ in boxes if min(x,y)<0 or min(w,h)<=0 or x+w>size[0] or y+h>size[1]]
def h53(s):
    h=0
    for x in s.encode('utf8'): h=(53*h+x)&0xffffffff
    return h
def envelope(b):
    if len(b)<64:return 'TRUNCATED'
    if b[:4]!=b'\x01\xb1\0\0':return 'UNRECOGNIZED_MAGIC'
    hl,s,n,a,m,c,d,e=[struct.unpack_from('<i',b,o)[0] for o in (8,16,20,24,44,48,56,60)]
    if hl!=64 or min(s,n,a,m,c,d,e)<0:return 'INVALID_HEADER'
    if s!=16*n or not hl<=a<=a+s<=c<=c+12*m<=e<=e+d<=len(b):return 'INVALID_BOUNDS'
    if max(n,m)>100000:return 'LIMIT_EXCEEDED'
    for i in range(m):
        h,o,fl=struct.unpack_from('<IiI',b,c+i*12); ln=(fl>>2)&0x1ff
        if o<0 or ln==0 or o+ln>d:return 'INVALID_FIELD_BOUNDS'
        nm=b[e+o:e+o+ln]
        if nm[-1:]!=b'\0' or b'\0' in nm[:-1]:return 'INVALID_FIELD_NAME'
        try:s=nm[:-1].decode('utf8','strict')
        except UnicodeDecodeError:return 'INVALID_FIELD_NAME'
        if h53(s)!=h:return 'FIELD_HASH_MISMATCH'
    return 'ENVELOPE_ONLY'
def fixture():
    nm=b'root\0'; b=bytearray(92+len(nm));b[:4]=b'\x01\xb1\0\0';b[4:8]=b'\0\0\x55\x5e'
    for o,v in {8:64,16:16,20:1,24:64,44:1,48:80,56:len(nm),60:92}.items():struct.pack_into('<i',b,o,v)
    struct.pack_into('<iiii',b,64,-1,0,0,0);struct.pack_into('<IiI',b,80,h53('root'),0,1|(len(nm)<<2));b[92:]=nm
    return bytes(b)
def mutate(b,o,v):x=bytearray(b);struct.pack_into('<i',x,o,v);return bytes(x)
def spine_header(b):
    pos=0; values=[]
    for _ in range(2):
        n=0
        for k in range(5):
            if pos>=len(b): raise ValueError('truncated varint')
            v=b[pos];pos+=1;n|=(v&127)<<(7*k)
            if v<128:break
        else:raise ValueError('invalid varint')
        if n==0: values.append(None);continue
        n-=1
        if pos+n>len(b):raise ValueError('truncated string')
        values.append(b[pos:pos+n].decode('utf8','strict'));pos+=n
    return values[1]
def main():
    before=digest(p); ct=C.Counter(); exc=[]; region_exc=[]; artmiss=[]; refs=C.Counter(); decoded={}; classes=[]
    with zipfile.ZipFile(p) as z:
        versions=C.Counter(spine_header(z.read(n)) for n in z.namelist() if n.endswith('.skel')); extra='新建文件夹/arbalest.sprite.walk'; page,decl,boxes=atlas(z.read(extra+'.atlas'));
        with Image.open(BytesIO(z.read(extra+'.png'))) as im:im.load();extra_size=im.size
        extra_result={'path':extra,'declared':decl,'actual':extra_size,'out_of_bounds':bad(boxes,extra_size),'reason':'outside recognized role folders; not registered or auto-bound'}
        names=set(z.namelist()); aa=sorted(n for n in names if n.endswith('.atlas')); idx=C.defaultdict(list)
        for n in sorted(names):
            sp=n.split('/')
            if n.endswith('.png') and len(sp)>=3 and sp[-2] in ('anim','fx'):idx[(sp[0],sp[-2],sp[-1])].append(n)
        for n in aa:
            sp=n.split('/');role=sp[-2];page,decl,boxes=atlas(z.read(n));ct['atlas']+=1;ct['regions']+=len(boxes);ct['rotated_regions']+=sum(b[-1] for b in boxes)
            db=bad(boxes,decl)
            if db:ct['declared_oob_atlas']+=1;region_exc.append({'atlas':n,'declared':decl,'bad':db})
            candidates=idx[(sp[0],role,page)]
            if not candidates:ct['missing_texture_atlas']+=1;exc.append({'atlas':n,'status':'MISSING_ROLE_TEXTURE','declared':decl});continue
            for tex in candidates:
                if tex not in decoded:
                    try:
                        raw=z.read(tex)
                        with Image.open(BytesIO(raw)) as im:im.verify()
                        with Image.open(BytesIO(raw)) as im:im.load();decoded[tex]=im.size
                    except Exception as e:decoded[tex]=None;exc.append({'texture':tex,'status':'PNG_DECODE_ERROR','error':type(e).__name__})
                sz=decoded[tex];ct['candidate_pairs']+=1
                if sz is None:ct['decode_error_pairs']+=1;continue
                ab=bad(boxes,sz);ct['region_candidate_checks']+=len(boxes)
                if sz!=decl:ct['size_mismatch_pairs']+=1;exc.append({'atlas':n,'texture':tex,'declared':decl,'actual':sz,'out_of_bounds_regions':ab})
                else:ct['size_match_pairs']+=1
                if ab:ct['actual_oob_pairs']+=1;region_exc.append({'atlas':n,'texture':tex,'actual':sz,'bad':ab})
        for n in sorted(names):
            if not n.endswith('.art.darkest'):continue
            hero=n.split('/')[0];classes.append(hero);body=set();fx=set()
            for a in aa:
                if not a.startswith(hero+'/'):continue
                m=re.fullmatch(re.escape(hero)+r'\.sprite\.(.+)\.atlas',a.rsplit('/',1)[-1])
                if not m or a[:-6]+'.skel' not in names:continue
                if a.split('/')[-2]=='anim':body.add(m[1])
                if a.split('/')[-2]=='fx':fx.add(m[1])
            for l in z.read(n).decode('utf-8-sig').splitlines():
                if not l.strip().startswith(('combat_skill:','combat_move_skill:')):continue
                fields=dict(re.findall(r'\.(\w+)\s+"([^"]*)"',l));ct['art_skill_move_rows']+=1
                for f in ('anim','fx','targfx','targchestfx','targheadfx'):
                    if f not in fields:continue
                    v=fields[f];hit=v in (body if f=='anim' else fx);refs[f+('_local_pair' if hit else '_not_local')]+=1
                    if not hit:artmiss.append({'hero':hero,'skill':fields.get('id'),'field':f,'token':v})
        ct['unique_png_decoded']=sum(v is not None for v in decoded.values());ct['unique_png_decode_fail']=sum(v is None for v in decoded.values());ct['class_count']=len(classes)
        ct['save_named_entries']=sum(bool(re.search(r'(^|/)(persist\.[^/]+|profile_\d+|starting_save)(/|$)',n,re.I)) for n in names)
    b=fixture();cases={'valid_synthetic_envelope':(b,'ENVELOPE_ONLY'),'short_header':(b[:40],'TRUNCATED'),'wrong_magic':(b'NOPE'+b[4:],'UNRECOGNIZED_MAGIC'),'negative_count':(mutate(b,20,-1),'INVALID_HEADER'),'meta_size_mismatch':(mutate(b,16,32),'INVALID_BOUNDS'),'overlap':(mutate(b,48,64),'INVALID_BOUNDS'),'truncated_data':(b[:-1],'INVALID_BOUNDS'),'bad_field_offset':(mutate(b,84,999),'INVALID_FIELD_BOUNDS'),'bad_field_hash':(mutate(b,80,0),'FIELD_HASH_MISMATCH'),'no_terminator':(b[:-1]+b'x','INVALID_FIELD_NAME')}
    result={k:{'expected':e,'actual':envelope(v),'pass':envelope(v)==e} for k,(v,e) in cases.items()};hs=C.defaultdict(list)
    for c in classes:hs[h53(c)].append(c)
    fake=[('1','crusader','CURRENT'),('2','crusader','CURRENT'),('3','vestal','DEAD'),('4','leper','DISMISSED'),('5','mod_unknown','CURRENT'),('6','jester',None)]
    current=sorted({c for _,c,s in fake if s=='CURRENT' and c in classes});unresolved=sorted({c for _,c,s in fake if s=='CURRENT' and c not in classes});unknown=[i for i,c,s in fake if s is None]
    out={'environment':{'platform':platform.platform(),'python':sys.version.split()[0],'pillow':Image.__version__},'zip_sha256_before':before,'zip_sha256_after':digest(p),'counts':dict(ct),'spine_header_versions':dict(versions),'unclassified_folder_texture':extra_result,'texture_exceptions':exc,'region_exceptions':region_exc,'art_reference_counts':dict(refs),'art_nonlocal_references':artmiss,'class_hashes':{str(k):v for k,v in sorted(hs.items())},'class_hash_collision_groups':sum(len(v)>1 for v in hs.values()),'synthetic_hash_collision':{'strings':['az','bE'],'hashes':[h53('az'),h53('bE')],'must_not_choose':h53('az')==h53('bE')},'synthetic_envelope_tests':result,'synthetic_projection':{'current_classes':current,'unresolved_classes':unresolved,'unknown_status_record_ids':unknown,'pass':current==['crusader'] and unresolved==['mod_unknown'] and unknown==['6']},'limitations':['No skeleton body parsing or animation playback.','Atlas candidates are role+page-name matches, not confirmed bindings.','No actual active save sample; synthetic header checks are not DSON decoding.','No game/runtime/Windows execution.']}
    assert before==out['zip_sha256_after'];assert all(v['pass'] for v in result.values());assert out['synthetic_projection']['pass'];print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
