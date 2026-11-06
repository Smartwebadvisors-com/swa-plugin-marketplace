#!/usr/bin/env python3
"""Offline verification of v0.9.5 audit ledger; no AI evaluation or API calls."""
import json,sys,math,pathlib
root=pathlib.Path(__file__).resolve().parent
manifest=json.loads((root/'frozen-test-manifest.json').read_text())
ledger_path=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else None
if not ledger_path:
 print('Usage: python verify_audit.py path/to/new-run-ledger.json');sys.exit(2)
ledger=json.loads(ledger_path.read_text())
tests={t['id']:t for t in manifest['tests']}; errors=[]; earned=0.;covered=0.;independent=0
for id,t in tests.items():
 record=ledger.get('tests',{}).get(id)
 if not record:continue
 if record.get('status') in ('blocked','not_verified'):continue
 if record.get('status') not in ('pass','partial','fail'):errors.append(id+': invalid status');continue
 if not record.get('evidence_refs'):errors.append(id+': missing evidence refs');continue
 score=record.get('score')
 if not isinstance(score,(int,float)) or isinstance(score,bool) or not 0<=score<=5:errors.append(id+': invalid score');continue
 if t['grading']['independent_reviewer_required'] and not record.get('independent_review'):
  errors.append(id+': independent review missing; do not count as independently verified');continue
 if record.get('independent_review'):independent+=1
 category=t['category'];n=sum(x['category']==category for x in tests.values());weight=manifest['weights'][category]/n
 covered+=weight;earned+=weight*score/5
 if t['grading']['type']=='deterministic':
  for k,v in t['expected_values'].items():
   observed=record.get('observed_values',{}).get(k)
   if not isinstance(observed,(int,float,str)) or (isinstance(v,(int,float)) and (not isinstance(observed,(int,float)) or not math.isclose(observed,v,rel_tol=1e-9,abs_tol=1e-9))) or (isinstance(v,str) and observed!=v):errors.append(id+': mismatch '+k)
if errors:
 print('INVALID AUDIT: '+'; '.join(errors));sys.exit(1)
print(json.dumps({'validated_weighted_coverage':round(covered,4),'validated_provisional_points':round(earned,4),'validated_tested_performance_percent':round(earned/covered*100,4) if covered else None,'independent_reviews':independent,'note':'Only records with required evidence and independent reviews are included. This verifies ledger structure and deterministic values, not semantic quality.'},indent=2))
