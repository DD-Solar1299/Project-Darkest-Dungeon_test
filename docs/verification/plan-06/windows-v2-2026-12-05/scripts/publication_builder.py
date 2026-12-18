# Publication builder archival source.
"""Build publication copies only; preserve all original verification files."""
import ast,collections,copy,hashlib,json,pathlib,re,tempfile
HERE=pathlib.Path(__file__).resolve().parent
R=HERE.parent/'plan-06-verification-v2-20261205'
OUT=pathlib.Path(tempfile.mkdtemp(prefix='dd-v2-publication-'))
files={};transforms=[];mapping={}
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def textread(p):
    b=p.read_bytes()
    return b.decode('utf-16') if b.startswith((b'\xff\xfe',b'\xfe\xff')) else b.decode('utf-8-sig')
oldstate={str(p.relative_to(R)):sha(p.read_bytes()) for p in R.rglob('*') if p.is_file()}
mods=set()
for n in ['package-analysis.json','read-input-integrity.json','independent-results.json','originals/observations-final.json','originals/asset-observations.json']:
    s=(R/n).read_text(encoding='utf-8-sig');mods.update(re.findall(r'WORKSHOP/([^/"\\]+)[/\\]',s));mods.update(re.findall(r'content[/\\]+262060[/\\]+([^/"\\]+)',s))
aliases={name:f'MOD-{i:03}' for i,name in enumerate(sorted(mods),1)}
prefixes={
'<VERIFIED_VENV_PYTHON>':'<VERIFIED_VENV_PYTHON>',
'<LOCAL_REPO>':'<LOCAL_REPO>',
'<LOCAL_VERIFICATION_ROOT>':'<LOCAL_VERIFICATION_ROOT>',
'<GAME_ROOT>':'<GAME_ROOT>',
'<WORKSHOP_ROOT>':'<WORKSHOP_ROOT>',
'<GIT_EXE>':'<GIT_EXE>',
}
def clean(s):
    for old,new in prefixes.items():
        for sep in ['/',chr(92),chr(92)*2,chr(92)*4]:s=re.sub(re.escape(old.replace('/',sep)),lambda m:new,s,flags=re.I)
    # Normalize only matched account sandbox prefixes, never whole source code.
    s=re.sub(r'C:[/\\]+Users[/\\]+user[/\\]+AppData[/\\]+Local[/\\]+Packages[/\\]+openai\.codex_[^\s"\']+?[/\\]+AC[/\\]+#!sandbox\.\{[^}]+\}[/\\]+Temp[/\\]+dd-(?:plan06-v2|v2-supplement)-[^/\\\s"\']+', '<V2_FIXTURE_ROOT>',s,flags=re.I)
    for old,alias in aliases.items():s=s.replace(old,alias)
    # Remaining account-prefix references in diagnostic errors become neutral placeholders.
    s=re.sub(r'C:[/\\]+Users[/\\]+user', '<LOCAL_ACCOUNT_ROOT>',s,flags=re.I)
    return s
def scrub(o):
    if isinstance(o,str):return clean(o)
    if isinstance(o,list):return [scrub(v) for v in o]
    if isinstance(o,dict):
        out={}
        for k,v in o.items():
            if k in ['volume_root','final_path','fixture_root'] and isinstance(v,str) and v.upper().startswith('C:') and len(v)<=4:v='<FIXTURE_VOLUME_ROOT>'
            out[clean(k)]=scrub(v)
        return out
    return o
def encode(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n'
def put(name,value):files[name]=clean(value) if isinstance(value,str) else encode(scrub(value))
def chunk_array(name,rows,budget=55000):
    parts=[];chunk=[]
    for row in rows:
        if chunk and len(encode(chunk+[row]).encode('utf-8'))>budget:
            part=name.removesuffix('.json')+f'/part-{len(parts)+1:03}.json';put(part,chunk);parts.append(part);chunk=[]
        chunk.append(row)
    if chunk or not parts:
        part=name.removesuffix('.json')+f'/part-{len(parts)+1:03}.json';put(part,chunk);parts.append(part)
    return parts
def sharded(name,obj,key=None):
    value=obj[key] if key else obj;parts=chunk_array(name,value)
    envelope={k:v for k,v in obj.items() if k!=key} if key else {}
    envelope.update(publication_layout='ordered JSON array parts; concatenate arrays in listed order',array_field=key or 'root_array',row_count=len(value),parts=parts)
    put(name,envelope);mapping[name]={'published_entry':name,'parts':parts,'local_sha256':sha((R/name).read_bytes()) if (R/name).exists() else None}
    return parts

# Seven requested deliverables, with large arrays split without dropping cases.
result=load(R/'verification-results-v2.json')
result['publication_note']='Authorized follow-up publication only. Original no-remote-write statements describe verification execution, not this upload. Local evidence hash references are retained as local_source_sha256; see publication-index.json for transformed copies.'
for c in result['cases']:
    for ref in c['evidence_refs']:ref['hash_scope']='LOCAL_ORIGINAL; transformed publication hash in publication-index.json'
sharded('verification-results-v2.json',result,'cases')
sharded('blocker-register.json',load(R/'blocker-register.json'),'entries')
for n in ['review-corrections.md','verification-report-v2.md','coverage-matrix.md','REVIEW-FOR-CHATGPT.md']:
    s=textread(R/n)
    s+='\n\n## 후속 게시 안내\n\n사용자 요청에 따른 비식별 게시 사본이다. 본문의 GitHub/Notion 변경 없음은 기술 검증 당시 상태이며 이번 후속 게시를 포함하지 않는다. 계정·절대 경로 및 Workshop 루트명은 치환했고 원본은 로컬과 기존 고정 commit에 유지했다. 대용량 JSON은 동명 entry JSON의 parts를 순서대로 연결해서 읽는다. 원본 SHA256와 게시본 SHA256는 구분하며 publication-index.json과 게시본 evidence-sha256.txt를 참조한다. references/ Notion 전체 스냅샷 및 binary fixture DB는 로컬에만 보존하며 source-catalog.json의 Notion URL과 독립 스크립트로 확인한다.\n'
    put(n,s)

for n in ['independent-results.json','supplemental-results.json']:
    put(n,load(R/n))
for n in ['generator-final-observations.json','generator-evaluation.json','generator-negative-tests.json','game-ab-matrix.json','package-validation.json','original-preservation-check.json','git-readonly-check.json','source-catalog.json','traceability.json']:
    put(n,load(R/n))
sharded('read-input-integrity.json',load(R/'read-input-integrity.json'))
pa=load(R/'package-analysis.json');manifest=pa.pop('manifest');put('metadata-comparison.json',pa)
put('package-analysis.json',{'metadata_file':'metadata-comparison.json','manifest_parts':chunk_array('package-analysis-manifests.json',manifest),'schema_note':'same manifest rows, partitioned without content payload'})
la=load(R/'loc2-analysis.json');binary=la.pop('binary');xml=la.pop('xml');binarymeta=[]
for i,row in enumerate(binary,1):
    raw=row.pop('raw_digests',[]);parts=chunk_array(f'loc2-raw-digests/sample-{i:02}.json',raw) if raw else []
    row['raw_digest_parts']=parts;row['raw_digest_count']=len(raw);binarymeta.append(row)
put('loc2-analysis.json',{'binary':binarymeta,'xml_parts':chunk_array('loc2-xml-analysis.json',xml),'schema_note':'raw ordinal SHA256 arrays moved to ordered parts, no raw source bytes posted'})

# Evidence underlying historical reassessment; omit installation inventory only.
o=load(R/'originals/observations-final.json');inventory=o.pop('game_inventory');o['game_inventory_summary']={'files':len(inventory),'local_full_inventory_omitted':True,'canonical_inventory_sha256':sha(json.dumps(inventory,sort_keys=True,separators=(',',':')).encode())};fingerprints=o.pop('input_integrity');o['input_integrity_parts']=chunk_array('originals/input-integrity.json',fingerprints);o.pop('historical_sha_list',None)
put('originals/observations-final.json',o)
a=load(R/'originals/asset-observations.json');a['input_parts']=chunk_array('originals/asset-inputs.json',a.pop('inputs'));put('originals/asset-observations.json',a)
sharded('originals/verification-results.json',load(R/'originals/verification-results.json'),'cases')
put('originals/finalize.py', '# DEIDENTIFIED ARCHIVAL COPY; not executed in this form.\n'+textread(R/'originals/finalize.py'))
put('originals/verification-report.md',textread(R/'originals/verification-report.md'))
put('references/pinned-local-comparison.json',load(R/'references/pinned-local-comparison.json'))
put('references/original-before.json',load(R/'references/original-before.json'))
put('references/pinned-tree.json',load(R/'references/pinned-tree.json'))
put('runs/run01/independent-results.json',load(R/'runs/run01/independent-results.json'))
put('runs/run01/execution.log',textread(R/'runs/run01/execution.log'))
for n in ['execution.log','webengine-attempt1-stdout.log','webengine-attempt1-stderr.log','webengine-attempt2-stdout.log','webengine-attempt2-stderr.log','webengine-attempt3-stdout.log','webengine-attempt3-stderr.log','webengine-attempt2.json','webengine-attempt3.json','supplemental-stderr.log']:
    put(n,load(R/n) if n.endswith('.json') else textread(R/n))
for n in ['probes_v2.py','supplemental_probe.py','webengine_probe.py','finalize_v2.py','build_reports.py','prepare.py','validate_package.py']:
    put('scripts/'+n,'# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.\n'+textread(R/n))
put('scripts/publication_builder.py','# Publication builder archival source.\n'+pathlib.Path(__file__).read_text(encoding='utf-8'))
put('LOCAL-ORIGINALS-SHA256.txt',''.join(v+'  '+k+'\n' for k,v in sorted(oldstate.items())))
put('README.md','''# PLAN-06 2차 검증 — ChatGPT 재검토 자료

**7개 위험 OPEN / 제품 AC·TV NOT_RUN / PLAN-06-10 미완료 / 쓰기·Export 게이트 유지.**

사용자가 승인한 후속 증거 게시다. 기존 1차 자료와 로컬 2차 원본은 보존한다. 제품 구현·main 변경·merge 없음.

읽기 순서: [재검토 인계](REVIEW-FOR-CHATGPT.md) → [보정 내역](review-corrections.md) → [2차 보고서](verification-report-v2.md) → [결과 entry JSON](verification-results-v2.json) → [추적성](coverage-matrix.md) → [차단 register](blocker-register.json).

- 기존 239 보정: PASS12 / PARTIAL11 / BLOCKED216. 그룹 PARTIAL12 / BLOCKED17.
- 신규45: PASS34 / PARTIAL3 / BLOCKED8. 시도37, 미시도 차단8. 합계284는 AC 수락 분모가 아니다.
- 생성기 변조/누락36/36 탐지. 로컬 package 계약23/23 점검, 원본106개 파일 hash 점검. 게시본은 별도 SHA256 목록을 사용한다.
- 부분 결과: symlink/junction/hardlink 생성 제한, LOC2 opaque 의미 미확정, QWebEngine view 생성 후 0x80000003 종료.

## 증거와 스크립트

[실측 결과](independent-results.json), [추가 실측](supplemental-results.json), [생성기 및 부정시험](generator-final-observations.json), [실행 로그](execution.log), webengine-attempt*.log/json, scripts/의 독립 source, [LOC2 분석](loc2-analysis.json), [metadata/manifest 분석](package-analysis.json), [읽은 입력 지문](read-input-integrity.json), [게임 A/B 계획240행](game-ab-matrix.json).

대용량 JSON의 entry 파일은 parts 배열을 제공한다. 해당 배열 파일을 순서대로 연결하면 원래 array가 된다. LOC2 raw ordinal digest는 sample별 parts에 있다. 실제 게임 bytes/Save/DB/exe/이미지는 게시하지 않았다. fixture DB는 scripts/에서 재생성할 수 있고 원본은 로컬에 유지했다.

scripts/는 실행 source의 비식별 보관 사본이다. 절대 경로/Workshop 폴더명만 치환했으며 해당 사본을 그대로 재실행했다고 주장하지 않는다. 원본 환경/파일을 로컬에서 설정하고 별도 신규 결과 폴더로 실행해야 한다. 최초 실행 전체를 반복하거나 제품 판정을 승격하지 않는다.

각 case의 evidence_refs.sha256은 LOCAL_ORIGINAL hash다. publication-index.json에서 로컬 파일→게시 entry/parts, local_source_sha256, 게시본 sha256를 구분한다. 로컬 hash와 비식별 사본 hash가 다른 것은 의도된 변환이다. [게시본 SHA256](evidence-sha256.txt) 및 [게시 사전점검](publication-validation.json)을 사용한다.

Notion 설계 원문은 [출처 목록](source-catalog.json)의 URL로 확인한다. 대화/Notion 전체 스냅샷과 전체 설치 목록은 게시하지 않았다. 기존 원본은 commit e18157ca3f2365dd6162ed5819c212c211bb05c5의 windows-2026-12-05/ 및 요청서 commit409907c871ab31c83f9f4fb6dc8794089aef8bf4에 유지된다.

이 게시본은 같은 작업 작성자의 기술 진단이며 별도 독립 리뷰 완료가 아니다.
''')

# Audit publication contents before creating remote objects.
violations=[];syntax=[]
for name,text in files.items():
    if re.search(r'(?i)C:[/\\]+Users[/\\]+user|#!sandbox\.\{',text):violations.append(name)
    if name.endswith('.py'):
        try:ast.parse(text)
        except SyntaxError as e:syntax.append({'path':name,'error':str(e)})
    if name.endswith('.json'):json.loads(text)
index=[]
for name,text in files.items():
    local=R/name;local=R/name.removeprefix('scripts/') if not local.exists() and name.startswith('scripts/') else local
    index.append({'path':name,'publication_sha256':sha(text.encode()),'git_blob_sha1':hashlib.sha1(b'blob '+str(len(text.encode())).encode()+b'\0'+text.encode()).hexdigest(),'bytes':len(text.encode()),'local_source_path':str(local.relative_to(R)) if local.is_relative_to(R) and local.is_file() else None,'local_source_sha256':sha(local.read_bytes()) if local.is_file() else None})
put('publication-index.json',{'files':index,'sharded_local_files':mapping,'transforms':['Absolute account/install paths replaced with placeholders','Workshop roots aliased MOD-nnn; local mapping not published','UTF16 logs transcoded to UTF8 preserving text','Large arrays split in order, no case dropped','Full installation inventory omitted, count/digest retained','Notion full snapshots and binary fixtures retained locally, source URLs and fixture generator source published'],'originals_preserved':oldstate=={str(p.relative_to(R)):sha(p.read_bytes()) for p in R.rglob('*') if p.is_file()}})
put('publication-validation.json',{'local_cases':284,'corrected_historical_cases':239,'new_cases':45,'new_attempted':37,'new_counts':{'PASS':34,'PARTIAL':3,'BLOCKED':8},'local_source_files_unchanged':oldstate=={str(p.relative_to(R)):sha(p.read_bytes()) for p in R.rglob('*') if p.is_file()},'path_leaks':violations,'archival_python_syntax_errors':syntax,'all_json_parsed':True,'binary_files_posted':0,'permissions_changed':False,'game_manager_compiler_executed':False,'scope':'publication transformation only; no verification rerun or product acceptance'})
if violations or syntax:raise RuntimeError({'path_leaks':violations,'syntax_errors':syntax})
put('evidence-sha256.txt',''.join(sha(text.encode())+'  '+name+'\n' for name,text in sorted(files.items())))
for name,text in files.items():p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8',newline='\n')
print(OUT)
