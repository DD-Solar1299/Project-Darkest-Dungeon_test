# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Targeted report/generator/script validation. No actual Save/game/tool execution."""
from prepare_v3 import *
from finalize_v3 import load_inventory,strict_json,evaluate
import tempfile,py_compile,copy,ast,gzip,base64
OUT=pathlib.Path(tempfile.mkdtemp(prefix='dd-v3-validation-'));checks=[]
def check(name,value):
    checks.append({'check':name,'pass':bool(value)})
    if not value:raise AssertionError(name)
required=['REVIEW-FOR-CHATGPT.md','verification-delta-v3.md','verification-results-v3.json','generator-negative-tests-v3.json','blocker-register-v3.json','coverage-matrix-v3.md','environment-readiness.md','runtime-license-research.md','user-action-required.md']
check('all required substantive deliverables present',all((R/n).is_file() and (R/n).stat().st_size for n in required))
for p in R.glob('*.py'):py_compile.compile(str(p),cfile=str(OUT/(p.stem+'.pyc')),doraise=True)
check('all independent Python scripts compile',True)
v=load(R/'verification-results-v3.json');g=load(R/'generator-negative-tests-v3.json');b=load(R/'blocker-register-v3.json');e=load(R/'expected-inventory-v3.json')
check('57 mutation tests detected',g['total']==57 and len(g['negative_tests'])==57 and all(t['detected'] and t['result']['status']!='PASS' for t in g['negative_tests']))
check('12 positive controls pass',len(g['normal_control'])==12 and all(t['status']=='PASS' for t in g['normal_control'].values()))
check('historical Qt positive control reused without fabricated events',load(R/'historical-reassessment-v3.json')['U-16.01']['status']=='PASS')
check('69 unique requested blockers separated',len(b['cases'])==69 and len({x['case_id'] for x in b['cases']})==69 and all(x['independent_product_implementation_required'] is False for x in b['cases']))
check('8 V2 blocked entries have parent and contract links',len(b['v2_blocked_links'])==8 and all(x['parents'] and x['related_ids'] for x in b['v2_blocked_links']))
check('6 domain readiness states',len(v['domains'])==6)
check('all 7 risks OPEN and product not run',len(v['risk_states'])==7 and set(v['risk_states'].values())=={'OPEN'} and v['product_AC_TV']=='NOT_RUN' and v['plan_06_10']=='INCOMPLETE')
check('new counts agree with rows',dict(__import__('collections').Counter(x['status'] for x in v['new_cases']))==v['new_counts'])
stat=load(R/'static-local-analysis-v3.json')
check('27 copies match and 62 invalid UTF8 remain UNKNOWN',len(stat['localization']['byte_copy'])==27 and all(x['bytes_equal'] and x['sha256']==x['copy_sha256'] for x in stat['localization']['byte_copy']) and len(stat['localization']['invalid_utf8'])==62)
check('all 426 independent inventory fingerprints match historical inputs',len(e['input_fingerprints'])==426 and all(x['historical_match'] for x in e['input_fingerprints']))
check('all original files unchanged',load(R/'original-preservation-check.json')['all_unchanged'])
check('pinned v2 executable body equals preserved original',load(R/'pinned-v2-generator-check.json')['body_equal_after_removing_known_archival_header_and_normalizing_newlines'])
# Exercise the real inventory loader, with a separate reviewed digest supplied by this test setup.
src=R/'expected-inventory-v3.json';digest=h(src.read_bytes());check('normal provenance loader',load_inventory(src,digest)['schema']==3)
input_tests=[]
for name,payload,sha256 in [('missing reviewed digest',None,''),('wrong provenance',None,'0'*64),('duplicate JSON keys','{"schema":3,"schema":3}',None),('malformed JSON','{broken',None),('unsupported schema','{"schema":99}',None)]:
    p=src
    if payload is not None:p=OUT/'invalid.json';p.write_text(payload,encoding='utf-8');sha256=h(p.read_bytes())
    try:load_inventory(p,sha256);detected=False
    except (ValueError,KeyError,TypeError):detected=True
    input_tests.append({'name':name,'detected':detected});check('input rejection '+name,detected)
check('missing expected input never passes',all(x['status']=='BLOCKED' for x in evaluate({}, {}, None).values()))
# Validate user diagnostic imports/version symbols without creating QApplication or WebEngineView.
q=subprocess.run([sys.executable,'-c',"import json,PySide6;from PySide6.QtCore import qVersion;from PySide6.QtWebEngineCore import qWebEngineVersion,qWebEngineChromiumVersion;print(json.dumps({'PySide6':PySide6.__version__,'Qt':qVersion(),'QtWebEngine':qWebEngineVersion(),'Chromium':qWebEngineChromiumVersion()}))"],capture_output=True,text=True,timeout=15)
check('desktop diagnostic version API symbols available',q.returncode==0)
result={'checks':checks,'passed':sum(c['pass'] for c in checks),'failed':0,'additional_generator_input_tests':input_tests,'total_negative_mutations_plus_input_tests':g['total']+len(input_tests),'qt_versions':json.loads(q.stdout),'test_scope':'static/API/synthetic only; actual game/compiler/manager/Save and desktop UI NOT_RUN'}
print('TRANSFER:'+base64.b64encode(gzip.compress(json.dumps({'validation-v3.json':json.dumps(result,ensure_ascii=False,indent=2)}).encode())).decode())
