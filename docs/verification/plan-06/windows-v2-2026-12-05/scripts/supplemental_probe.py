# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Additional measured model transitions. Only sandbox fixtures, no actual Save."""
import collections,hashlib,json,pathlib,sqlite3,struct,sys,tempfile,subprocess,threading,os
if len(sys.argv)>1 and sys.argv[1]=='lease-owner':
    import msvcrt
    f=open(sys.argv[2],'r+b');msvcrt.locking(f.fileno(),msvcrt.LK_NBRLCK,1);print('READY',flush=True);sys.stdin.read();sys.exit()
R=pathlib.Path(__file__).resolve().parent;OUT=pathlib.Path(tempfile.mkdtemp(prefix='dd-v2-supplement-'));cases=[]
def h(b):return hashlib.sha256(b).hexdigest()
def check(v):
    if not v:raise AssertionError('unexpected measured result')
def run(id,parent,name,fn,ids,risk):
    try:a=fn();status='PASS'
    except Exception as e:a={'error':type(e).__name__,'message':str(e)};status='FAIL'
    cases.append({'independent_test_id':id,'parent_case_id':parent,'case':name,'status':status,'actual_result':a,'related_requirement_ids':ids,'risk_ids':['RISK-'+risk],'execution_scope':['SYNTHETIC'],'attempted':True,'product_acceptance':'NOT_RUN'})
def autosave():
    d=OUT/'autosave';d.mkdir();state={'revision':1,'generation':6,'dirty':True,'last_saved':0};drafts={};events=[]
    def tick(now,interval):
        if interval is None or not state['dirty'] or now-state['last_saved']<interval:return False
        key=state['generation'];drafts[key]={'base':state['revision'],'generation':key};state['last_saved']=now;events.append(['draft',now,key]);return True
    due=[tick(t,60) for t in [0,59,60,119,120]];check(due==[False,False,True,False,True]);check(state['dirty']);check(not tick(180,None))
    interval_boundaries={}
    for minutes in [1,3,5,10,15]:
        state['last_saved']=0;seconds=minutes*60;measured=[tick(seconds-1,seconds),tick(seconds,seconds)];check(measured==[False,True]);interval_boundaries[str(minutes)]=measured
    frozen=state['generation'];state['generation']+=1;state['revision']+=1;state['dirty']=state['generation']>frozen;check(state['dirty'])
    # Newer generation survives cleanup; stale base is never silently replayed.
    drafts[7]={'base':1,'generation':7};removed=[]
    for g in list(drafts):
        if g<=frozen:removed.append(g);del drafts[g]
    check(7 in drafts and drafts[7]['base']!=state['revision'])
    snapshots={1:b'old',2:b'committed'};snapshots[3]=snapshots[1];state['revision']=3;check(snapshots[1]==snapshots[3] and len(snapshots)==3)
    backup_ids=list(range(1,10));protected={1,8};retained={}
    for n in [5,10,20,None]:
        eligible=[v for v in backup_ids if v not in protected];keep=set(eligible if n is None else eligible[-n:])|protected;retained[str(n)]=sorted(keep);check(protected<=keep)
    delete=lambda approved: drafts.pop(7,None) if approved else None
    delete(False);before=dict(drafts);check(7 in drafts);delete(True);check(7 not in drafts)
    return {'timer_inputs':[0,59,60,119,120],'actual_due':due,'interval_boundary_minutes':interval_boundaries,'OFF_tick':False,'backup_OFF':'no optional new backup; existing protected and last-good refs retained','events':events,'state_after_commit_and_restore':state,'draft_cleanup_removed':removed,'newer_draft_before_delete':before,'after_approved_delete':drafts,'restored_revision':3,'snapshot_hashes':{str(k):h(v) for k,v in snapshots.items()},'retention':retained,'limits':'deterministic injected clock; no live autosave scheduler'}
run('V2-REC02','U-10.04','Measured autosave generation cleanup restore retention boundaries',autosave,['REC01','REC02','REC03','REC04','REC07','CHG03','CHG04'],'WRITE')
def save_projection():
    classes={'known_a','known_b'};slots={0:[('known_a','OWNED'),('known_b','DEAD'),('known_a','DISMISSED'),('missing','OWNED')],1:[('known_b','OWNED')]};current=0;generation=1
    def read(slot):
        if slot not in slots:raise OSError('synthetic read error')
        return {'slot':slot,'generation':generation,'rows':list(slots[slot])}
    def apply(snapshot,filter_on=True):
        if snapshot['slot']!=current or snapshot['generation']!=generation:return {'state':'STALE','rows':None}
        owned=sorted({c for c,s in snapshot['rows'] if s=='OWNED' and c in classes});unknown=sorted({c for c,s in snapshot['rows'] if c not in classes})
        return {'state':'READY','rows':owned if filter_on else sorted(classes),'unknown':unknown}
    a=read(0);owned=apply(a);check(owned['rows']==['known_a'] and owned['unknown']==['missing']);allrows=apply(a,False);check(allrows['rows']==['known_a','known_b'])
    current=1;generation+=1;stale=apply(a);b=apply(read(1));check(stale['state']=='STALE' and b['rows']==['known_b'])
    try:read(99)
    except OSError as e:error={'state':'READ_ERROR','message':str(e),'rows':None}
    check(error['rows'] is None);hashmap={123:['known_a','known_b']};candidates=hashmap[123];classification='UNKNOWN' if len(candidates)!=1 else 'CANDIDATE';check(classification=='UNKNOWN')
    return {'slot0_owned':owned,'filter_off':allrows,'after_slot_switch_old_snapshot':stale,'slot1_owned':b,'read_failure':error,'hash_collision_candidates':candidates,'collision':classification,'real_DSON':'NOT_RUN'}
run('V2-SV02','U-18.01','Measured roster projection slot stale error and filter transitions',save_projection,['TV-H07','HL-007','TV-D09'],'SAVE')
def corruption():
    def inspect(b):
        if len(b)<12:raise ValueError('header')
        magic,offset,count=struct.unpack_from('<4sII',b)
        if magic!=b'SYN0' or offset<12 or offset>len(b) or count>(len(b)-offset)//4:raise ValueError('bounds')
        return list(struct.unpack_from('<'+'I'*count,b,offset))
    raw=struct.pack('<4sIIII',b'SYN0',12,2,1,2);check(inspect(raw)==[1,2]);rejected=[]
    for i,b in enumerate([raw[:3],raw[:11],raw[:-1],struct.pack('<4sII',b'SYN0',11,0),struct.pack('<4sII',b'SYN0',0xffffffff,0),struct.pack('<4sII',b'SYN0',12,0xffffffff)]):
        try:inspect(b)
        except ValueError:rejected.append(i)
    check(len(rejected)==6);return {'valid_values':inspect(raw),'negative_rejections':rejected,'format':'SYN0 test envelope only, not DSON'}
run('V2-SV03','U-17.01','Synthetic envelope malformed boundary negatives',corruption,['SV-01','TV-D09'],'SAVE')
def loc_negatives():
    # Reuse only local diagnostic definition by AST extraction; no executing prior script body.
    import ast
    src=(R/'probes_v2.py').read_text(encoding='utf-8');module=ast.parse(src);node=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='locinspect');scope={'struct':struct,'collections':collections,'sha':h};exec(compile(ast.Module(body=[node],type_ignores=[]),'local-locinspect','exec'),scope);inspect=scope['locinspect']
    pack=lambda *v:struct.pack('<'+'I'*len(v),*v)
    H=0x100c;a=H+12;s=a+8;d=s+24;prefix=pack(a,s,d)+bytes(H-12)+pack(10,0,99)+pack(0,2);blob=prefix+pack(0,2,7,2,2,8)+b'a\0b\0';good=inspect(blob,'loc2');check(good['rows']==2)
    variants={'short':blob[:11],'sections':pack(1,s,d)+blob[12:],'group':blob[:H+4]+pack(999)+blob[H+8:],'value_count':blob[:a]+pack(0,999)+blob[a+8:],'string_count':blob[:s+4]+pack(0xffffffff)+blob[s+8:],'truncation':blob[:-1]};observed={}
    for name,b in variants.items():
        try:inspect(b,'loc2');observed[name]='ACCEPTED'
        except ValueError as e:observed[name]='REJECTED: '+str(e)
    check(all(v.startswith('REJECTED') for v in observed.values()));opaque=prefix+pack(1,2,7,1,2,8)+b'X\xff\0TAIL';o=inspect(opaque,'loc2');check(o['invalid_utf8_ordinals'] and o['alias_intervals'] and o['gaps_tail']);check(not o['edit_allowed'])
    return {'negative_results':observed,'opaque':o,'original_bytes_sha256':h(opaque),'fallback_attempted':False,'no_op_copy_not_compiler_roundtrip':True}
run('V2-LOC03','U-21.04','LOC2 structure corruption alias gap tail strict UTF8',loc_negatives,['LDB-AC04','LDB-AC06'],'LOC2')
def manifest():
    d=OUT/'manifest';d.mkdir();(d/'a').write_bytes(b'good');(d/'modfiles.txt').write_bytes(b'self');rows=[('a',4),('a',4),('missing',1),('modfiles.txt',4),('a',3),('../escape',1)];seen=set();actual=[]
    for name,n in rows:
        if name.startswith('../'):state='UNSAFE_PATH'
        elif name in seen:state='DUPLICATE'
        elif not (d/name).is_file():state='MISSING'
        elif (d/name).stat().st_size!=n:state='SIZE_MISMATCH'
        else:state='MATCH_SIZE'
        actual.append({'name':name,'status':state,'self_reference':name=='modfiles.txt'});seen.add(name)
    check([x['status'] for x in actual]==['MATCH_SIZE','DUPLICATE','MISSING','MATCH_SIZE','DUPLICATE','UNSAFE_PATH'])
    # Size mismatch independently from duplicate precedence.
    mismatch=(d/'a').stat().st_size!=3;check(mismatch)
    before={'size':(d/'a').stat().st_size,'sha256':h((d/'a').read_bytes())};(d/'a').write_bytes(b'evil');after={'size':(d/'a').stat().st_size,'sha256':h((d/'a').read_bytes())};check(before['size']==after['size'] and before['sha256']!=after['sha256'])
    return {'rows':actual,'independent_size_mismatch':mismatch,'tampered_fixture_before':before,'after':after,'SHA256_detected':True,'game_manifest_rules':'UNKNOWN'}
run('V2-PK04','U-26.03','Measured synthetic manifest categories and same-size file tamper',manifest,['MB-15','SAFE-AC08'],'PACKAGE')
def native_lease():
    import msvcrt
    p=OUT/'native-lease';p.write_bytes(b'x');owner=subprocess.Popen([sys.executable,'-B',__file__,'lease-owner',str(p)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True);check(owner.stdout.readline().strip()=='READY')
    def exclusive():
        with open(p,'r+b') as f:
            try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as e:return {'acquired':False,'errno':e.errno,'winerror':getattr(e,'winerror',None)}
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1);return {'acquired':True}
    held=exclusive();check(not held['acquired']);retained=p.exists();owner.stdin.close();owner.wait(timeout=10);released=exclusive();check(released['acquired']);p.unlink();check(not p.exists())
    return {'shared_reader_held':held,'GC_while_held':'SKIPPED','retained':retained,'after_release':released,'GC_after_release_deleted':not p.exists(),'API':'msvcrt LK_NBRLCK shared byte-range and LK_NBLCK exclusive; diagnostic lease file only'}
run('V2-WR01','U-09.03','Native reader shared lease blocks GC claim until release',native_lease,['TX06','TV-W09'],'WRITE');cases[-1]['execution_scope']=['OS_NATIVE','SYNTHETIC']
def file_recovery():
    d=OUT/'recovery';d.mkdir();(d/'old').write_bytes(b'good-old');(d/'new').write_bytes(b'good-new');manifest={'old':h((d/'old').read_bytes()),'new':h((d/'new').read_bytes())};pointer=d/'pointer';journal=d/'journal';mf=d/'manifest'
    def restore():pointer.write_text('new');journal.write_text(json.dumps({'state':'PREPARED','old':'old','new':'new','tx':'tx1'}));mf.write_text(json.dumps(manifest));(d/'new').write_bytes(b'good-new')
    def recover():
        try:
            j=json.loads(journal.read_text());m=json.loads(mf.read_text());p=pointer.read_text()
            if p not in ['old','new'] or set(j)!= {'state','old','new','tx'} or j['old']!='old' or j['new']!='new' or not j['tx']:return 'RO'
            if h((d/p).read_bytes())!=m[p]:return 'RO'
            if j['state'] in ['PREPARING','PREPARED'] and p=='old':return 'OLD'
            if j['state'] in ['PREPARED','COMMITTED'] and p=='new':return 'NEW'
            return 'RO'
        except (OSError,ValueError,KeyError,TypeError):return 'RO'
    mutations={'valid':lambda:None,'missing_journal':lambda:journal.unlink(),'bad_journal':lambda:journal.write_text('{'),'missing_pointer':lambda:pointer.unlink(),'bad_pointer':lambda:pointer.write_text('outside'),'missing_manifest':lambda:mf.unlink(),'bad_manifest':lambda:mf.write_text('{'),'wrong_hash':lambda:(d/'new').write_bytes(b'corrupt'),'inconsistent_journal':lambda:journal.write_text(json.dumps({'state':'COMMITTED','old':'old','new':'new','tx':'tx1'}))}
    actual={};old_before=h((d/'old').read_bytes())
    for fault,mut in mutations.items():
        restore();mut()
        if fault=='inconsistent_journal':pointer.write_text('old')
        result=[recover() for _ in range(3)];check(result==(['NEW']*3 if fault=='valid' else ['RO']*3));actual[fault]=result
    check(old_before==h((d/'old').read_bytes()));return {'states':actual,'old_before':old_before,'old_after':h((d/'old').read_bytes()),'scope':'file-backed independent recovery diagnostic; not product service or power-loss durability'}
run('V2-WR02','U-07.08','File-backed actual recovery classification malformed missing hash mismatch',file_recovery,['TX01','TX03','REC06','TV-W12'],'WRITE')
def validation_axes():
    def decide(rule):
        if rule['verification']=='NOT_APPLICABLE':return {'save':bool(rule['na_reason']),'export':bool(rule['na_reason'])}
        unresolved=rule['verification'] in ['FAIL','UNKNOWN','NOT_RUN'];mandatory=rule['mandatory'];policy=rule['blocking_policy']
        return {'save':not (unresolved and mandatory and policy=='SAVE_BLOCK'),'export':not (unresolved and mandatory and policy in ['SAVE_BLOCK','EXPORT_BLOCK','UNCLASSIFIED'])}
    rows=[]
    for policy in ['SAVE_BLOCK','EXPORT_BLOCK']:
        for mandatory in [True,False]:
            for state in ['PASS','FAIL','UNKNOWN','NOT_RUN']:
                r={'scope':'final-export','mandatory':mandatory,'blocking_policy':policy,'verification':state,'severity':'WARNING','na_reason':None};result=decide(r);rows.append({'rule':r,'actual':result})
                check(result['export']==(not mandatory or state=='PASS'))
                if policy=='SAVE_BLOCK':check(result['save']==(not mandatory or state=='PASS'))
                else:check(result['save'])
    base={'scope':'final-export','mandatory':True,'blocking_policy':'EXPORT_BLOCK','verification':'NOT_APPLICABLE','severity':'INFO','na_reason':None};unsupported=decide(base);check(not unsupported['export']);base['na_reason']='confirmed optional feature not present in this fixture';supported=decide(base);check(supported['export'])
    fp={'workspace':'w','revision':1,'generation':6,'index_revision':2,'ruleset':'r','scope':'final-export','dependencies_sha':h(b'deps'),'manifest_sha':h(b'manifest')};stored=json.dumps(fp,sort_keys=True);stale={}
    for key in fp:
        changed=dict(fp);changed[key]=str(changed[key])+'!';stale[key]=json.dumps(changed,sort_keys=True)!=stored
    check(all(stale.values()));return {'rule_matrix':rows,'N_A_without_reason':unsupported,'N_A_with_reason':supported,'report_stale_after_mutations':stale,'severity_independent':'all matrix severity WARNING; mandatory policy still blocks','limits':'diagnostic policy axes only, not a product ruleset or real serializer'}
run('V2-VAL02','U-12.01','Validation scope mandatory blocking policy verification and stale fingerprint',validation_axes,['VAL01','VAL04','VAL05','VAL07','COM-AC08'],'WRITE')
print(json.dumps({'cases':cases,'counts':dict(collections.Counter(c['status'] for c in cases))},ensure_ascii=True))
