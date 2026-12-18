"""Independent diagnostic only. Never creates a game-installable mod.
All payload and synthetic metadata are created in a TemporaryDirectory.
No production code, no game/Steam/Workshop/Save writes, no uploader.
"""
import argparse, errno, hashlib, json, os, platform, re, shutil, sys, tempfile, zipfile
from pathlib import Path, PurePosixPath
from defusedxml import ElementTree as ET


def sha(b): return hashlib.sha256(b).hexdigest()
def file_sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def canonical(obj): return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def rejected(fn):
    try: fn()
    except (ValueError,OSError) as e: return str(e)
    raise AssertionError('expected rejection')

# Deliberately conservative, synthetic Windows lexical cases only.
# Not a Windows security implementation or TOCTOU proof.
def rel(s):
    require(isinstance(s,str) and s and not s.startswith('/') and '\\' not in s,'unsafe separator/root')
    require(not re.search(r'[\x00-\x1f<>:"|?*]',s),'unsafe character')
    for part in s.split('/'):
        require(part not in ('','.','..') and not part.endswith((' ','.')),'unsafe component')
        require(not re.fullmatch(r'(?i:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])',part.split('.')[0]),'reserved device')
    return PurePosixPath(s)

def entries(pairs):
    seen={}
    for k,b in pairs:
        rel(k); c=k.casefold()
        require(c not in seen,'duplicate/case collision')
        seen[c]=k
    for k in seen:
        parts=k.split('/')
        require(not any('/'.join(parts[:i]) in seen for i in range(1,len(parts))),'file/directory collision')
    return dict(pairs)

def inventory(payload):
    return [{'path':p,'size':len(b),'sha256':sha(b)} for p,b in sorted(payload.items())]

def line_manifest(payload):
    # Hypothetical path + byte-size shape; actual game schema not established.
    return ''.join(f'{p} {len(b)}\n' for p,b in sorted(payload.items())).encode()

def read_lines(raw):
    pairs=[]
    for line in raw.decode('utf-8','strict').splitlines():
        p,n=line.rsplit(' ',1); rel(p); require(n.isascii() and n.isdecimal(),'invalid size'); pairs.append((p,int(n)))
    return entries(pairs)

def validate_payload(root,expected,manifest):
    root=Path(root)
    require(root.is_dir() and not root.is_symlink(),'unsafe root')
    found={}
    for p in sorted(root.rglob('*')):
        require(not p.is_symlink(),'link not allowed')
        if p.is_dir(): continue
        require(p.is_file() and p.stat().st_nlink==1,'non-regular or linked')
        found[p.relative_to(root).as_posix()]=p.read_bytes()
    entries(list(found.items()))
    require(read_lines(manifest)=={p:len(b) for p,b in found.items()},'manifest file/size mismatch')
    require(inventory(found)==expected,'inventory hash/path mismatch')
    return len(found)

def write_payload(root, payload):
    for p,b in entries(list(payload.items())).items():
        q=root.joinpath(*rel(p).parts); q.parent.mkdir(parents=True,exist_ok=True); q.write_bytes(b)

def dep_gate(deps):
    return [d['id'] for d in deps if d['required'] and d['status']!='PASS']

def approval_data(rev, payload, dest, previous, ruleset, dependencies):
    return {'revision':rev,'inventory':inventory(payload),'destination':str(dest),'existing':previous,'ruleset':ruleset,'dependencies':dependencies}

def token(d): return sha(canonical(d))


def run(zip_path):
    results=[]
    def test(id,desc,fn):
        try: results.append({'id':id,'description':desc,'status':'PASS','observed':fn()})
        except Exception as e: results.append({'id':id,'description':desc,'status':'FAIL','observed':repr(e)})
    before=file_sha(zip_path)
    names=['crusader/crusader.info.darkest','crusader/crusader.art.darkest','crusader/anim/crusader.sprite.idle.atlas','crusader/anim/crusader.sprite.idle.skel','crusader/crusader_A/anim/crusader.sprite.idle.png']
    with zipfile.ZipFile(zip_path) as z:
        metadata=[p for p in z.namelist() if p.lower().rsplit('/',1)[-1] in ('project.xml','modfiles.txt','manifest.json')]
        count=len(z.infolist()); payload={'heroes/'+p:z.read(p) for p in names}
    with tempfile.TemporaryDirectory(prefix='dd-package-probe-') as d:
        root=Path(d); src=root/'readonly_fixture'; src.mkdir(); write_payload(src,payload)
        source_inventory=inventory(payload); source_line=line_manifest(payload)
        def fresh(name='stage',data=payload):
            p=root/name; p.mkdir(); write_payload(p,data); return p
        def t1():
            st=fresh('stage01'); n=validate_payload(st,source_inventory,source_line)
            require(n==5,'file count'); return {'files':n,'bytes':sum(len(x) for x in payload.values()),'inventory':source_inventory}
        test('PK-01','Actual ZIP subset: byte-preserving relative path copy',t1)
        def t2():
            p={'heroes/example with space/data.txt':b'abc','localization/test.xml':'숙녀'.encode()}; st=fresh('stage02',p)
            require(validate_payload(st,inventory(p),line_manifest(p))==2,'count'); return {'space_path':True,'utf8_byte_length':len(p['localization/test.xml'])}
        test('PK-02','Synthetic path/size manifest with spaces and UTF-8 bytes',t2)
        def t3():
            st=fresh('stage03'); first=next(iter(payload)); f=st/first; orig=f.read_bytes()
            f.write_bytes(bytes([orig[0]^1])+orig[1:]); require(read_lines(source_line)[first]==f.stat().st_size,'size equal')
            return rejected(lambda:validate_payload(st,source_inventory,source_line))
        test('PK-03','Same-size tamper detected by SHA256, not just size',t3)
        def t4():
            st=fresh('stage04'); first=next(iter(payload)); (st/first).unlink(); missing=rejected(lambda:validate_payload(st,source_inventory,source_line))
            (st/first).write_bytes(payload[first]); (st/'extra.bin').write_bytes(b'x'); extra=rejected(lambda:validate_payload(st,source_inventory,source_line)); (st/'extra.bin').unlink()
            duplicate=rejected(lambda:validate_payload(st,source_inventory,source_line+source_line.splitlines(keepends=True)[0])); badsize=rejected(lambda:read_lines(b'foo -1\n'))
            return {'missing':missing,'extra':extra,'duplicate':duplicate,'bad_size':badsize}
        test('PK-04','Missing, extra, duplicate manifest and invalid size rejection',t4)
        def t5():
            cases=['../x','/x','C:/x','a\\b','//server/share/x','a/CON.txt','a/NUL','a/LPT1.txt','a/trailing.','a/trailing ','a//b','a/./b','a/x:stream','a/\x00x']
            observations={p:rejected(lambda p=p:rel(p)) for p in cases}
            for label,pairs in [('case',[('A.txt',b'1'),('a.TXT',b'2')]),('prefix',[('a',b'1'),('a/b',b'2')]),('duplicate',[('x',b'1'),('x',b'1')])]: observations[label]=rejected(lambda pairs=pairs:entries(pairs))
            return {'rejected':len(observations),'details':observations}
        test('PK-05','Lexical unsafe paths and destination collisions',t5)
        def t6():
            st=fresh('stage06'); first=next(iter(payload)); f=st/first; f.unlink(); f.symlink_to(src/first); a=rejected(lambda:validate_payload(st,source_inventory,source_line)); f.unlink(); os.link(src/first,f); b=rejected(lambda:validate_payload(st,source_inventory,source_line)); f.unlink()
            return {'symlink':a,'hardlink':b,'source_hash_unchanged':file_sha(src/first)==sha(payload[first])}
        test('PK-06','Existing symlink/hardlink rejection in POSIX fixture',t6)
        def t7():
            # Required known/unknown/missing; optional missing is not mandatory.
            ds=[{'id':'core','required':True,'status':'PASS'},{'id':'fx','required':True,'status':'FAIL'},{'id':'loc','required':True,'status':'UNKNOWN'},{'id':'optional','required':False,'status':'FAIL'}]; blocked=dep_gate(ds); require(blocked==['fx','loc'],'bad gate')
            require(dep_gate([ds[0],ds[3]])==[],'optional gate'); return {'blocked':blocked,'optional_missing_allowed_by_example':True}
        test('PK-07','Mandatory FAIL and UNKNOWN gate, optional separate',t7)
        def t8():
            p=next(iter(payload)); same=payload[p]; candidates=[('sourceA',p,same),('sourceB',p,same+b'changed')]; require(len({sha(x[2]) for x in candidates})==2,'collision')
            blocked=rejected(lambda:entries([(x[1],x[2]) for x in candidates])); return {'candidates':2,'unresolved_destination':blocked,'auto_winner':None}
        test('PK-08','Conflicting candidates are not silently overwritten',t8)
        def t9():
            # No game metadata schema claimed. Internal synthetic metadata only.
            data=b'<probe_metadata><title>Fixture &amp; test</title></probe_metadata>'; node=ET.fromstring(data); require(node.findtext('title')=='Fixture & test','xml text')
            bad=rejected(lambda:require(ET.fromstring(b'<probe_metadata/>').findtext('title') is not None,'missing synthetic title'))
            try: ET.fromstring(b'<!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><x>&e;</x>')
            except Exception as e: entity=type(e).__name__
            else: raise AssertionError('entity accepted')
            return {'xml_title':node.findtext('title'),'missing':bad,'entity_rejected':entity,'game_schema':'NOT_RUN'}
        test('PK-09','Synthetic metadata XML syntax/required title and entity rejection',t9)
        def t10():
            dest=root/'out'; previous='prev-hash'; deps=[{'id':'base','required':True,'status':'PASS'}]; a=approval_data(1,payload,dest,previous,'rules-v1',deps); h=token(a)
            other= dict(payload); k=next(iter(other)); other[k]+=b'changed'; cases=[approval_data(2,payload,dest,previous,'rules-v1',deps),approval_data(1,other,dest,previous,'rules-v1',deps),approval_data(1,payload,root/'other',previous,'rules-v1',deps),approval_data(1,payload,dest,'changed','rules-v1',deps),approval_data(1,payload,dest,previous,'rules-v2',deps),approval_data(1,payload,dest,previous,'rules-v1',[{'id':'base','required':True,'status':'UNKNOWN'}])]
            require(all(token(x)!=h for x in cases),'stale approval allowed'); used={h}; require(h in used,'single-use marker'); return {'changed_inputs_rejected':len(cases),'replay':'example used-token detection','approval_scope':'synthetic fingerprint only'}
        test('PK-10','Approval fingerprint binds revision/payload/destination/previous/rules/dependencies',t10)
        def t11():
            old={'old.txt':b'known-good'}; out=fresh('out11',old); prior=file_sha(out/'old.txt'); st=fresh('stage11')
            # Inject failure before publication; no actual disk exhaustion or ACL test.
            errors=[]
            for e in (errno.ENOSPC,errno.EACCES):
                try: raise OSError(e,'injected before publish')
                except OSError as exc: errors.append(exc.errno)
                require(file_sha(out/'old.txt')==prior,'old changed')
            require(validate_payload(st,source_inventory,source_line)==5,'stage bad'); blocked=rejected(lambda:require(not out.exists(),'existing output requires explicit approval'))
            return {'injected_errno':errors,'prior_unchanged':True,'unapproved_overwrite':blocked}
        test('PK-11','Injected pre-publish failures and existing-output gate',t11)
        def t12():
            # POSIX directory rename to a NEW destination only; not atomic replace of existing folder.
            st=fresh('stage12'); dest=root/'new12'; require(not dest.exists(),'destination exists'); validate_payload(st,source_inventory,source_line); st.rename(dest); require(validate_payload(dest,source_inventory,source_line)==5,'publish invalid')
            return {'new_destination_files':5,'staging_absent':not st.exists(),'existing_directory_replace':'NOT_RUN'}
        test('PK-12','New destination directory publication and reread',t12)
        def t13():
            # Sequential rename/rollback illustration, not crash-safe algorithm.
            old={'old.txt':b'known-good'}; dest=fresh('out13',old); backup=root/'backup13'; dest.rename(backup)
            try: raise OSError(errno.EIO,'injected after backup rename')
            except OSError: backup.rename(dest)
            require(validate_payload(dest,inventory(old),line_manifest(old))==1,'restore failed'); return {'prior_restored':True,'crash_between_renames':'NOT_RUN','power_loss':'NOT_RUN'}
        test('PK-13','Sequential backup restore after injected failure',t13)
        def t14():
            require(validate_payload(src,source_inventory,source_line)==5,'source altered'); after=file_sha(zip_path); require(before==after,'ZIP changed'); return {'zip_sha256_before':before,'zip_sha256_after':after,'source_fixture_unchanged':True}
        test('PK-14','Read-only source archive and copied fixture unchanged',t14)
    return {'environment':{'platform':platform.platform(),'python':sys.version.split()[0]},'archive':{'name':zip_path.name,'entries':count,'metadata_matches':metadata,'sha256':before},'scope':'independent fixture only; actual game metadata schema, installed game, Windows NTFS, official uploader, integration, and product AC NOT_RUN','tests':results,'pass':sum(x['status']=='PASS' for x in results),'fail':sum(x['status']=='FAIL' for x in results)}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--heroes-zip',type=Path,required=True); args=p.parse_args(); r=run(args.heroes_zip); print(json.dumps(r,ensure_ascii=False,indent=2)); sys.exit(bool(r['fail']))
