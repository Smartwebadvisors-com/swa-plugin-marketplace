import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    value = importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
evaluator = load('strict_evaluator', 'skills/advisory-quality-review/scripts/evaluate_reviews.py')
collector = load('response_collector', 'skills/advisory-quality-review/scripts/collect_responses.py')


class EvaluationIntegrityTests(unittest.TestCase):
    def suite(self):
        return {'plugin_version': '0.7.0', 'runs_per_case': 3, 'require_criterion_reviews': True,
                'require_trace': True, 'cases': [{'id': 'synthetic', 'prompt': 'Synthetic plumbing test', 'required_behaviors': ['Check actual scope']}]}

    def review(self):
        return {'case_id': 'synthetic', 'run': 1, 'plugin_version': '0.7.0', 'response': 'Synthetic evaluator fixture, not model evidence',
                'host': 'unit-test fixture', 'tool_availability': 'synthetic', 'reviewer': 'test fixture', 'review_basis': 'synthetic unit test',
                'notes': 'No actual model inference', 'ratings': {x: 2 for x in evaluator.DIMENSIONS}, 'critical_failures': [],
                'criterion_reviews': [{'criterion': 'Check actual scope', 'status': 'met', 'evidence': 'Synthetic unit-test assertion'}],
                'release_id': 'synthetic-release', 'conversation_id': 'synthetic-conversation', 'collected_at': '2026-11-09T00:00:00Z'}

    def test_high_scores_cannot_hide_failed_required_behavior(self):
        review = self.review();review['criterion_reviews'][0]['status'] = 'failed'
        value = evaluator.evaluate(self.suite(), [review])
        self.assertEqual(value['passed_runs_from_reviews'], 0)
        self.assertEqual(value['release_gate'], 'needs_correction')

    def test_missing_criterion_evidence_and_trace_rejected(self):
        for key in ('criterion_reviews', 'release_id', 'conversation_id', 'collected_at'):
            review = self.review();del review[key]
            with self.subTest(missing=key), self.assertRaises(ValueError): evaluator.evaluate(self.suite(), [review])

    def test_empty_real_suite_remains_pending(self):
        value = evaluator.evaluate(self.suite(), [])
        self.assertEqual(value['release_gate'], 'pending')
        self.assertEqual(value['reviewed_runs'], 0)

    def test_response_collector_has_no_fake_fallback(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises((ValueError, subprocess.SubprocessError)):
                collector.collect(self.suite(), [sys.executable, '-c', 'print("not valid JSON")'], Path(root) / 'results.jsonl',
                                  '0.7.0', 'synthetic-release', runs=1)
            self.assertEqual((Path(root) / 'results.jsonl').read_text(), '')

    def test_response_trace_is_collected_but_not_graded(self):
        response = dict(response='Synthetic collector fixture only', actual_plugin_version='0.7.0',
                        actual_release_id='synthetic-release', host='synthetic unit test', tool_availability='none', conversation_id='synthetic')
        command = [sys.executable, '-c', 'import json;print(json.dumps(' + repr(response) + '))']
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'results.jsonl'
            result = collector.collect(self.suite(), command, path, '0.7.0', 'synthetic-release', runs=1)
            self.assertEqual(result['status'], 'responses_collected_not_graded')
            captured = json.loads(path.read_text())
            self.assertEqual(captured['review_status'], 'pending human criterion review')
            self.assertEqual(len(captured['response_sha256']), 64)
            with self.assertRaises(FileExistsError): collector.collect(self.suite(), command, path, '0.7.0', 'synthetic-release', runs=1)


if __name__ == '__main__':
    unittest.main()
