"""Regression and end-to-end checks for the audited product gaps; synthetic records only."""
import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills/client-workspace/scripts'))
from bga_runtime.record_schema import normalize_record, readiness
from bga_runtime.workflow import execute, module
renderer = module('test_renderer_v2', 'skills/consulting-deliverables/scripts/render_report.py')
store = module('test_store_v2', 'skills/client-workspace/scripts/client_records.py')


def record():
    return normalize_record({'client_id': 'synthetic-workflow', 'profile': {'business_name': 'Synthetic Workflow Only',
        'industry': 'Professional services', 'territory': 'Hypothetical area', 'goal': 'Review profit',
        'period': 'monthly', 'currency': 'USD', 'constraints': 'Synthetic test only'},
        'assumptions': [{'assumption': 'Customer price response is unverified'}],
        'metrics': [{'id': 'm1', 'name': 'qualified_inquiries', 'definition': 'Suitable buying inquiries',
                     'unit': 'count', 'baseline': 5, 'actual': 8, 'target': 10, 'source': 'synthetic CRM', 'period': 'monthly'}],
        'recommendations': [{'id': 'r1', 'title': 'Review scope', 'confidence': 'Provisional recommendation',
                             'rationale': 'Synthetic sample only', 'alternatives': 'Different client mix', 'questions': 'Actual hours?'}],
        'meeting': {'objective': 'Choose next test', 'agenda': ['Review data', 'Agree one test']},
        'plan': {'horizon_days': 30, 'phases': ['Baseline', 'Pilot', 'Review']},
        'market_research': [{'name': 'Hypothetical comparable', 'scope': 'Same defined scope', 'price': None,
                             'unit': 'project', 'source': 'synthetic fixture', 'limitations': 'Not actual research'}]})


def model_input(**updates):
    value = {'model': 'profitability', 'client_id': 'synthetic-workflow', 'currency': 'USD', 'period': 'monthly',
             'evidence_status': 'scenario', 'shared_overhead': 1000,
             'items': [{'name': 'A', 'revenue': 3000, 'direct_cost': 1500, 'allocation_weight': 1},
                       {'name': 'B', 'revenue': 2000, 'direct_cost': 1000, 'allocation_weight': 1}]}
    value.update(updates)
    return value


class ReportRegressions(unittest.TestCase):
    def test_six_kinds_have_distinct_bodies(self):
        bodies = [renderer.render(record(), kind=kind).split('\n', 1)[1] for kind in renderer.KINDS]
        self.assertEqual(len(set(bodies)), 6)

    def test_progress_includes_saved_metrics_values_and_sources(self):
        result = renderer.render(record(), kind='progress')
        for value in ['qualified\\_inquiries', 'synthetic CRM', 'Suitable buying inquiries', 'Absolute change', '| 5 | 10 | 8 | 3 | 0.6 |']:
            self.assertIn(value, result)

    def test_assumptions_and_alternatives_preserved_in_both_modes(self):
        for mode in ('owner', 'consultant'):
            for kind in renderer.KINDS:
                with self.subTest(mode=mode, kind=kind):
                    output = renderer.render(record(), mode=mode, kind=kind)
                    self.assertIn('Customer price response is unverified', output)
                    self.assertIn('Different client mix', output)
                    self.assertIn('Synthetic sample only', output)

    def test_financial_report_contains_executed_inputs_outputs_and_limits(self):
        value = execute({'operation': 'calculate', 'record': record(), 'input': model_input(), 'calculation_id': 'calc-1',
                         'limitations': 'Demand and owner labor unverified'})['record']
        for mode in ('owner', 'consultant'):
            output = renderer.render(value, mode=mode, kind='pricing')
            self.assertIn('total\\_operating\\_result', output)
            self.assertIn('1500', output)
            self.assertIn('Demand and owner labor unverified', output)
            self.assertIn('Source references', output)

    def test_zero_baseline_does_not_become_zero_relative_growth(self):
        value = record();value['metrics'][0]['baseline'] = 0
        self.assertIn('Undefined — zero baseline', renderer.render(value, kind='progress'))

    def test_missing_data_stays_unknown(self):
        self.assertIn('Unknown', renderer.render({'profile': {'business_name': 'Synthetic'}}, kind='pricing'))

    def test_local_meeting_and_plan_sections_are_specific(self):
        self.assertIn('Hypothetical comparable', renderer.render(record(), kind='local'))
        self.assertIn('Choose next test', renderer.render(record(), kind='meeting'))
        self.assertIn('30 days', renderer.render(record(), kind='plan'))

    def test_html_injection_remains_plain_text(self):
        value = record();value['profile']['business_name'] = '<script>alert(1)</script>'
        output = renderer.render(value)
        self.assertNotIn('<script>', output)
        self.assertIn('&lt;script&gt;', output)

    def test_action_cost_time_measure_review_and_stop_are_not_dropped(self):
        value = record();value['actions'] = [{'action': 'Synthetic pilot', 'owner': 'Assigned role', 'hours': 3,
            'budget': '100 USD', 'dependencies': 'Approved scope', 'measure': 'Quality measure',
            'review': 'Review after one cycle', 'stop_condition': 'Stop if quality deteriorates'}]
        output = renderer.render(value, kind='plan')
        for text in ['100 USD', 'Approved scope', 'Quality measure', 'Review after one cycle', 'Stop if quality deteriorates']:
            self.assertIn(text, output)

    def test_local_source_dates_are_not_dropped(self):
        value = record();value['market_research'][0].update(reference_date='2026-10-01', access_date='2026-11-09')
        output = renderer.render(value, kind='local')
        self.assertIn('2026-10-01', output)
        self.assertIn('2026-11-09', output)


class SharedRecordTests(unittest.TestCase):
    def test_v1_migration_preserves_history_and_known_data(self):
        original = record();original['schema_version'] = 1;original['version'] = 7
        original['decisions'] = [{'decision': 'Earlier decision', 'reason': 'Evidence'}]
        migrated = normalize_record(original, strict=True, expected_client='synthetic-workflow')
        self.assertEqual(migrated['schema_version'], 2)
        self.assertEqual(migrated['version'], 7)
        self.assertEqual(migrated['decisions'], original['decisions'])
        self.assertEqual(original['schema_version'], 1)

    def test_duplicate_ids_and_nonfinite_values_rejected(self):
        value = record();value['metrics'].append(copy.deepcopy(value['metrics'][0]))
        with self.assertRaises(ValueError): normalize_record(value)
        value = record();value['profile']['number'] = float('nan')
        with self.assertRaises(ValueError): normalize_record(value)

    def test_readiness_does_not_treat_zero_as_missing(self):
        value = record();value['metrics'][0]['actual'] = 0
        gaps = readiness(value)['gaps']
        self.assertFalse(any(x['section'] == 'metrics[0]' and x['field'] == 'actual' for x in gaps))

    def test_recommendations_and_calculations_can_be_saved(self):
        with tempfile.TemporaryDirectory() as root:
            value = execute({'operation': 'calculate', 'record': record(), 'input': model_input(), 'calculation_id': 'c1'})['record']
            saved = execute({'operation': 'save', 'record': value, 'root': root, 'create': True})['record']
            resumed = execute({'operation': 'resume', 'root': root, 'client_id': value['client_id']})['record']
            for key in ('recommendations', 'calculations', 'metrics', 'assumptions', 'market_research', 'plan', 'meeting'):
                self.assertEqual(resumed[key], value[key])
            self.assertEqual(saved['version'], 1)

    def test_two_clients_remain_isolated_across_save_resume_and_update(self):
        with tempfile.TemporaryDirectory() as root:
            first = record()
            second = copy.deepcopy(first)
            second['client_id'] = 'synthetic-second-client'
            second['profile']['business_name'] = 'Second Synthetic Client'
            second['metrics'][0]['actual'] = 3
            saved_first = execute({'operation': 'save', 'root': root, 'record': first, 'create': True})['record']
            saved_second = execute({'operation': 'save', 'root': root, 'record': second, 'create': True})['record']
            self.assertEqual(saved_first['version'], 1)
            self.assertEqual(saved_second['version'], 1)
            with self.assertRaises(ValueError):
                execute({'operation': 'resume', 'root': root, 'client_id': '../synthetic-workflow'})
            with self.assertRaises(FileNotFoundError):
                store.read(root, 'synthetic-workflow-other')
            with self.assertRaises(ValueError):
                store.write(root, 'synthetic-workflow', {'profile': {'business_name': 'Wrong'}},
                            expected_version=2)
            updated = execute({'operation': 'save', 'root': root, 'record': saved_first,
                               'expected_version': 1, 'decision': {'decision': 'Test first client only',
                               'reason': 'Isolation regression'}})['record']
            self.assertEqual(updated['version'], 2)
            reopened_second = execute({'operation': 'resume', 'root': root,
                                      'client_id': 'synthetic-second-client'})['record']
            self.assertEqual(reopened_second['version'], 1)
            self.assertEqual(reopened_second['client_id'], 'synthetic-second-client')
            self.assertEqual(reopened_second['profile']['business_name'], 'Second Synthetic Client')
            self.assertEqual(reopened_second['metrics'][0]['actual'], 3)
            self.assertEqual(reopened_second['decisions'], [])
            reopened_first = execute({'operation': 'resume', 'root': root,
                                     'client_id': 'synthetic-workflow'})['record']
            self.assertEqual(reopened_first['version'], 2)
            self.assertEqual(len(reopened_first['decisions']), 1)
            self.assertEqual(reopened_first['profile']['business_name'], 'Synthetic Workflow Only')

    def test_cannot_recreate_history_as_new_record(self):
        value = record();value['version'] = 7;value['decisions'] = [{'decision': 'Keep', 'reason': 'Known'}]
        with tempfile.TemporaryDirectory() as root, self.assertRaises(ValueError):
            execute({'operation': 'save', 'record': value, 'root': root, 'create': True})


class WorkflowTests(unittest.TestCase):
    def test_intake_asks_only_unknown_core_questions(self):
        result = execute({'operation': 'intake', 'client_id': 'synthetic-workflow', 'answers': {'business_name': 'Synthetic'}})
        self.assertLessEqual(len(result['next_questions']), 5)
        self.assertEqual(result['save_status'].split(';')[0], 'not saved')
        result = execute({'operation': 'intake', 'client_id': 'synthetic-workflow', 'record': record(),
                          'answers': {'challenge': 'Unpaid revisions'}})
        self.assertEqual(result['next_questions'], [])

    def test_identity_currency_period_and_source_guards(self):
        for inputs in [model_input(client_id='other'), model_input(currency='EUR'), model_input(period='annual')]:
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                execute({'operation': 'calculate', 'record': record(), 'input': inputs, 'calculation_id': 'c1'})
        with self.assertRaises(ValueError):
            execute({'operation': 'calculate', 'record': record(), 'input': model_input(), 'calculation_id': 'c1', 'source_refs': ['missing-source']})

    def test_documented_context_exception_is_retained(self):
        result = execute({'operation': 'calculate', 'record': record(), 'input': model_input(period='annual'),
                          'calculation_id': 'c1', 'context_exception': {'period': 'Separate explicitly annual scenario'}})
        self.assertIn('period', result['calculation']['context_exception'])

    def test_duplicate_calculation_id_cannot_overwrite(self):
        result = execute({'operation': 'calculate', 'record': record(), 'input': model_input(), 'calculation_id': 'c1'})
        with self.assertRaises(ValueError):
            execute({'operation': 'calculate', 'record': result['record'], 'input': model_input(), 'calculation_id': 'c1'})

    def test_actual_inputs_require_reviewed_source_links(self):
        value = record()
        with self.assertRaises(ValueError):
            execute({'operation': 'calculate', 'record': value, 'input': model_input(evidence_status='actual'), 'calculation_id': 'a1'})
        value['sources'] = [{'id': 's1', 'review_status': 'needs_review'}]
        with self.assertRaises(ValueError):
            execute({'operation': 'calculate', 'record': value, 'input': model_input(evidence_status='actual'), 'calculation_id': 'a1', 'source_refs': ['s1']})
        value['sources'][0]['review_status'] = 'reviewed'
        result = execute({'operation': 'calculate', 'record': value, 'input': model_input(evidence_status='actual'), 'calculation_id': 'a1', 'source_refs': ['s1']})
        self.assertEqual(result['calculation']['source_refs'], ['s1'])

    def test_import_issues_and_provenance_survive_to_record(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'synthetic.csv';path.write_text('Date,Sales\n2026-01-01,900\n')
            mapping = dict(client_id='synthetic-workflow', currency='USD', period_start='2026-01-01', period_end='2026-01-31',
                           accounting_basis='synthetic', fields={'date': 'Date', 'revenue': 'Sales'}, numeric_fields=['revenue'],
                           date_fields=['date'], required_fields=['revenue'], control_totals={'revenue': 1000})
            result = execute({'operation': 'ingest', 'record': record(), 'path': str(path), 'mapping': mapping})
            self.assertEqual(result['normalized']['review_status'], 'needs_review')
            self.assertEqual(len(result['record']['sources'][0]['sha256']), 64)
            self.assertTrue(result['record']['sources'][0]['issues'])

    def test_full_create_calculate_save_resume_report_update(self):
        with tempfile.TemporaryDirectory() as root:
            draft = execute({'operation': 'intake', 'client_id': 'synthetic-workflow', 'answers': record()['profile']})['record']
            draft['metrics'] = record()['metrics'];draft['recommendations'] = record()['recommendations']
            calculated = execute({'operation': 'calculate', 'record': draft, 'input': model_input(), 'calculation_id': 'c1'})['record']
            saved = execute({'operation': 'save', 'root': root, 'record': calculated, 'create': True})['record']
            resumed = execute({'operation': 'resume', 'root': root, 'client_id': saved['client_id']})['record']
            # End-to-end invariant: client identity, financial calculations, metrics and
            # recommendations must survive the disk round trip before report generation.
            self.assertEqual(resumed['client_id'], calculated['client_id'])
            for section in ('profile', 'metrics', 'recommendations', 'calculations', 'assumptions'):
                self.assertEqual(resumed[section], calculated[section], section)
            self.assertEqual(len(resumed['calculations']), 1)
            self.assertEqual(resumed['calculations'][0]['id'], 'c1')
            # The same resumed record must support every documented report kind.
            for kind in ('assessment', 'pricing', 'local', 'meeting', 'plan', 'progress'):
                rendered = execute({'operation': 'report', 'record': resumed, 'kind': kind})['report_markdown']
                self.assertTrue(rendered.strip(), kind)
                self.assertIn('Synthetic Workflow Only', rendered, kind)
            output = execute({'operation': 'report', 'record': resumed, 'kind': 'progress'})['report_markdown']
            self.assertIn('qualified\\_inquiries', output)
            updated = execute({'operation': 'save', 'root': root, 'record': resumed, 'expected_version': 1,
                               'decision': {'decision': 'Continue bounded test', 'reason': 'Synthetic example only'}})['record']
            self.assertEqual(updated['version'], 2)
            self.assertEqual(len(updated['decisions']), 1)
            with self.assertRaises(ValueError):
                execute({'operation': 'save', 'root': root, 'record': resumed, 'expected_version': 1})

    def test_cli_capabilities_and_validation(self):
        command = [sys.executable, str(ROOT / 'skills/client-workspace/scripts/bga_runtime/workflow.py')]
        result = subprocess.run(command, input=json.dumps({'operation': 'capabilities'}), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(json.loads(result.stdout)['native_remote_tools'])
        result = subprocess.run(command, input=json.dumps({'operation': 'unknown'}), capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
