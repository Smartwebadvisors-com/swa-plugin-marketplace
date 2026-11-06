#!/usr/bin/env python3
"""Offline structural and integrity verifier. No claims of authenticated reviewer identity."""
import argparse,hashlib,json,pathlib,sys,zipfile,statistics,tempfile,math
ROOT=pathlib.Path(__file__).resolve().parent

def digest(b):return hashlib.sha256(b).hexdigest()
def fail(s):raise ValueError(s)
def safe(s):
    if not isinstance(s,str) or not s or '\\' in s or s.startswith('/') or any(p in ('','..','.') for p in s.split('/')):fail('unsafe path '+str(s))
    return s

def verify(z, trusted_manifest_sha256=None, trusted_fixture_sha256=None):
    names=z.namelist()
    if len(names)!=len(set(names)):fail('duplicate archive paths')
    for n in names:safe(n)
    if 'ledger.json' not in names:fail('missing ledger')
    if 'FILE_HASHES.json' not in names:fail('missing file hash inventory')
    hashes=json.loads(z.read('FILE_HASHES.json'))
    if not isinstance(hashes,dict) or not hashes:fail('invalid hash inventory')
    for n,h in hashes.items():
        safe(n)
        if n not in names:fail('missing inventoried file '+n)
        if not isinstance(h,str) or len(h)!=64 or digest(z.read(n))!=h:fail('file hash mismatch '+n)
    for n in names:
        if n!='FILE_HASHES.json' and not n.endswith('/') and n not in hashes:fail('unhashed file '+n)
    manifest_path='references/frozen-test-manifest.json'
    if manifest_path not in names:fail('missing frozen manifest')
    manifest=json.loads(z.read(manifest_path));ledger=json.loads(z.read('ledger.json'))
    if ledger.get('manifest_sha256')!=digest(z.read(manifest_path)):fail('manifest hash mismatch')
    if trusted_manifest_sha256 and digest(z.read(manifest_path))!=trusted_manifest_sha256:fail('trusted manifest mismatch')
    fixture_path='references/fixtures.json'
    if fixture_path not in names:fail('missing fixtures')
    fixtures=json.loads(z.read(fixture_path))
    if ledger.get('fixture_sha256')!=digest(z.read(fixture_path)):fail('fixture hash mismatch')
    if trusted_fixture_sha256 and digest(z.read(fixture_path))!=trusted_fixture_sha256:fail('trusted fixture mismatch')
    tests={t['id']:t for t in manifest['tests']}
    if len(tests)!=len(manifest['tests']):fail('duplicate manifest test')
    if not isinstance(ledger.get('runs'),list) or not ledger['runs']:fail('missing runs')
    run_ids=set();contexts=set(); scores={'self_assessed':{},'deterministic':{},'independently_reviewed':{}};three={}
    for run in ledger['runs']:
        rid=run.get('run_id');ctx=run.get('context_id')
        if not isinstance(rid,str) or not rid or rid in run_ids:fail('missing or duplicate run id')
        if not isinstance(ctx,str) or not ctx or ctx in contexts:fail('missing or duplicate context id')
        run_ids.add(rid);contexts.add(ctx)
        records=run.get('tests')
        if not isinstance(records,list):fail('missing test records')
        seen=set()
        for record in records:
            tid=record.get('test_id')
            if tid not in tests or tid in seen:fail('unknown or duplicate test '+str(tid))
            seen.add(tid);status=record.get('status')
            canonical_prompt=tests[tid].get('prompt')
            if record.get('prompt')!=canonical_prompt:fail('frozen prompt mismatch '+tid)
            if digest(canonical_prompt.encode())!=record.get('prompt_sha256'):fail('prompt hash mismatch '+tid)
            refs=tests[tid].get('fixture_refs',[])
            if record.get('fixture_refs')!=refs:fail('fixture references mismatch '+tid)
            if record.get('fixture_path')!=fixture_path:fail('fixture path mismatch '+tid)
            try: selected={ref:fixtures[ref] for ref in refs}
            except KeyError:fail('unknown fixture reference '+tid)
            selected_digest=digest(json.dumps(selected,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
            if record.get('fixture_sha256')!=selected_digest:fail('fixture content mismatch '+tid)
            if status not in ('scored','blocked','not_verified'):fail('invalid status '+tid)
            if status=='scored':
                for field in ('evidence_path','output_path'):
                    p=safe(record.get(field))
                    if p not in names or not z.read(p):fail('missing '+field+' '+tid)
                out=record['output_path'];ev=record['evidence_path']
                if out not in hashes or ev not in hashes:fail('unhashed test evidence '+tid)
                if not isinstance(record.get('prompt_sha256'),str) or len(record['prompt_sha256'])!=64:fail('missing prompt hash '+tid)
                if digest(record.get('prompt','').encode())!=record['prompt_sha256']:fail('prompt hash mismatch '+tid)
                for field,tier in [('self_score','self_assessed'),('deterministic_score','deterministic'),('independent_score','independently_reviewed')]:
                    val=record.get(field)
                    if val is None:continue
                    if type(val) not in (float,int) or not math.isfinite(val) or not 0<=val<=5:fail('invalid score '+tid)
                    if field=='independent_score':
                        if record.get('reviewer_type') not in ('human','external_model') or not record.get('reviewer_id'):fail('missing reviewer identity '+tid)
                        receipt=safe(record.get('review_receipt'))
                        if receipt not in names or receipt not in hashes:fail('unverifiable reviewer receipt '+tid)
                        rv=json.loads(z.read(receipt))
                        if rv.get('test_id')!=tid or rv.get('reviewer_id')!=record['reviewer_id'] or rv.get('reviewer_type')!=record['reviewer_type'] or rv.get('score')!=val or rv.get('output_sha256')!=digest(z.read(out)):fail('review receipt mismatch '+tid)
                    scores[tier].setdefault(tid,[]).append(val)
                if all(record.get(k) is None for k in ('self_score','deterministic_score','independent_score')):fail('unscored test marked scored '+tid)
                three.setdefault(tid,set()).add(ctx)
            else:
                if any(record.get(k) is not None for k in ('self_score','deterministic_score','independent_score')):fail('blocked record has score '+tid)
        if seen!=set(tests):fail('missing test records '+','.join(sorted(set(tests)-seen)))
    counts={c:sum(t['category']==c for t in tests.values()) for c in manifest['weights']}
    result={}
    for tier,vals in scores.items():
        coverage=earned=0.
        for tid,ls in vals.items():
            category=tests[tid]['category'];w=manifest['weights'][category]/counts[category]
            coverage+=w;earned+=w*statistics.mean(ls)/5
        result[tier]={'coverage_weight':round(coverage,2),'earned_points':round(earned,2),'percent_on_covered':round(100*earned/coverage,2) if coverage else None}
    return {'valid':True,'tests':len(tests),'contexts':len(contexts),'three_context_tests':sum(len(s)>=3 for s in three.values()),'scores':result,'trust_anchor': 'external_manifest_and_fixture' if trusted_manifest_sha256 and trusted_fixture_sha256 else 'unanchored', 'limitations':'Without independently supplied trusted digests, coordinated changes to manifest, fixtures and local hashes can evade detection. Reviewer identity, isolated sessions and semantic correctness are not authenticated.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('audit');p.add_argument('--trusted-manifest-sha256');p.add_argument('--trusted-fixture-sha256');a=p.parse_args()
    try:
        path=pathlib.Path(a.audit)
        if path.is_dir():
            with tempfile.TemporaryFile() as f:
                with zipfile.ZipFile(f,'w') as z:
                    for q in path.rglob('*'):
                        if q.is_file():z.write(q,q.relative_to(path).as_posix())
                f.seek(0)
                with zipfile.ZipFile(f) as z:result=verify(z,a.trusted_manifest_sha256,a.trusted_fixture_sha256)
        else:
            with zipfile.ZipFile(path) as z:result=verify(z,a.trusted_manifest_sha256,a.trusted_fixture_sha256)
        print(json.dumps(result,indent=2));return 0
    except (ValueError,KeyError,TypeError,json.JSONDecodeError,zipfile.BadZipFile,OSError) as e:
        print(json.dumps({'valid':False,'error':str(e)},indent=2));return 1
if __name__=='__main__':sys.exit(main())
