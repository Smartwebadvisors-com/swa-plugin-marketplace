#!/usr/bin/env python3
"""17 deterministic, offline regression checks; no network or API credentials required."""
import importlib.util,tempfile,pathlib,json,hashlib,unittest,unittest.mock,sys
spec=importlib.util.spec_from_file_location('runner',pathlib.Path(__file__).with_name('run_external_eval.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def rec(run,ctx,status='reviewed'):
    d={'test_id':'X','run':run,'context_id':ctx,'status':status}
    if status=='reviewed':
        d.update(score=5,generator={'content':'synthetic answer','id':'gen-'+str(run)},
            reviewer={'id':'review-'+str(run)},review={'score':5,'rationale':'meets acceptance','issues':[]})
    return d
def summary(records,alter=None):
    with tempfile.TemporaryDirectory() as td:
        out=pathlib.Path(td);(out/'records').mkdir();ledger={'records':[]}
        for i,d in enumerate(records):
            p=out/'records'/f'{i}.json';raw=json.dumps(d).encode();p.write_bytes(raw)
            entry={'path':f'records/{i}.json','sha256':hashlib.sha256(raw).hexdigest(),'test_id':d['test_id'],'run':d['run'],'status':d['status']}
            ledger['records'].append(entry)
        if alter:alter(ledger,out)
        return m.build_summary(ledger,out,[{'id':'X'}])
class OfflineChecks(unittest.TestCase):
    def setUp(self):self.good=[rec(1,'a'),rec(2,'b'),rec(3,'c')]
    def test_01_normal(self):self.assertEqual(summary(self.good)['three_run_coverage'],1)
    def test_02_duplicate_context(self):self.assertEqual(summary([rec(1,'a'),rec(2,'a'),rec(3,'a')])['three_run_coverage'],0)
    def test_03_duplicate_run(self):self.assertEqual(summary(self.good+[rec(1,'d')])['three_run_coverage'],0)
    def test_04_failed_generations(self):self.assertEqual(summary([rec(i,str(i),'blocked') for i in (1,2,3)])['successful_generations'],0)
    def test_05_review_parse_error(self):
        r=self.good.copy();r[1]=rec(2,'b','review_parse_error');self.assertEqual(summary(r)['reviewed_records'],2)
    def test_06_missing_record(self):
        self.assertEqual(summary(self.good,lambda l,o:l['records'][0].update(path='missing.json'))['three_run_coverage'],0)
    def test_07_bad_hash(self):self.assertEqual(summary(self.good,lambda l,o:l['records'][0].update(sha256='bad'))['three_run_coverage'],0)
    def test_08_invalid_score(self):
        r=self.good.copy();r[1]=dict(r[1],score=6);self.assertEqual(summary(r)['reviewed_records'],2)
    def test_09_absent_context(self):self.assertEqual(summary([rec(1,'a'),rec(2,None),rec(3,'c')])['three_run_coverage'],0)
    def test_10_missing_run(self):self.assertEqual(summary(self.good[:2])['three_run_coverage'],0)
    def test_11_incomplete_reviews(self):
        r=[dict(x,review={}) for x in self.good];self.assertEqual(summary(r)['reviewed_records'],0)
    def test_12_missing_generator(self):
        r=[{k:v for k,v in x.items() if k!='generator'} for x in self.good];self.assertEqual(summary(r)['reviewed_records'],0)
    def test_13_empty_generation(self):
        r=[dict(x,generator={'content':'','id':'gen'}) for x in self.good];v=summary(r);self.assertEqual((v['successful_generations'],v['reviewed_records']), (0,0))
    def test_14_whitespace_context(self):self.assertEqual(summary([rec(1,' '),rec(2,'  '),rec(3,'   ')])['three_run_coverage'],0)
    def test_15_reviewer_error_preserves_generation(self):
        with tempfile.TemporaryDirectory() as td:
            out=pathlib.Path(td);manifest=out/'manifest.json';fixtures=out/'fixtures.json'
            manifest.write_text(json.dumps({'tests':[{'id':'X','prompt':'synthetic prompt'}]}));fixtures.write_text('{}')
            def fake_api(model,messages,timeout):
                if model=='gpt-4.1':raise RuntimeError('synthetic reviewer outage')
                return {'content':'generated text','model':model,'id':'generation-1','usage':{}}
            argv=['run_external_eval.py','--manifest',str(manifest),'--fixtures',str(fixtures),'--out',str(out/'result'),'--execute']
            with unittest.mock.patch.object(sys,'argv',argv),unittest.mock.patch.dict(m.os.environ,{'OPENAI_API_KEY':'synthetic-not-real'}),unittest.mock.patch.object(m,'api',side_effect=fake_api):m.main()
            report=json.loads((out/'result/summary.json').read_text())
            self.assertEqual((report['successful_generations'],report['reviewed_records'],report['three_run_coverage']),(3,0,0))
    def test_16_inconsistent_review_score(self):
        r=[dict(x,score=4) for x in self.good];self.assertEqual(summary(r)['reviewed_records'],0)
    def test_17_blank_generation_id(self):
        r=[dict(x,generator={'content':'text','id':' '}) for x in self.good];self.assertEqual(summary(r)['successful_generations'],0)
if __name__=='__main__':unittest.main(verbosity=2)
