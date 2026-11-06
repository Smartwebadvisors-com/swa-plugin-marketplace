#!/usr/bin/env python3
"""Offline structural and provenance verifier; does not certify semantic quality."""
import argparse,hashlib,json,pathlib,statistics,sys

def verify(manifest_path,ledger_path):
    raw=pathlib.Path(manifest_path).read_bytes(); manifest=json.loads(raw)
    ledger=json.loads(pathlib.Path(ledger_path).read_text())
    expected=hashlib.sha256(raw).hexdigest()
    if ledger.get('manifest_sha256')!=expected: raise ValueError('Frozen manifest SHA-256 mismatch or absent')
    specs={t['id']:t for t in manifest['tests']}; weights=manifest['weights']; catcounts={}
    for t in specs.values():catcounts[t['category']]=catcounts.get(t['category'],0)+1
    contexts=set(); runids=set(); observed={k:[] for k in specs}; errors=[]; independent=0; selfcount=0
    for run in ledger.get('runs',[]):
        rid=run.get('run_id');ctx=run.get('context_id')
        if not rid or rid in runids:errors.append('Missing/duplicate run_id: '+str(rid))
        if not ctx or ctx in contexts:errors.append('Missing/duplicate context_id: '+str(ctx))
        runids.add(rid);contexts.add(ctx);seen=set()
        for t in run.get('tests',[]):
            tid=t.get('test_id');status=t.get('status')
            if tid not in specs or tid in seen:errors.append('Unknown/duplicate test: '+str(tid));continue
            seen.add(tid)
            if status not in ('scored','blocked','not_verified'):errors.append(tid+': invalid status');continue
            for field in ('self_score','independent_score'):
                score=t.get(field)
                if score is not None and (isinstance(score,bool) or not isinstance(score,(int,float)) or not 0<=score<=5):errors.append(tid+': invalid '+field)
            if status!='scored' and (t.get('self_score') is not None or t.get('independent_score') is not None):errors.append(tid+': score for unscored test')
            if t.get('self_score') is not None:selfcount+=1
            if t.get('independent_score') is not None:
                if status!='scored' or t.get('reviewer_type') not in ('human','external_model') or not t.get('reviewer_id') or not t.get('review_receipt') or not t.get('evidence_path'):
                    errors.append(tid+': independent score missing reviewer provenance/evidence')
                else:independent+=1
            observed[tid].append((ctx,t))
    if errors:raise ValueError('; '.join(errors))
    # Manifest weights divided equally among tests in their category. Repetitions do not inflate coverage.
    per_test_weight={tid:weights[spec['category']]/catcounts[spec['category']] for tid,spec in specs.items()}
    selfpoints=0;selfweight=0;indpoints=0;indweight=0;three=[];variability={}
    for tid,entries in observed.items():
        ss=[t['self_score'] for _,t in entries if t.get('self_score') is not None]
        ii=[t['independent_score'] for _,t in entries if t.get('independent_score') is not None and t.get('reviewer_type') in ('human','external_model') and t.get('reviewer_id') and t.get('review_receipt') and t.get('evidence_path')]
        w=per_test_weight[tid]
        if ss:selfweight+=w;selfpoints+=w*statistics.mean(ss)/5
        if ii:indweight+=w;indpoints+=w*statistics.mean(ii)/5
        if len(entries)>=3 and len({c for c,_ in entries})>=3:three.append(tid)
        if len(ss)>=2:variability[tid]={'self_mean':round(statistics.mean(ss),3),'self_min':min(ss),'self_max':max(ss),'self_stdev':round(statistics.stdev(ss),3)}
    return {'audit_id':ledger.get('audit_id'),'manifest_sha256':expected,'contexts':len(contexts),'manifest_tests':len(specs),'three_context_tests':len(three),'self_assessed_test_count':selfcount,'independent_review_records_with_declared_provenance':independent,'self_assessed_weight':round(selfweight,3),'self_assessed_points':round(selfpoints,3),'self_assessed_percent_on_covered_weight':round(100*selfpoints/selfweight,2) if selfweight else None,'independently_reviewed_weight':round(indweight,3),'independently_reviewed_points':round(indpoints,3),'independently_reviewed_percent_on_covered_weight':round(100*indpoints/indweight,2) if indweight else None,'self_score_variability':variability,'caveat':'Provenance fields are structurally checked, not authenticated; no semantic certification.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('ledger');p.add_argument('--manifest',default=str(pathlib.Path(__file__).with_name('frozen-test-manifest.json')));a=p.parse_args()
    try:print(json.dumps(verify(a.manifest,a.ledger),indent=2))
    except (ValueError,KeyError,TypeError,FileNotFoundError,json.JSONDecodeError) as e:print('INVALID:',e,file=sys.stderr);sys.exit(1)
