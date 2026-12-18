# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Validate v2 evidence contract and hashes, not product acceptance."""
import collections,hashlib,json,pathlib,sys
R=pathlib.Path(__file__).resolve().parent
def load(n):return json.loads((R/n).read_text(encoding='utf-8-sig'))
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
o=load('verification-results-v2.json');errors=[];checks={}
def check(name,result):checks[name]=bool(result);errors.extend([] if result else [name])
rows=o['cases'];baseline=[r for r in rows if r['record_kind']=='CORRECTED_HISTORICAL'];new=[r for r in rows if r['record_kind']!='CORRECTED_HISTORICAL'];ids={r['case_id'] for r in rows}
required=['parent_case_id','independent_test_id','risk_ids','related_requirement_ids','execution_scope','attempted','expected_result','actual_result','status','blocker_codes','evidence_refs','environment','fixture_id','integrity_scope','prerequisite_ids','resume_conditions','blocked_features','product_acceptance']
check('all_required_fields',all(all(k in r for k in required) for r in rows));check('unique_case_ids',len(ids)==len(rows));check('valid_parent_case_ids',all(r['parent_case_id'] in ids for r in rows));check('historical_239',len(baseline)==239)
check('historical_corrected_counts',dict(collections.Counter(c['status'] for c in baseline))=={'PASS':12,'PARTIAL':11,'BLOCKED':216});check('groups_preserved',o['corrected_historical_counts']['groups']=={'PARTIAL':12,'BLOCKED':17});check('risk_ids_unique',all(len(r['risk_ids'])==len(set(r['risk_ids'])) for r in rows))
check('scope_enum',all(isinstance(r['execution_scope'],list) and r['execution_scope'] and set(r['execution_scope'])<=set(o['execution_scope_enum']) for r in rows));check('blocker_enum',all(set(r['blocker_codes'])<=set(o['blocker_code_enum']) for r in rows));check('blocked_concrete_reasons',all(r['blocker_codes'] and r['resume_conditions'] and r['actual_result'] for r in rows if r['status']=='BLOCKED'));check('PASS_attempted_and_observed',all(r['attempted'] and r['actual_result'] and r['evidence_refs'] for r in rows if r['status']=='PASS'));check('product_acceptance_NOT_RUN',all(r['product_acceptance']=='NOT_RUN' for r in rows));check('all_risks_OPEN',set(o['risk_states'].values())=={'OPEN'});check('PLAN0610_not_completed',o['plan_06_10']=='NOT_COMPLETED')
bad=[];refcount=0
for r in rows:
    for ref in r['evidence_refs']:
        p=R/ref['path'];refcount+=1
        if not p.is_file() or h(p)!=ref['sha256']:bad.append({'case':r['case_id'],'ref':ref})
check('all_evidence_hash_refs_match',not bad);check('originals_unchanged',load('original-preservation-check.json')['unchanged']);pin=load('references/pinned-local-comparison.json');check('pinned_windows_31_blobs_match',len(pin)==31 and all(x.get('match') for x in pin));neg=load('generator-final-observations.json')['negative_tests'];check('negative_36_detected',len(neg)==36 and all(x['detected'] for x in neg));check('actual_read_input_hashes_unchanged',all(x['unchanged'] for x in load('read-input-integrity.json')))
mapping=load('traceability.json')['mappings'];check('traceability_tests_resolve',all(t in ids for m in mapping for t in m['tests']));check('traceability_product_NOT_RUN',all(m['product_status']=='NOT_RUN' for m in mapping));check('new_count_45',len(new)==45);check('new_attempted_37',sum(r['attempted'] for r in new)==37)
result={'checks':checks,'checks_passed':sum(checks.values()),'checks_total':len(checks),'errors':errors,'bad_evidence_refs':bad,'evidence_ref_count':refcount,'case_count':len(rows),'new_counts':dict(collections.Counter(c['status'] for c in new)),'meaning':'Package consistency only; no product AC acceptance'}
print(json.dumps(result,ensure_ascii=True,indent=2));sys.exit(bool(errors))
