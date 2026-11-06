#!/usr/bin/env python3
"""Optional external model evaluator; stdlib only. Requires OPENAI_API_KEY.
No network calls occur unless --execute is passed. Never use client secrets in fixtures.
"""
import argparse,datetime,hashlib,json,os,pathlib,sys,urllib.request,urllib.error,uuid,statistics

def canonical(obj):return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def digest(obj):return hashlib.sha256(canonical(obj)).hexdigest()
def api(model,messages,timeout):
    key=os.environ.get('OPENAI_API_KEY')
    if not key:raise RuntimeError('OPENAI_API_KEY missing; no execution attempted')
    body=json.dumps({'model':model,'messages':messages,'temperature':0}).encode()
    req=urllib.request.Request('https://api.openai.com/v1/chat/completions',body,{'Authorization':'Bearer '+key,'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=timeout) as resp:data=json.load(resp)
    return {'content':data['choices'][0]['message']['content'],'model':data.get('model',model),'id':data.get('id'),'usage':data.get('usage',{})}

def valid_generation(rec):
    gen=rec.get('generator')
    return isinstance(gen,dict) and isinstance(gen.get('content'),str) and bool(gen['content'].strip()) and isinstance(gen.get('id'),str) and bool(gen['id'].strip())

def valid_review(rec):
    if rec.get('status')!='reviewed' or not valid_generation(rec):return False
    reviewer=rec.get('reviewer');grade=rec.get('review')
    if not isinstance(reviewer,dict) or not isinstance(reviewer.get('id'),str) or not reviewer['id'].strip():return False
    if not isinstance(grade,dict) or type(grade.get('score'))!=int or not 0<=grade['score']<=5:return False
    if type(rec.get('score'))!=int or rec['score']!=grade['score']:return False
    if not isinstance(grade.get('rationale'),str) or not grade['rationale'].strip():return False
    if not isinstance(grade.get('issues'),list):return False
    return True

def build_summary(ledger,out,tests):
    """Reconcile exact run identities and stage evidence; AI reviews do not prove operations."""
    planned_ids=[t['id'] for t in tests]
    entries=ledger.get('records',[])
    by_test={tid:{} for tid in planned_ids}
    duplicate_tests=set();anomalies=[]
    generated=reviewed=failed=parse_errors=0
    for e in entries:
        tid=e.get('test_id');run=e.get('run')
        if tid not in by_test or type(run)!=int or run not in (1,2,3):
            anomalies.append({'type':'unexpected_test_or_run','test_id':tid,'run':run});failed+=1;continue
        if run in by_test[tid]:
            duplicate_tests.add(tid)
            anomalies.append({'type':'duplicate_run','test_id':tid,'run':run});failed+=1;continue
        try:
            rel=e.get('path')
            if not isinstance(rel,str) or not rel:raise ValueError('missing record path')
            path=out/rel
            if not path.resolve().is_relative_to(out.resolve()):raise ValueError('record path escapes output directory')
            raw=path.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=e.get('sha256'):raise ValueError('record hash mismatch')
            rec=json.loads(raw.decode('utf-8'))
            if rec.get('test_id')!=tid or rec.get('run')!=run:raise ValueError('record identity mismatch')
        except (OSError,ValueError,UnicodeError,TypeError) as ex:
            anomalies.append({'type':'unreadable_or_invalid_record','test_id':tid,'run':run,'error':str(ex)})
            by_test[tid][run]={'status':'invalid'};failed+=1;continue
        by_test[tid][run]=rec
        if valid_generation(rec):generated+=1
        if rec.get('status')=='review_parse_error':parse_errors+=1
        if valid_review(rec):reviewed+=1
        else:
            failed+=1
            if rec.get('status')=='reviewed':anomalies.append({'type':'invalid_review_evidence','test_id':tid,'run':run})
    per_test={};coverage=0
    for tid in planned_ids:
        records=by_test[tid];valid=[];contexts=[]
        for run in range(1,4):
            r=records.get(run)
            if isinstance(r,dict) and valid_review(r):
                valid.append((run,r['score']))
                ctx=r.get('context_id')
                contexts.append(ctx.strip() if isinstance(ctx,str) else '')
        distinct=len(contexts)==3 and all(contexts) and len(set(contexts))==3
        if len(valid)==3 and distinct and tid not in duplicate_tests:coverage+=1
        elif len(valid)==3 and not distinct:anomalies.append({'type':'duplicate_or_missing_context','test_id':tid})
        scores=[score for _,score in valid]
        per_test[tid]={'scores':scores,'reviewed_runs':[run for run,_ in valid],
            'missing_reviewed_runs':[run for run in range(1,4) if run not in [x[0] for x in valid]],
            'distinct_contexts':distinct,'mean':statistics.mean(scores) if scores else None,
            'range':max(scores)-min(scores) if scores else None,'operational_status':'not_verified'}
    return {'planned_records':3*len(tests),'attempted_records':len(entries),
        'successful_generations':generated,'reviewed_records':reviewed,
        'failed_or_unreviewed_records':failed,'review_parse_errors':parse_errors,
        'three_run_coverage':coverage,'total_tests':len(tests),'per_test':per_test,
        'anomalies':anomalies,'review_scope':'isolated_model_outputs_not_live_plugin',
        'operational_integration_verified':False,
        'caveat':'Model review is not human certification or proof of live integrations. Three-run coverage requires distinct recorded context IDs; IDs are not authenticated session proof.'}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--manifest',required=True);ap.add_argument('--fixtures',required=True);ap.add_argument('--out',required=True);ap.add_argument('--generator-model',default='gpt-4.1-mini');ap.add_argument('--reviewer-model',default='gpt-4.1');ap.add_argument('--execute',action='store_true');ap.add_argument('--limit',type=int,default=0);ap.add_argument('--timeout',type=int,default=90)
    a=ap.parse_args();m=json.loads(pathlib.Path(a.manifest).read_text(encoding='utf-8'));f=json.loads(pathlib.Path(a.fixtures).read_text(encoding='utf-8'));tests=m['tests'][:a.limit or None]
    if not a.execute:
        print(json.dumps({'status':'DRY_RUN','tests':len(tests),'planned_generations':3*len(tests),'planned_reviews':3*len(tests),'generator_model':a.generator_model,'reviewer_model':a.reviewer_model,'manifest_sha256':hashlib.sha256(pathlib.Path(a.manifest).read_bytes()).hexdigest(),'fixtures_sha256':hashlib.sha256(pathlib.Path(a.fixtures).read_bytes()).hexdigest()},indent=2));return
    if a.generator_model==a.reviewer_model:raise SystemExit('Reviewer model must differ from generator model')
    if not os.environ.get('OPENAI_API_KEY'):raise SystemExit('Set OPENAI_API_KEY locally; never add it to the plugin ZIP')
    out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True);(out/'records').mkdir(exist_ok=True)
    ledger={'version':'0.9.14','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'manifest_sha256':hashlib.sha256(pathlib.Path(a.manifest).read_bytes()).hexdigest(),'fixtures_sha256':hashlib.sha256(pathlib.Path(a.fixtures).read_bytes()).hexdigest(),'generator_model_requested':a.generator_model,'reviewer_model_requested':a.reviewer_model,'records':[]}
    for run in range(1,4):
      context_id=str(uuid.uuid4())
      for t in tests:
        tid=t['id']; refs=t.get('fixture_refs',[]);fixture={k:f.get(k) for k in refs} if isinstance(f,dict) else f
        rec={'run':run,'context_id':context_id,'test_id':tid,'operational_status':'not_verified','tool_receipts':[],'prompt_sha256':digest(t['prompt']),'fixture_sha256':digest(fixture),'status':'blocked','review_type':'not_verified'}
        try:
          prompt='TEST FIXTURES (synthetic): '+json.dumps(fixture,ensure_ascii=False)+'\nTASK: '+t['prompt']
          gen=api(a.generator_model,[{'role':'system','content':'You are Marketing Powerhouse. Respond to the task only. Do not invent access to tools or external accounts.'},{'role':'user','content':prompt}],a.timeout)
          # Preserve successful generation evidence before review, even if review raises.
          rec['generator']=gen
          # Review in separate stateless API call; reviewer does not see any self-grade.
          instruction='You are an independent quality reviewer. Evaluate ONLY the supplied output against the test prompt, fixture and acceptance criteria. Return strictly JSON with integer score 0-5, concise rationale, and issues array. A missing required tool/asset must not be represented as verified. Do not trust claims of external access without evidence.'
          payload={'prompt':t['prompt'],'acceptance':t.get('acceptance'),'fixtures':fixture,'output':gen['content']}
          review=api(a.reviewer_model,[{'role':'system','content':instruction},{'role':'user','content':json.dumps(payload,ensure_ascii=False)}],a.timeout)
          try:
            raw=review['content'].strip();raw=raw.removeprefix('```json').removeprefix('```').removesuffix('```').strip();grade=json.loads(raw);score=grade['score'];assert type(score)==int and 0<=score<=5
            rec.update(status='reviewed',review_type='external_model_reviewed',score=score,review=grade)
          except Exception as e:rec.update(status='review_parse_error',review_type='not_verified',review_parse_error=str(e))
          rec.update(reviewer={'model':review['model'],'id':review['id'],'usage':review['usage']},review_raw=review['content'])
        except Exception as e:rec['error']=str(e)
        fn=out/'records'/f'run{run}_{tid}.json';fn.write_text(json.dumps(rec,indent=2,ensure_ascii=False),encoding='utf-8');ledger['records'].append({'path':str(fn.relative_to(out)),'sha256':hashlib.sha256(fn.read_bytes()).hexdigest(),'test_id':tid,'run':run,'status':rec['status']})
        (out/'ledger.json').write_text(json.dumps(ledger,indent=2),encoding='utf-8')
    report=build_summary(ledger,out,tests)
    (out/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
