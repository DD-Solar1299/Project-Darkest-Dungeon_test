# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Read-only installed tool metadata and selected localization byte-copy diagnostics.
Never executes game, manager, uploader, compiler or batch files. No Save access.
"""
from prepare_v3 import *
import struct,tempfile,os,collections,gzip,base64,xml.etree.ElementTree as ET
OUT=pathlib.Path(tempfile.mkdtemp(prefix='dd-v3-static-'));integrity=[]
def read(p):
    b=p.read_bytes();integrity.append({'path':p.relative_to(GAME).as_posix(),'sha256_before':h(b),'sha256_after':h(p.read_bytes()),'size':len(b)});return b
def imports(b):
    if b[:2]!=b'MZ':return {'error':'not PE'}
    pe=struct.unpack_from('<I',b,60)[0];machine,nsec=struct.unpack_from('<HH',b,pe+4);opt=pe+24;optlen=struct.unpack_from('<H',b,pe+20)[0];magic=struct.unpack_from('<H',b,opt)[0];dd=opt+(112 if magic==0x20b else 96);rva,size=struct.unpack_from('<II',b,dd+8);sections=[]
    for i in range(nsec):
        p=opt+optlen+i*40;vs,va,rs,raw=struct.unpack_from('<IIII',b,p+8);sections.append((va,max(vs,rs),raw))
    def offset(r):
        for va,n,raw in sections:
            if va<=r<va+n:return raw+r-va
        raise ValueError('RVA out of section')
    dlls=[]
    if rva:
        p=offset(rva)
        for _ in range(512):
            row=struct.unpack_from('<IIIII',b,p);p+=20
            if not any(row):break
            q=offset(row[3]);end=b.index(b'\0',q);dlls.append(b[q:end].decode('ascii'))
    return {'machine':hex(machine),'imports':dlls,'dependency_scope':'PE direct import table only; delay/dynamic dependencies UNKNOWN'}
allpaths=sorted(p for p in GAME.rglob('*') if p.is_file());tools=[];batches=[]
for p in allpaths:
    if p.suffix.lower()=='.exe' and (p.name in ['Darkest.exe','DD1 Mod Manager.exe','DD1 Mod Manager Desktop.exe','steam_workshop_upload.exe'] or 'localization' in p.name.lower()):
        b=read(p);tools.append({'path':p.relative_to(GAME).as_posix(),'sha256':h(b),'bytes':len(b),**imports(b)})
    if p.name.lower()=='localization.bat':
        b=read(p);s=b.decode('utf-8-sig',errors='replace');m=re.search(r'(\S*localization\.exe)',s,re.I);target=(p.parent/m[1]).resolve() if m else None
        batches.append({'path':p.relative_to(GAME).as_posix(),'sha256':h(b),'content':s,'target_exists':bool(target and target.exists()),'target_candidate':target.relative_to(GAME).as_posix() if target and target.is_relative_to(GAME) else 'UNSAFE_OR_UNKNOWN','execution':'NOT_RUN'})
versions=[]
for t in tools:
    literal=str(GAME/t['path']).replace("'","''")
    q=subprocess.run(['powershell','-NoProfile','-Command',f"$p=Get-Item -LiteralPath '{literal}'; $s=Get-AuthenticodeSignature -LiteralPath $p.FullName; [pscustomobject]@{{FileVersion=$p.VersionInfo.FileVersion;ProductVersion=$p.VersionInfo.ProductVersion;CompanyName=$p.VersionInfo.CompanyName;SignatureStatus=[string]$s.Status}} | ConvertTo-Json -Compress"],capture_output=True,text=True)
    versions.append({'path':t['path'],'exit_code':q.returncode,'metadata':q.stdout.strip(),'stderr':q.stderr})
loc=load(V2/'loc2-analysis.json');copies=[];invalid=[];flags=collections.Counter()
for sample in loc['binary']:
    p=GAME/sample['path'];b=read(p);assert h(b)==sample['sha256']
    dest=OUT/'copies'/sample['path'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);assert dest.read_bytes()==b
    copies.append({'path':sample['path'],'sha256':h(b),'copy_sha256':h(dest.read_bytes()),'bytes_equal':True,'compiler_roundtrip':'NOT_RUN','selected_edit_roundtrip':'NOT_RUN','game_display':'NOT_RUN'})
    x,y,z=struct.unpack_from('<III',b);start,data=(y,z) if p.suffix=='.loc2' else (x,y)
    for ordinal,pos in enumerate(range(start,data,12)):
        off,n,flag=struct.unpack_from('<III',b,pos);raw=b[data+off:data+off+n];flags[str(flag)]+=1
        if ordinal in sample['invalid_utf8_ordinals']:
            try:raw.decode('utf-8');decode='UNEXPECTED_SUCCESS'
            except UnicodeDecodeError as ex:decode={'start':ex.start,'end':ex.end,'reason':ex.reason}
            invalid.append({'path':sample['path'],'ordinal':ordinal,'flags':flag,'offset':off,'length':n,'raw_sha256':h(raw),'non_ascii_bytes':dict(collections.Counter(str(c) for c in raw if c>=128)),'control_bytes':dict(collections.Counter(str(c) for c in raw if c<32)),'decode':decode,'classification':'UNKNOWN; binary colour/control hypothesis not established; not automatically corruption'})
ids=set()
for sample in loc['xml']:
    b=read(GAME/sample['path']);assert h(b)==sample['sha256']
    ids.update(x.get('id') for x in ET.fromstring(b).iter('entry') if x.get('id'))
hashes=set()
for sample in loc['binary']:
    if not sample['path'].endswith('.loc2'):continue
    b=(GAME/sample['path']).read_bytes();a=struct.unpack_from('<I',b)[0]
    hashes.update(struct.unpack_from('<I',b,p)[0] for p in range(0x100c,a,12))
def candidate(s,kind):
    n=2166136261 if kind=='fnv1a' else 5381 if kind=='djb2' else 0
    for c in s.encode('utf-8'):
        n=((n^c)*16777619) if kind=='fnv1a' else n*33+c if kind=='djb2' else c+(n<<6)+(n<<16)-n
        n&=0xffffffff
    return n
hypotheses={kind:{'XML_ID_count':len(ids),'matched_ID_count':sum(candidate(i,kind) in hashes for i in ids),'scope':'correlation only; not collision-free semantic mapping'} for kind in ['fnv1a','djb2','sdbm']}
summary={'tools':tools,'versions':versions,'batches':batches,'compiler_executable_found':any('localization' in x['path'].lower() for x in tools),'compiler_origin':'official guide describes uploader compilation; installed batch references missing compiler; authenticity of binaries not proved by filename/signature alone','manager_profile_storage_candidates':['tools/mod_manager exists; no readable source/config at its top level','Godot-style resource/application storage is only a hypothesis from distribution layout; no user profile/Save auto-discovery performed'],'executed_programs':'Python and PowerShell metadata only; tools NOT_RUN','localization':{'byte_copy':copies,'invalid_utf8':invalid,'flags':dict(flags),'hash_ID_hypotheses':hypotheses,'semantic_hash_to_ID':'UNKNOWN','group_colour_control':'UNKNOWN; structural v2 tables reused','unknown_raw_alias_gap_tail':'preserve exact bytes; edit and game LOC2 generation BLOCKED'},'input_integrity':integrity,'source_build':load(OLD/'observations-final.json')['environment'].get('steam_buildid')}
(OUT/'static-local-analysis-v3.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print('TRANSFER:'+base64.b64encode(gzip.compress(json.dumps({'static-local-analysis-v3.json':json.dumps(summary,ensure_ascii=False,indent=2)}).encode())).decode())
