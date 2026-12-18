# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Build local v2 package from measured logs; no source/product mutations."""
import collections,copy,datetime,hashlib,json,pathlib,re,subprocess,tempfile
R=pathlib.Path(__file__).resolve().parent;OLD=R.parent/'plan-06-verification-20261205';OUT=pathlib.Path(tempfile.mkdtemp(prefix='dd-v2-reports-'))
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,o):p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,ensure_ascii=False,indent=2) if not isinstance(o,str) else o,encoding='utf-8')
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat()
old=load(R/'originals/verification-results.json');ind=load(R/'independent-results.json');supp=load(R/'supplemental-results.json');gen=load(R/'generator-final-observations.json');loc=load(R/'loc2-analysis.json');pkg=load(R/'package-analysis.json')
env=ind['environment'];groups={g['id']:g for g in old['groups']};cases=[];changes=[]
codes={'PRODUCT_NOT_IMPLEMENTED','INPUT_MISSING','ENVIRONMENT_LIMIT','AUTH_REQUIRED','LICENSE_UNVERIFIED','DEPENDENCY_UNAVAILABLE','PREREQUISITE_FAILED','EVIDENCE_INSUFFICIENT'}
def refs(*names):return [{'path':n,'sha256':sha(R/n)} for n in names]
def reason(group):
    if group in ['U-17','U-18','U-19','U-20']:return ['INPUT_MISSING','AUTH_REQUIRED'],'User-approved test Save copy and game-screen comparison required; active Save is excluded.'
    if group in ['U-15','U-16']:return ['PRODUCT_NOT_IMPLEMENTED','LICENSE_UNVERIFIED','DEPENDENCY_UNAVAILABLE'],'Exact Spine 2.1.25/2.1.27 runtime and usage rights, approved implementation, and working rendering environment required.'
    if group in ['U-23','U-24','U-25','U-29']:return ['AUTH_REQUIRED','INPUT_MISSING'],'Isolated game/compiler/manager test profile and separate user authorization required.'
    return ['PRODUCT_NOT_IMPLEMENTED'],'Approved product implementation and effect-boundary test harness required; synthetic model cannot accept product AC.'
def scope(c):
    s=c['execution_scope'].lower()
    if c['status']=='BLOCKED':return ['PRODUCT_AC']
    out=[]
    if 'synthetic' in s:out+=['SYNTHETIC']
    if any(k in s for k in ['windows','os_error','environment']):out+=['OS_NATIVE']
    if any(k in s for k in ['static','header','actual_file','actual_environment']):out+=['STATIC']
    if 'actual_file' in s or 'png' in s:out+=['REAL_DATA']
    return list(dict.fromkeys(out or ['STATIC']))
for c in old['cases']:
    x=copy.deepcopy(c);cid=c['case_id'];gid=c['group_id'];x['historical_status']=c['status'];x['parent_case_id']=cid;x['independent_test_id']=None;x['record_kind']='CORRECTED_HISTORICAL'
    x['risk_ids']=list(dict.fromkeys(c['risk_ids']))
    if x['risk_ids']!=c['risk_ids']:changes.append({'case_id':cid,'change':'risk_ids deduplicated','before':c['risk_ids'],'after':x['risk_ids']})
    if cid in ['U-08.01','U-08.02']:
        x['status']='PARTIAL';x['actual']='CreateFileW handle held: os.replace failed with WinError 5; last-good SHA256 unchanged. Historical cause not isolated from sandbox/permissions.';changes.append({'case_id':cid,'change':'PASS -> PARTIAL','reason':'No historical handle-release control; share-denial cause unconfirmed.'})
    x['execution_scope']=scope(c);x['attempted']=c['status']!='BLOCKED';x['expected_result']=c['expected_group_contract'];x['actual_result']=x['actual'];x['related_requirement_ids']=[];x['related_requirement_ids_verbatim']=c['related_tv_ac_requirement_ids_verbatim'];x['blocker_codes']=[];x['resume_conditions']=[]
    x['related_requirement_ids']=list(dict.fromkeys(re.findall(r'(?:TV-[A-Z]+\d+|[A-Z]+-AC\d+|[A-Z]+-\d+|[A-Z]+\d+)(?:~\d+)?',c['related_tv_ac_requirement_ids_verbatim'])))
    if c['status']=='BLOCKED':x['blocker_codes'],condition=reason(gid);x['resume_conditions']=[condition];x['actual_result']={'not_executed_reason':c['errors_and_limits'],'execution_record':'Historical BLOCKED; not rerun in v2'}
    if c['status']=='BLOCKED' and gid=='U-08':x['blocker_codes']=['ENVIRONMENT_LIMIT','AUTH_REQUIRED'];x['resume_conditions']=['Safe isolated limited-volume/ACL environment and explicit scope approval; injected diagnostics do not substitute real OS faults.'];x['execution_scope']=['OS_NATIVE']
    if c['status']=='BLOCKED' and gid=='U-13':x['blocker_codes']=['INPUT_MISSING','LICENSE_UNVERIFIED','DEPENDENCY_UNAVAILABLE'];x['resume_conditions']=['Exact version samples and verified runtime usage rights before body/render tests.'];x['execution_scope']=['RUNTIME','REAL_DATA']
    if cid in gen['evaluation']:
        x['observation_reassessment']=gen['evaluation'][cid];x['actual_result']=gen['evaluation'][cid]['actual_result']
        if gen['evaluation'][cid]['status']!='PASS':x['status']=gen['evaluation'][cid]['status'];x['blocker_codes']=gen['evaluation'][cid].get('blocker_codes',[])
    x['environment']=old['environment'];x['fixture_id']='historical:'+cid;x['integrity_scope']={'scope':'historical actually-read subset only, not whole originals/active Save','inspection_time':old['environment']['time_kst'],'reference':'originals/observations-final.json#/input_integrity'};x['prerequisite_ids']=['PRODUCT_IMPLEMENTATION'] if c['status']=='BLOCKED' else [];x['blocked_features']=['product AC/TV acceptance','risk release','product write/export enablement'];x['product_acceptance']='NOT_RUN';x['evidence_refs']=refs('originals/verification-results.json','originals/observations-final.json','originals/asset-observations.json')
    if cid in gen['evaluation']:x['evidence_refs']+=refs('generator-final-observations.json','finalize_v2.py')
    cases.append(x)
new=copy.deepcopy(ind['cases'])+copy.deepcopy(supp['cases'])
for x in new:
    cid=x['independent_test_id'];x['case_id']=cid;x['record_kind']='NEW_INDEPENDENT';x.setdefault('group_id',x['parent_case_id'].split('.')[0]);x.setdefault('expected_result','Assertions in diagnostic source must hold; no product acceptance');x.setdefault('environment',env);x.setdefault('fixture_id',cid);x.setdefault('blocker_codes',[]);x.setdefault('prerequisite_ids',[]);x.setdefault('resume_conditions',[]);x.setdefault('blocked_features',['product writes/exports','risk release']);x['integrity_scope']={'scope':'sandbox fixtures; raw source reads separately hashed, active Save not accessed','inspection_time':env['time_kst'],'reference':'read-input-integrity.json'};x['product_acceptance']='NOT_RUN'
    source='supplemental-results.json' if cid in {c['independent_test_id'] for c in supp['cases']} else 'independent-results.json';x['evidence_refs']=refs(source,'supplemental_probe.py' if source.startswith('supplemental') else 'probes_v2.py')
    if cid=='V2-AP02':x['related_requirement_ids']=['TV-W15','COM-AC07']
    if cid.startswith('V2-SV'):x['related_requirement_ids']=list(dict.fromkeys(x['related_requirement_ids']+['COM-AC12']))
    if cid=='V2-LOC01':x['evidence_refs']+=refs('loc2-analysis.json','read-input-integrity.json');x['resume_conditions']=['Resolve binary colour/opaque sequences, exact hash/ID rules and official compiler before edits.']
    if cid=='V2-PK01':x['evidence_refs']+=refs('package-analysis.json','read-input-integrity.json')
    if cid=='V2-GEN01':x['actual_result']={'negative_tests':len(gen['negative_tests']),'detected':sum(v['detected'] for v in gen['negative_tests'])};x['evidence_refs']=refs('generator-final-observations.json','finalize_v2.py')
    if cid=='V2-WIN03':x['resume_conditions']=['Authorized isolated environment already allowing link creation; no privilege escalation or sandbox bypass in this run.']
    if cid=='V2-RT01':x['evidence_refs']+=refs('originals/asset-observations.json','originals/observations-final.json')
    cases.append(x)
new_by_id={c['case_id']:c for c in cases if c['record_kind']=='NEW_INDEPENDENT'}
specific_expected={
'V2-ID01':'Three distinct record UUIDs across two sources/contexts; rows unchanged after DB reopen and reverse scan.',
'V2-ID02':'Explicit move retains RecordID and increments revision; copy receives new UUID; multiple move candidates UNKNOWN.',
'V2-ID03':'Tombstone does not break favorite/Workspace record links; backup restore retains original IDs.',
'V2-ID04':'First acquisition rollback followed by retry leaves one COMMITTED receipt; duplicate operation rejected.',
'V2-AP01':'Every revision/generation/payload/purpose/destination/output/scope/ruleset/dependency mutation invalidates fingerprint.',
'V2-AP02':'Exactly one concurrent effect; duplicate operation and token replay denied; expired approval denied; receipt query has zero new effect.',
'V2-VAL01':'SAVE_BLOCK and EXPORT_BLOCK are separate; required UNKNOWN/NOT_RUN block relevant effect; virtual build leaves fixture hashes unchanged.',
'V2-WIN01':'Native fixture is NTFS; struct size52, volume serial and file index match volume API and stat inode; parent ID distinct.',
'V2-WIN02':'Held replacement denied and last good hash unchanged; no-handle control replacement succeeds.',
'V2-WIN03':'Creation and native identity checked for symlink/junction/hardlink; privilege/sandbox failures recorded without bypass.',
'V2-WIN04':'Unsafe lexical paths rejected; case/file-folder collision and ADS behavior measured only in fixture.',
'V2-WIN05':'Retained parent handle ID stays stable while new intermediate pathname resolves to a different ID.',
'V2-LOC01':'Read 27 binary/10 XML samples; record all bounds/UTF8 failures/raw evidence; no semantic/version/edit acceptance.',
'V2-LOC03':'Six malformed structures rejected; opaque invalid UTF8/alias/gap/tail retain raw digests and edit prohibition.',
'V2-PK04':'Duplicate/missing/self-reference/size mismatch separated; same-size fixture mutation changes SHA256.',
'V2-WR01':'Separate shared reader prevents exclusive GC claim; after release claim succeeds and fixture deletion succeeds.',
'V2-WR02':'File-backed missing/malformed/mismatch states all RO; valid PREPARED+new resolves NEW; repeated result and old hash unchanged.',
'V2-GEN01':'All 36 missing/tampered observations return non-PASS; missing never defaults to success.',
}
for id,expect in specific_expected.items():
    if id in new_by_id:new_by_id[id]['expected_result']=expect
qt=load(R/'webengine-attempt3.json')
rt={'case_id':'V2-RT02','independent_test_id':'V2-RT02','parent_case_id':'U-16.01','group_id':'U-16','record_kind':'NEW_INDEPENDENT','case':'QWebEngineView normal-GPU creation load lifecycle probe','risk_ids':['RISK-RUNTIME'],'related_requirement_ids':['RT-03','RT-04','TV-D08'],'execution_scope':['RUNTIME','OS_NATIVE'],'attempted':True,'expected_result':'Five successful local-page loads, WebGL query, destruction and host resource samples','actual_result':{'imports':'observed success','QApplication':'created','QWebEngineView':'created iteration 0','page_load':'process terminated before load result','exit':qt,'WebGL_GPU':'UNKNOWN','completed_iterations':0,'resource_metrics':'NOT_OBTAINED','attempts_with_exit_record':2,'earlier_attempt':'empty stdout/stderr, exit code not captured'},'status':'PARTIAL','blocker_codes':['ENVIRONMENT_LIMIT'],'evidence_refs':refs('webengine_probe.py','webengine-attempt2.json','webengine-attempt3.json','webengine-attempt3-stderr.log'),'environment':env,'fixture_id':'local HTML canvas, no external URLs/runtime','integrity_scope':{'scope':'no real assets loaded','inspection_time':now},'prerequisite_ids':['WORKING_QTWEBENGINE_RENDER_PROCESS'],'resume_conditions':['Diagnose 0x80000003 in an approved desktop environment; no GPU/sandbox disabling flags applied here.'],'blocked_features':['WebGL/GPU qualification','repeat lifecycle/resource observation','Spine rendering'],'product_acceptance':'NOT_RUN'};cases.append(rt)
unrun=[
('V2-B01','U-04.10','Windows link safety effect suite',['ENVIRONMENT_LIMIT'],'Symlink WinError 1314; junction access denied; hardlink WinError 5. Related partial creation attempt V2-WIN03.','Preconfigured authorized isolated environment where links can already be created.','WRITE',['OS_NATIVE']),
('V2-B02','U-08.03','Real ACL ENOSPC and power-loss durability',['ENVIRONMENT_LIMIT','AUTH_REQUIRED'],'No approved isolated ACL/limited-volume/power-failure test environment; system disk exhaustion and privilege changes forbidden.','Safe disposable isolated volume/VM and explicit scope approval.','WRITE',['OS_NATIVE']),
('V2-B03','U-13.02','Spine 2.1.25 exact runtime/body rendering',['INPUT_MISSING','LICENSE_UNVERIFIED','DEPENDENCY_UNAVAILABLE'],'Exact 2.1.25 sample/runtime and rights not established; no external runtime introduced.','Version-verified samples/runtime with documented usage rights.','RUNTIME',['RUNTIME']),
('V2-B04','U-17.01','Real DSON decode screen comparison',['INPUT_MISSING','AUTH_REQUIRED'],'No user-approved test Save copy or controlled game comparison; active Save excluded.','Approved test Save copy acquired after game shutdown and separately approved game comparison.','SAVE',['REAL_DATA','GAME_ENGINE']),
('V2-B05','U-23.01','Official localization compiler roundtrip and display',['INPUT_MISSING','AUTH_REQUIRED','EVIDENCE_INSUFFICIENT'],'No authorized compiler invocation, exact compiler contract or roundtrip fixture. Opaque bytes prevent edit acceptance.','Version-matched approved compiler and controlled test profile; resolve lossless semantics.','LOC2',['GAME_ENGINE']),
('V2-B06','U-25.01','Game manager load order actual A B',['AUTH_REQUIRED','INPUT_MISSING'],'Game/manager execution, config changes and activation unapproved; no isolated profile.','Separate authorization and isolated game/manager profile, matrix in game-ab-matrix.json.','LOADORDER',['GAME_ENGINE']),
('V2-B07','U-29.01','Package game recognition activation application',['AUTH_REQUIRED','INPUT_MISSING'],'File creation does not demonstrate manager recognition or engine application; no approved profile.','Separately approve isolated recognition, activation, application stages.','PACKAGE',['GAME_ENGINE']),
('V2-B08','U-06.01','Workspace direct Export Mod Builder MCP product effects',['PRODUCT_NOT_IMPLEMENTED'],'Effect services unavailable; no product code implemented; synthetic approval is separate.','Approved implementation and boundary-specific AC harness for all four paths.','WRITE',['PRODUCT_AC']),
]
for id,parent,name,bc,actual,resume,risk,sc in unrun:
    cases.append({'case_id':id,'independent_test_id':id,'parent_case_id':parent,'group_id':parent.split('.')[0],'record_kind':'NEW_BLOCKED','case':name,'risk_ids':['RISK-'+risk],'related_requirement_ids':[],'execution_scope':sc,'attempted':False,'expected_result':'Scope-specific evidence required before acceptance','actual_result':{'not_executed_reason':actual},'status':'BLOCKED','blocker_codes':bc,'evidence_refs':refs('independent-results.json','references/plan0609.json'),'environment':env,'fixture_id':None,'integrity_scope':{'scope':'not executed','inspection_time':now},'prerequisite_ids':bc,'resume_conditions':[resume],'blocked_features':[name,'risk release','product write/export enablement'],'product_acceptance':'NOT_RUN'})
for c in cases:c['risk_ids']=list(dict.fromkeys(c['risk_ids']))
baseline=cases[:len(old['cases'])];newcases=cases[len(old['cases']):]
counts=lambda rows:dict(collections.Counter(c['status'] for c in rows))
before=load(R/'references/original-before.json');after={str(p.relative_to(OLD)):sha(p) for p in OLD.rglob('*') if p.is_file()};unchanged=before==after;write('original-preservation-check.json',{'checked_at':now,'file_count':len(before),'unchanged':unchanged,'changed':[p for p in set(before)|set(after) if before.get(p)!=after.get(p)]})
sources=[]
for p in (R/'references').glob('*.json'):
    raw=load(p);sc=raw.get('structuredContent',{}) if isinstance(raw,dict) else {}
    if sc.get('text'):
        sources.append({'file':str(p.relative_to(R)),'sha256':sha(p),'title':sc.get('title'),'url':sc.get('url'),'page_last_edited_at':sc.get('page_last_edited_at'),'verification':sc.get('verification'),'truncation_metadata':{k:v for k,v in sc.items() if k in ['truncated','unknown_block_count','unknown_block_ids']},'metadata_limit':'Absent truncation flag is not asserted as complete beyond returned text.'})
        if p.stem=='com':write('references/com.md',sc['text'])
write('source-catalog.json',sources)
git='<GIT_EXE>';repo='<LOCAL_REPO>';gitstate={'head':subprocess.check_output([git,'-C',repo,'rev-parse','HEAD'],text=True).strip(),'status':subprocess.check_output([git,'-C',repo,'status','--short','--branch'],text=True).strip()};write('git-readonly-check.json',gitstate)
result={'schema_version':2,'task':'PLAN-06 second diagnostic verification','date_kst':'2026-12-05','pinned_windows_commit':'e18157ca3f2365dd6162ed5819c212c211bb05c5','pinned_request_commit':'409907c871ab31c83f9f4fb6dc8794089aef8bf4','baseline_original_counts':old['counts'],'corrected_historical_counts':{'cases':counts(baseline),'groups':old['counts']['groups']},'new_counts':counts(newcases),'new_attempted_counts':counts([c for c in newcases if c['attempted']]),'combined_case_counts':counts(cases),'groups_historical_preserved':old['groups'],'environment':env,'source_git_state':gitstate,'cases':cases,'corrections':changes,'product_acceptance':'NOT_RUN','TV_product_results':'NOT_RUN','risk_states':{r:'OPEN' for r in ['IDENTITY','WRITE','RUNTIME','SAVE','LOC2','LOADORDER','PACKAGE']},'plan_06_10':'NOT_COMPLETED','original_evidence_unchanged':unchanged,'input_integrity':{'read_files':ind['read_input_count'],'all_read_hashes_unchanged':ind['all_read_inputs_unchanged'],'scope':'801 selected reads; not full game/Workshop integrity or active Save'},'status_contract':{'NOT_RUN':'unattempted, no execution claim; product AC always NOT_RUN','BLOCKED':'unattempted or failed prerequisite with concrete reason and resume condition','PARTIAL':'limited actual observations; remaining scope unresolved','PASS':'only the stated diagnostic scope passed; no product AC promotion'},'execution_scope_enum':['STATIC','SYNTHETIC','FAULT_INJECTION','OS_NATIVE','REAL_DATA','RUNTIME','GAME_ENGINE','PRODUCT_AC'],'blocker_code_enum':sorted(codes),'independence':'Diagnostics independent of product services; authored and checked in this same task, not a separate independent reviewer.'}
write('verification-results-v2.json',result)
blockers=[{k:c[k] for k in ['case_id','parent_case_id','independent_test_id','status','attempted','blocker_codes','actual_result','prerequisite_ids','resume_conditions','blocked_features','evidence_refs','product_acceptance']} for c in cases if c['status']=='BLOCKED' or c['blocker_codes']]
write('blocker-register.json',{'schema_version':2,'blocker_code_enum':sorted(codes),'entries':blockers,'counts_by_code':dict(collections.Counter(code for b in blockers for code in b['blocker_codes']))})
write('review-corrections.md',f'''# PLAN-06 기존 결과 보정

기준 Windows commit `e18157ca3f2365dd6162ed5819c212c211bb05c5`, 요청서 commit `409907c871ab31c83f9f4fb6dc8794089aef8bf4`.
게시 폴더 31/31 파일이 고정 Git blob과 일치한다(`references/pinned-local-comparison.json`). 로컬 기존 원본 {len(before)}개 파일은 전후 SHA256 동일. `originals/`는 별도 복사본이다. 최초 239개 원본을 덮어쓰지 않았다.

## 판정 보정

| 분모 | 기존 | 보정 |
| --- | --- | --- |
| 사례 239 | PASS 14 / PARTIAL 9 / BLOCKED 216 | PASS 12 / PARTIAL 11 / BLOCKED 216 |
| 그룹 29 | PARTIAL 12 / BLOCKED 17 | 유지 |
| 제품 AC / TV | NOT_RUN | 유지 |

U-08.01~02는 PASS → PARTIAL. 기존 CreateFileW handle 유지 중 os.replace WinError 5 및 이전 정상본 SHA256 불변은 관측됐다. share-denial과 sandbox/권한 영향은 기존 증거만으로 분리할 수 없다. 신규 V2-WIN02의 보유/해제 대조군은 별도 증거이며 과거 판정을 소급 승격하지 않는다.

U-23.01~04, U-26.01~06, U-29.01~04 risk_ids를 순서 유지 중복 제거했다. 전체 보정 diff는 JSON의 corrections 배열에 있다. 다른 사례 status는 관측 재평가가 불일치하지 않는 한 유지했다.

## 생성기 보완

기존 finalize.py는 `originals/finalize.py`로 보존. `finalize_v2.py`는 독립 진단용 평가 모듈이며 기존 제품 코드가 아니다.
U-01.02는 실행 시 14개 Git blob/SHA256을 실제 재계산한다. U-07.01~06은 observed pointer와 두 파일 값·종료 코드·정상본 hash를 읽는다. U-09.01 경쟁/해제 결과, U-13.01 실제 version/error 집계, U-14.01 실제 binding_rows 후보/미발견 집계, U-16.01 실제 import 결과, U-28.01 실제 교체 실패/오류/정상본 hash 비교를 사용한다.

관측 누락은 BLOCKED/EVIDENCE_INSUFFICIENT, 관측 불일치는 FAIL. 합성 부정 시험 {len(gen['negative_tests'])}개 중 {sum(x['detected'] for x in gen['negative_tests'])}개를 탐지했다. `generator-final-observations.json`에 변조별 결과가 있다. 이 PASS는 관측 일관성 검사이며 U-28의 기존 부분 판정이나 제품 AC를 승격하지 않는다.

## v2 자체 진단 정정

run01에서 ctypes BY_HANDLE_FILE_INFORMATION의 FILETIME을 uint64로 표현해 ABI 정렬이 잘못된 것을 발견했다. run01 결과는 `runs/run01/`에 보존하며 handle identity 증거로 사용하지 않는다. FILETIME DWORD 두 개로 수정한 뒤 sizeof=52, volume serial 일치, stat inode 일치를 검사한 run02만 최종 결과에 사용했다. 이는 별도 독립 검토자의 검수가 아니라 같은 작업 내 진단 수정이다.

COM-AC12의 정확한 정의는 누락/파싱 실패/미지원의 별도 상태이다. 승인 replay는 COM-AC07에 연결하며 JSON 최종 mapping에서 수정했다.
''')

# Exact source-defined acceptance IDs; diagnostic mappings state partial scope only.
mapping=[]
def add(prefix,definitions,source,testids):
    for i,definition in enumerate(definitions,1):mapping.append({'id':f'{prefix}{i:02}','definition':definition,'source':source,'tests':testids[i-1] if i<=len(testids) else [],'product_status':'NOT_RUN'})
add('TX',['정상 commit','stale','단계별 종료','disk/permission','복수 프로세스','reader lease','index 실패'],'42dc68f5db4c8193bcb3f8959e19db4d',[['V2-TX01','V2-WR02'],['V2-AP01'],['V2-TX01','V2-TX03','V2-WR02'],['V2-TX02','V2-WIN02'],['V2-TX04'],['V2-TX05','V2-WR01'],['V2-TX06']])
add('REC',['주기','dirty','retention','restore','강제 종료','멱등','초안 삭제 승인'],'42dc68f5db4c81a892d0e47ca5abbb89',[['V2-REC02'],['V2-REC02'],['V2-REC02'],['V2-REC02'],['V2-TX03'],['V2-TX01'],['V2-REC02']])
add('VAL',['안전 차단','문법','참조 모호','unknown','stale','draft 분리','export 차단'],'42dc68f5db4c8124b8abe4c6ca6ebc09',[['V2-VAL01','V2-WIN04'],['V2-SV03','V2-LOC03'],['V2-ID02','V2-PK02'],['V2-VAL01'],['V2-AP01','V2-LOC02'],['V2-VAL01','V2-REC02'],['V2-VAL01','V2-PK02']])
add('CHG',['raw 보존','stale 거부','저장 중 추가 변경','autosave dirty','원본 변경/누락','가상 build 불변'],'42dc68f5db4c8162b119de38eba2f23e',[['V2-LOC02'],['V2-AP01'],['V2-REC02'],['V2-REC02'],[],['V2-VAL01']])
add('WM',['ID/출처','기존 선택','등록 중복 없음','삭제 격리','이동 실패 보존','reset 불변'],'42dc68f5db4c8197920dcfe5dfddaf4f',[['V2-ID01','V2-ID03'],[],['V2-ID04'],[],[],[]])
add('SAFE-AC',['원본/Save 해시 불변','중첩/링크/traversal 거부','승인 없는 덮어쓰기 거부','stale revision 거부','단계별 실패/강제 종료 복구','용량/권한 오류 정상본 보호','index 실패 복구','export 필수 규칙 차단','MCP 권한 우회 거부','가상 build 불변'],'42cc68f5db4c8121812ec5cb64545cc1',[['V2-LOC01','V2-PK01'],['V2-WIN01','V2-WIN03','V2-WIN04','V2-WIN05'],['V2-AP01','V2-AP02'],['V2-AP01'],['V2-TX01','V2-TX03','V2-PK03'],['V2-TX02','V2-WIN02'],['V2-TX06'],['V2-VAL01','V2-PK02'],[],['V2-VAL01']])
tvdefs=['원본 hash 불변, 보호 경로','link/junction/hardlink/race/예약명/경로 이탈 거부','프로젝트 ID/원본 연결','acquisition/skip/부분 실패','stale 거부','다중 파일 snapshot 일관성','각 journal/pointer 단계 강제 종료','disk full/권한/lock 실패 정상본 유지','복수 프로세스 writer, reader lease','autosave dirty','retention/restore','멱등 recovery','commit 후 index 실패 stale/rebuild','필수 검증 차단','승인 revision/fingerprint 재사용 거부','파일 수/대형 리소스/시간/메모리/디스크/GUI 응답 측정']
add('TV-W',tvdefs,'plan0609',[['V2-WIN01','V2-WIN04'],['V2-WIN03','V2-WIN05'],['V2-ID01','V2-ID03'],['V2-ID04'],['V2-AP01'],['V2-TX01'],['V2-TX03'],['V2-TX02','V2-WIN02'],['V2-TX04','V2-TX05'],['V2-REC02'],['V2-REC02'],['V2-TX01'],['V2-TX06'],['V2-VAL01'],['V2-AP01','V2-AP02'],['V2-RT02']])
for id,definition,tests in [('COM-AC05','원본 쓰기/경로 이탈 요청 → 거부 및 원본 해시 불변',['V2-WIN04']),('COM-AC06','Drop 충돌/부분 실패 → 기존 파일 보존, 항목별 결과, 정상본 보호',['V2-ID04']),('COM-AC07','오래된 revision/중복 승인 → 충돌 거부, 중복 적용 없음',['V2-AP01','V2-AP02']),('COM-AC08','필수 검증 실패/미승인 Export → 출력 차단',['V2-VAL01']),('COM-AC12','누락/파싱 실패/미지원 → 별도 상태, 가짜 값 없음',['V2-SV02','V2-LOC03'])]:mapping.append({'id':id,'definition':definition,'source':'com','tests':tests,'product_status':'NOT_RUN'})
for m in mapping:
    for c in newcases:
        if m['id'] in c['related_requirement_ids'] and c['attempted']:m['tests']=list(dict.fromkeys(m['tests']+[c['case_id']]))
write('traceability.json',{'mappings':mapping,'original_group_mapping':old['groups'],'unresolved_ids':['WORKS01~08'],'mapping_limit':'Related diagnostic evidence only, not full AC coverage. CHG05/WM02/04/05/06/SAFE09 have no new effect test.'})
lines=['# PLAN-06 TV/AC 추적성','', '정의는 references/에 저장한 Notion 조회본과 대조했다. 설계 문서의 후보 AC 및 제품 NOT_RUN 상태를 유지한다. 아래 연결은 축소 독립 증거이며 AC 전체 수락이 아니다.','', '| ID | 원문 정의 요지 | 신규 연결 | 제품 상태 |','| --- | --- | --- | --- |']
for m in mapping:lines.append(f"| {m['id']} | {m['definition']} | {', '.join(m['tests']) or '신규 시험 없음'} | NOT_RUN |")
lines+=['','## 기존 그룹별 연결 보존','','| 그룹 | 기존 TV/AC/요구사항 원문 | 그룹 판정 |','| --- | --- | --- |']
for g in old['groups']:lines.append(f"| {g['id']} | {g['related_ids']} | {g['status']} |")
lines+=['','## 누락 및 해석 한계','','WORKS01~08 개별 정의는 미확인으로 남기고 추정하지 않았다. CHG05 원본 변경/누락 서비스, WM02 기존 선택, WM04 삭제 격리, WM05 이동 실패, WM06 reset, SAFE-AC09 MCP 우회는 신규 제품 효과 증거가 없다. TV-W16은 기존 I/O 측정만 있고 QWebEngine 반복 자원 측정은 미확보다.','', 'SAFE-AC01의 실제 Save 해시 불변은 주장하지 않는다. TV-W07의 외부 kill은 staging 한 지점이며 6개 os._exit checkpoint 및 실제 전원 장애와 구분한다. TX01의 전체 제품 commit/내구성 수락은 미실행이다. VAL02는 합성 envelope/LOC2 경계만, VAL03은 후보 모호성만 검증했다. WM03은 acquisition operation 중복 miniature만 검증했으며 실제 registry 서비스는 없다.','', '정확한 출처 및 개별 연결은 traceability.json의 source 필드와 references/{source}.json을 참조한다. TV-W01~04/10~12/14~15의 세부 표현은 PLAN-06-09의 묶음 정의를 풀어 표시했으며 새 규칙을 발급하지 않았다.']
write('coverage-matrix.md','\n'.join(lines)+'\n')

locinvalid=sum(len(x['invalid_utf8_ordinals']) for x in loc['binary']);manifest_totals=collections.Counter()
for m in pkg['manifest']:manifest_totals.update(m['counts'])
write('verification-report-v2.md',f'''# PLAN-06 2차 기술 검증

작성 시각 {now}. 제품 구현 없이 기존 자료 보정 및 독립 fixture 검증을 수행했다. 같은 작업에서 작성한 진단의 자체 검증이며 별도 독립 검토자의 승인으로 주장하지 않는다.

## 기존 결과 및 신규 집계

| 분모 | PASS | PARTIAL | BLOCKED |
| --- | ---: | ---: | ---: |
| 기존 원본 239 | 14 | 9 | 216 |
| 보정 기존 239 | {counts(baseline).get('PASS',0)} | {counts(baseline).get('PARTIAL',0)} | {counts(baseline).get('BLOCKED',0)} |
| 신규 시도 {sum(c['attempted'] for c in newcases)} | {counts([c for c in newcases if c['attempted']]).get('PASS',0)} | {counts([c for c in newcases if c['attempted']]).get('PARTIAL',0)} | 0 |
| 신규 미시도 차단 {sum(not c['attempted'] for c in newcases)} | 0 | 0 | {sum(not c['attempted'] for c in newcases)} |

기존 그룹 PARTIAL 12 / BLOCKED 17 유지. 신규 독립 PASS를 기존 BLOCKED나 제품 AC로 대체하지 않았다. combined 집계는 JSON에만 별도 제공하며 AC 통과율로 해석하지 않는다. 제품 AC 및 TV 전부 NOT_RUN, 7개 위험 전부 OPEN, PLAN-06-10 미완료, 기존 쓰기/Export 게이트 유지.

## 원본 및 환경 확인

AGENTS.md, ENV-06/07, Notion PLAN-06/06-02~07/06-09, PLAN-02-08, PLAN-03-10, SDD-WORK/REQ-EDIT/API-COM을 필요한 범위에서 조회했다. 조회 JSON과 텍스트를 references/에 보존했다. 고정 Windows 게시 증거 31/31 Git blob 일치. 원래 통합 bundle 14개 blob 및 SHA256을 생성기 실행 시 재계산했다. 기존 {len(before)}개 파일 전후 hash 동일={unchanged}. Git checkout head `{gitstate['head']}`, status `{gitstate['status']}`. 저장소는 읽기 전용으로 사용했으며 commit/push/merge/원격 문서 수정 없음.

Windows 11 / Python 3.14.10 / SQLite {env['sqlite']} / 기존 PySide6 6.11.3. 설치·외부 코드·권한 변경 없음. fixture의 실제 GetVolumePathNameW/GetVolumeInformationW 결과는 C: NTFS. 올바른 Win32 구조체 sizeof=52, handle volume serial 및 stat inode 교차 검사. OS sandbox 임시 폴더에만 시험 파일을 작성하고 결과를 새 로컬 v2 폴더로 복사했다. 새로 실제 읽은 입력 {ind['read_input_count']}개 모두 SHA256 전후 동일. 이는 읽은 부분집합 증거이며 전체 게임/Workshop/Save 무결성 주장이 아니다. 활성 Save는 접근하지 않았다.

## 판정 생성기

고정 PASS/고정 관측 문구를 독립 모듈에서 제거했다. 관측 누락 BLOCKED, 불일치 FAIL. {len(gen['negative_tests'])}개 누락·변조 부정 시험 모두 탐지. snapshot 실제 observed는 old/new와 두 파일 세대값으로 집계. binding_rows 120행/302참조, 후보 261/미발견 41로 집계했다. 미발견 41은 기존 후보 검색 규칙에서 공용 FX를 못 찾은 사례이며 실제 파일 부재나 engine binding 실패를 의미하지 않는다. 정확한 차이는 review-corrections.md와 generator-final-observations.json 참조.

## IDENTITY 및 승인/Validation

V2-ID01~04: 독립 SQLite authority-map miniature에서 출처/문맥별 별도 UUID, revision/FileRef 분리, 재연결·재정렬 후 유지, 명시 이동 유지/복제 분리, 모호 후보 UNKNOWN, tombstone 및 backup/restore, favorite/Workspace 링크 유지, acquisition rollback/retry/중복 operation 거부를 관측했다. 실제 identity_map/cache/registry 서비스 수락이 아니다.

V2-AP01~02: revision/generation/payload/목적/목적지/기존 출력/scope/ruleset/의존성 지문 변경, 만료/동시 요청/토큰 replay/동일 operation 재실행 거부와 완료 receipt 조회를 분리했다. V2-VAL01은 SAVE_BLOCK/EXPORT_BLOCK 및 필수 UNKNOWN/NOT_RUN의 차단, 가상 build 모델의 보호 파일/registry hash 불변을 확인했다. Workspace·직접 Export·Mod Builder·MCP 제품 효과는 V2-B08로 별도 BLOCKED.

V2-VAL02는 scope/mandatory/blocking_policy/verification/severity를 독립 필드로 다루는 16행 축소 행렬을 추가했다. severity가 WARNING이어도 필수 SAVE_BLOCK/EXPORT_BLOCK의 FAIL/UNKNOWN/NOT_RUN은 해당 효과를 차단한다. N/A 근거 누락은 허용하지 않으며 snapshot/index/ruleset/scope/의존성/manifest 지문 변경에 따른 report stale도 검사했다. 구체 제품 rule catalog를 확정하거나 제품 Validation을 대체하지 않는다.

## Windows 경로·저장·복구·잠금

V2-WIN01~05: fixture NTFS/handle/parent identity, 보호 경로 중첩/traversal/UNC/device/예약명/ADS/case/file-folder 충돌을 축소 검사했다. ADS는 fixture만 작성했으며 UNC/device/예약명 실제 시스템 대상은 열지 않았다. 중간 directory를 바꾼 뒤 열린 handle과 새 경로 identity 차이를 관측했다. 이는 모든 경합 interleaving에 대한 안전 증명은 아니다.

Symlink WinError 1314, junction access denied, hardlink WinError 5로 생성 실패. 권한 또는 sandbox 영향 원인 분리는 미확정이며 제한 우회하지 않았다. V2-WIN02는 held 교체 실패/정상본 hash 불변, released 교체 성공의 대조군을 확보했다. 해당 범위에서 share-denial 해석을 뒷받침하지만 기존 U-08을 소급 PASS로 바꾸지 않는다.

V2-TX01은 journal/pointer/manifest 누락·손상·불일치의 RO 및 반복 판정 멱등성을 확인했다. V2-TX02는 ENOSPC/EACCES/백업 실패/응답 유실을 주입했으며 실제 ACL/디스크 고갈이 아니다. V2-TX03은 외부 Popen.kill로 staging child를 종료하고 이전 pointer 불변을 확인했다. 기존 os._exit 6개 checkpoint, 실제 전원 장애와 구분한다. V2-TX04는 writer 소유자 강제 종료 후 byte-range lock 재획득, V2-TX05는 miniature lease 유지 중 GC 보류/해제 후 삭제, V2-TX06은 SQLite refresh rollback→INDEX_PENDING/stale→재연결 재요청을 관측했다.

V2-REC02는 가상 clock의 60초 경계/OFF, frozen/current generation, dirty 유지, newer draft 보존/stale base, retention 5/10/20/OFF와 보호 참조 제외, 복원 시 신규 revision, 삭제 미승인 보존/승인 후 제거를 시험했다. 실제 scheduler·서비스·UI는 NOT_RUN. 전체 immutable snapshot + durable journal + revision pointer 채택은 유지한다. durable flush/전원 장애 및 실제 제품 recovery는 미검증이다.

보완 시험 V2-WR01은 별도 프로세스의 Windows 공유 byte-range reader lease를 유지하는 동안 exclusive GC claim이 실패하고, 해제 후 획득 및 fixture 삭제가 성공하는 것을 관측했다. V2-WR02는 실제 임시 journal/pointer/manifest 파일의 누락·JSON 손상·snapshot hash 불일치·불일치 상태를 읽어 RO로 판정하고 3회 반복 결과 및 이전 정상본 SHA256 불변을 확인했다. 이것도 제품 복구 서비스나 전원 내구성 수락이 아니다.

## LOC2

기존 표본 27개(LOC2 26, LOC 1)와 XML 10개를 재사용해 읽기 전용 분석했다. 언어/출처/확장자는 기록했으며 명시적 format version은 UNKNOWN이다. 27/27은 독립 구조 가설의 header/section/alignment/hash group/value-list/string length 범위 검사에 맞았다. 원문 prefix/raw/flags digest를 기록했다. 관측 gap/tail/alias는 이 표본 가설에서 0이며 지원 의미를 확정하지 않는다.

strict UTF8에 실패한 raw ordinal {locinvalid}개를 관측했다. binary colour/opaque sequence 등 해석은 UNKNOWN; 대체 문자로 재인코딩하지 않았다. XML 중복 ID/언어별 다중 대사·보호 토큰을 집계했다. 실제 hash→XML ID의 정확한 규칙과 미복원 ID는 UNKNOWN. V2-LOC02~03에서 합성 보호 토큰·충돌 후보·stale 작업/중복 ordinal 거부, 손상 구조 6종·gap/tail/alias/opaque bytes의 편집 차단을 검사했다. 손상 LOC2의 LOC fallback은 시도하지 않고 거부했다. 변경 대상 이외 raw bytes 보존은 합성 ordinal 변경까지만 검증했으며 실제 파일 수정·compiler roundtrip·게임 표시 증거는 없다. no-op byte 복사는 공식 roundtrip으로 계산하지 않는다. 원문 손실 위험으로 실제 편집/생성 차단 유지.

## PACKAGE

sample_project.xml 1개와 Workshop project.xml 4개를 비교했다. Workshop 표본의 PreviewIconFile/PublishedFileId 추가를 관측했으나 게임 필수 필드 규칙으로 승격하지 않았다. manifest 4개를 어휘/실경로/reparse 검사 후 읽었다. 집계 {dict(manifest_totals)}, self-reference {sum(m['self_references'] for m in pkg['manifest'])}건. 누락/크기 불일치/self-reference/중복의 개별 필드 분리; 이 표본의 중복·unsafe는 관측되지 않았다. path/size 가설이며 실제 엔진 필터 규칙은 UNKNOWN이다. 실제 표본 내용의 SHA256을 기록하고 동일 크기 합성 변조는 hash로 탐지했다.

게임 XML metadata와 프로그램 내부 SHA256 manifest를 분리했다. V2-PK02 독립 graph에서 누락/순환/외부 참조/미확인 규칙 차단, V2-PK03 신규 directory 게시와 기존 directory의 backup→publish 순차 처리·단계별 오류/복구를 분리했다. Workspace pointer 증거로 Export directory 교체를 대체하지 않았다. 비어 있지 않은 directory의 원자 교체/전원 내구성은 보장하지 않는다. 파일 생성, manager 인식, 활성화, 게임 적용은 별도이며 후 3단계 BLOCKED.

V2-PK04는 별도 synthetic manifest로 duplicate/missing/self-reference/크기 불일치의 분류를 확인하고 실제 임시 파일을 good→evil(동일 4 bytes)로 변경해 크기는 같지만 SHA256이 달라지는 것을 관측했다.

## RUNTIME

기존 header 411개 2.1.27/오류0, PNG 1443 decode 및 atlas 후보 결과를 재집계했다. blood_splatter 38/mark_target 3은 참조 수, filename 리소스 존재 및 실제 binding과 분리했다. atlas 크기 불일치 5개 및 leper hew texture 후보 미발견은 기존 asset 증거에 남아 있다. 최신 binding_rows의 hew 스켈레톤 후보와 atlas texture 후보 미발견은 서로 다른 검색이다. PNG-only 확인은 Spine render가 아니다.

QWebEngineView 정상 GPU 설정에서 import→QApplication→첫 view 생성은 관측했다. local HTML load 단계에서 exit 0x80000003. 다섯 회 반복/종료/WebGL/GPU/host 자원 수치는 미확보다. stdout/stderr/exit/stage 로그를 보존하고 PARTIAL/ENVIRONMENT_LIMIT로 기록했다. GPU나 Chromium sandbox를 끄지 않았다. 정확한 Spine 2.1.25/2.1.27 runtime 권리 확보 전 외부 runtime은 도입하지 않았다.

## SAVE 및 LOADORDER

V2-SV02~03은 SYN0 합성 envelope의 header/offset/count 6개 손상, hash 복수 후보 및 미등록 클래스 UNKNOWN, 보유/사망/해고 roster projection, slot 변경 시 stale snapshot 거부, read error와 empty/filter off 구분을 관측했다. 실제 DSON decoder나 실제 Save가 아니다. 승인된 테스트 Save 복사본 전까지 실제 decode/게임 화면 대조 BLOCKED.

V2-LO01에서 탐색/표시/계획/실제 활성/engine winner를 분리하고 동일 경로/다른 파일 동일 ID/언어별 Localization 후보를 구분했다. game-ab-matrix.json은 240개 계획 행(AB/BA×언어2×format5×DLC3×manifest4)이며 모두 NOT_RUN이다. 실제 winner는 UNKNOWN, 자동 설치/활성화/설정 변경 없음.

## 남은 차단 및 재현

blocker-register.json은 기존 차단과 신규 환경/자료/권리/승인 차단의 원인·재개 조건·기능을 사례별로 기록한다. WORKS01~08은 정확한 개별 정의를 추정하지 않았다. coverage-matrix.md와 traceability.json에 연결과 누락을 분리했다.

실행: 기존 verified venv의 `python -B -X utf8 probes_v2.py`, `supplemental_probe.py`, `webengine_probe.py`, 생성기 관측 재평가, `build_reports.py`. 모든 진단 source는 v2 폴더 안에 있으며 환경 경로는 로컬 전용이다. stdout을 PowerShell UTF8 Set-Content로 저장하고 sandbox temp 출력만 v2로 복사했다. 원본 GitHub/Notion 및 기존 로컬 증거는 변경하지 않았다. `evidence-sha256.txt`는 자기 자신 제외 제출 파일의 SHA256 목록이다.
''')
write('REVIEW-FOR-CHATGPT.md',f'''# PLAN-06 재검토 인계

기존 239 보정: PASS 12 / PARTIAL 11 / BLOCKED 216. 그룹 PARTIAL 12 / BLOCKED 17. 신규 결과 {counts(newcases)}. 제품 AC/TV NOT_RUN, 7 OPEN, PLAN-06-10 미완료. 위험 해제 및 제품 구현 없음.

| 위험 | 변경 증거 | 남은 검토 질문 |
| --- | --- | --- |
| IDENTITY | V2-ID01~04 SQLite 출처/문맥/이동·복제/tombstone/backup/link/operation miniature | 실제 identity_map/registry 서비스 전 무엇을 추가 실증해야 하는가? |
| WRITE | held/released 대조군, corrected handle ABI 검증, 외부 kill/owner lock 회수, journal 부정시험, 오류 주입, index stale, autosave model | sandbox temp의 성공을 제품 쓰기 게이트로 승격하지 않는 경계가 충분한가? 실제 flush/ACL/ENOSPC/power-loss와 제품 boundary 시험 필요 |
| RUNTIME | 411 header 재집계, 공용 FX 38/3, atlas 예외와 leper 후보 분리, QWebEngine view 생성 후 0x80000003 | Qt 페이지 load 장애의 환경 진단과 라이선스 확보 전 허용 범위는? render/자원 측정 미완료 |
| SAVE | SYN0 손상6종/roster·slot·stale·오류·filter 분리 | 승인 Save 복사본이 있어야 실제 DSON/화면 비교 가능 |
| LOC2 | 27 구조가설 일치, strict UTF8 실패 ordinal {locinvalid}, XML10, 손상/alias/gap/tail 부정시험 | binary colour 등 opaque 의미와 정확한 hash 복원 전 편집 차단 유지가 적절한가? 공식 compiler roundtrip 필요 |
| LOADORDER | 후보 범위 분리 및 240행 계획 | 별도 승인된 profile로 어떤 대표 subset부터 엔진 A/B를 실행할 것인가? |
| PACKAGE | XML5/manifest4 안전 검사, SHA256, 신규 게시/기존 순차 복구 독립 증거 | 실제 엔진 manifest 규칙/metadata 필수값/manager 인식은 여전히 UNKNOWN |

생성기 누락·변조 {len(gen['negative_tests'])}/{len(gen['negative_tests'])} 탐지. 원본 게시 31/31 blob 일치 및 기존 파일 {len(before)}개 hash 불변. evidence-sha256.txt, original-preservation-check.json 참조.

자체 진단 수정: run01 Win32 구조체 ABI 잘못된 자료는 사용 제외, run02 sizeof52/volume/stat 교차 검사로 대체했다. 같은 작성자의 검증이며 별도 독립 리뷰 완료가 아니다. 실제 제품 acceptance와 독립 PASS를 혼합하지 않는다.

필수 읽기: review-corrections.md → verification-report-v2.md → verification-results-v2.json → coverage-matrix.md → blocker-register.json. 원본 텍스트·관측은 originals/ 및 기존 폴더에 유지했다. 로컬 경로/게임·모드 파일명 포함 자료이므로 이번 요청 범위대로 외부 게시하지 않았다.
''')
write('README.md','''# PLAN-06 local v2 evidence

Start with verification-report-v2.md and review-corrections.md. No product implementation or remote writes.

Reproduction sources: probes_v2.py (sandbox-temp output), supplemental_probe.py (JSON stdout), webengine_probe.py (local HTML only), finalize_v2.py (evaluate/negative_tests), build_reports.py (sandbox-temp report output). PowerShell copies generated outputs to this NEW folder. Do not execute legacy finalize.py as a product check.

Preserved failed/invalid diagnostic observations: runs/run01 identity ABI output is superseded; webengine attempts are failures, not successful WebGL qualification. fixture databases are synthetic and local-only.
''')
print(str(OUT))
