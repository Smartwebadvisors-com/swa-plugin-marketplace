"""Deterministic regression tests. No model-response or real-client outcome claims."""
import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


models = load('models', 'skills/financial-modeling/scripts/models.py')
normalizer = load('normalizer', 'skills/financial-record-intake/scripts/normalize_records.py')
records = load('records', 'skills/client-workspace/scripts/client_records.py')
reports = load('reports', 'skills/consulting-deliverables/scripts/render_report.py')
reviews = load('reviews', 'skills/advisory-quality-review/scripts/evaluate_reviews.py')
legacy = load('legacy', 'skills/pricing-profitability/scripts/unit_economics.py')


def model(name, **kwargs):
    return models.calculate(dict(model=name, client_id='synthetic-test', currency='USD', period='test-period', **kwargs))['results']


class FinancialModels(unittest.TestCase):
    def test_unit_weighted_mix(self):
        result = model('mixed_break_even', fixed_costs=4000, mix_basis='units', products=[
            dict(name='A', price=100, variable_cost=60, weight=.6), dict(name='B', price=50, variable_cost=20, weight=.4)])
        self.assertEqual(result['weighted_price'], 80)
        self.assertEqual(result['weighted_contribution_per_unit'], 36)
        self.assertEqual(result['weighted_contribution_margin'], Decimal('.45'))
        self.assertAlmostEqual(result['break_even_revenue'] * Decimal('.45'), Decimal(4000))

    def test_revenue_weighted_mix(self):
        result = model('mixed_break_even', fixed_costs=4000, mix_basis='revenue', products=[
            dict(name='A', price=100, variable_cost=60, weight=.6), dict(name='B', price=50, variable_cost=20, weight=.4)])
        self.assertEqual(result['weighted_contribution_margin'], Decimal('.48'))
        self.assertIsNone(result['theoretical_break_even_units'])

    def test_nonpositive_mix(self):
        for cost in (100, 120):
            with self.subTest(cost=cost):
                result = model('mixed_break_even', fixed_costs=10, mix_basis='units', products=[dict(name='A', price=100, variable_cost=cost, weight=1)])
                self.assertIsNone(result['break_even_revenue'])

    def test_mix_validation(self):
        for weight, price in [(0, 100), (.5, 100), (1, 0), ('NaN', 100), (True, 100)]:
            with self.subTest(weight=weight, price=price), self.assertRaises(ValueError):
                model('mixed_break_even', fixed_costs=1, mix_basis='units', products=[dict(name='A', price=price, variable_cost=10, weight=weight)])

    def test_allocation_and_unknown_cash(self):
        result = model('profitability', shared_overhead=1000, items=[
            dict(name='A', revenue=3000, direct_cost=1500, allocation_weight=1),
            dict(name='B', revenue=2000, direct_cost=1000, allocation_weight=1, cash_received=100)])
        self.assertEqual(result['total_operating_result'], 1500)
        self.assertEqual(result['total_allocated_overhead'], 1000)
        self.assertIsNone(result['items'][0]['cash_received'])
        self.assertEqual(result['items'][1]['cash_received'], 100)

    def test_zero_revenue_is_not_zero_margin(self):
        result = model('profitability', shared_overhead=0, items=[dict(name='A', revenue=0, direct_cost=10, allocation_weight=1)])
        self.assertIsNone(result['items'][0]['contribution_margin'])
        self.assertEqual(result['total_operating_result'], -10)

    def test_allocation_reconciles_nonterminating_weights(self):
        result = model('profitability', shared_overhead=100, items=[dict(name=str(i), revenue=100, direct_cost=10, allocation_weight=1) for i in range(3)])
        self.assertEqual(result['total_allocated_overhead'], 100)
        self.assertEqual(result['total_operating_result'], 170)

    def test_invalid_allocations(self):
        with self.assertRaises(ValueError):
            model('profitability', shared_overhead=100, items=[dict(name='A', revenue=10, direct_cost=1, allocation_weight=0)])

    def capacity(self, **updates):
        values = dict(staff_count=2, paid_hours_per_person=2080, leave_hours_per_person=160,
                      nonbillable_hours_per_person=480, billable_utilization=.75,
                      labor_cost=160000, overhead=40000, target_operating_profit=20000, required_billable_hours=2000)
        values.update(updates)
        return model('billable_capacity', **values)

    def test_realistic_capacity(self):
        result = self.capacity()
        self.assertEqual(result['available_productive_hours'], 2880)
        self.assertEqual(result['expected_billable_hours'], 2160)
        self.assertAlmostEqual(result['cost_recovery_per_billable_hour'] * 2160, Decimal(200000))
        self.assertFalse(result['capacity_exceeded'])

    def test_capacity_zero_and_invalid(self):
        result = self.capacity(billable_utilization=0)
        self.assertIsNone(result['cost_recovery_per_billable_hour'])
        self.assertTrue(result['capacity_exceeded'])
        for updates in [dict(billable_utilization=1.1), dict(leave_hours_per_person=2000), dict(staff_count=0)]:
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                self.capacity(**updates)

    def test_price_volume_capacity(self):
        result = model('sensitivity', fixed_costs=2000, capacity_units=95, scenarios=[
            dict(name='Current', price=100, units=100, variable_cost=60),
            dict(name='Proposed', price=110, units=90, variable_cost=60, fee_rate=.03)])
        self.assertEqual(result['scenarios'][0]['operating_result'], 2000)
        self.assertEqual(result['scenarios'][1]['operating_result'], Decimal('2203.00'))
        self.assertTrue(result['scenarios'][0]['capacity_exceeded'])
        self.assertFalse(result['scenarios'][1]['capacity_exceeded'])

    def test_cash_boundaries_and_categories(self):
        result = model('cash_13_week', start_date='2026-01-05', opening_cash=1000, minimum_cash=500, events=[
            dict(id='a', date='2026-01-05', direction='in', category='operating', amount=3000),
            dict(id='b', date='2026-01-11', direction='out', category='operating', amount=2000),
            dict(id='c', date='2026-04-05', direction='out', category='financing', amount=500),
            dict(id='d', date='2026-04-06', direction='out', category='owner', amount=999)])
        self.assertEqual(len(result['weeks']), 13)
        self.assertEqual(len(result['daily_closing_balances']), 91)
        self.assertEqual(result['weeks'][0]['closing_cash'], 2000)
        self.assertEqual(result['weeks'][12]['closing_cash'], 1500)
        self.assertEqual(result['weeks'][12]['categories']['financing'], -500)
        self.assertEqual(result['outside_horizon'][0]['id'], 'd')

    def test_intraweek_cash_shortfall(self):
        result = model('cash_13_week', start_date='2026-01-05', opening_cash=100, minimum_cash=50, events=[
            dict(id='a', date='2026-01-05', direction='out', category='operating', amount=200),
            dict(id='b', date='2026-01-06', direction='in', category='operating', amount=300)])
        self.assertEqual(result['first_negative_day'], '2026-01-05')
        self.assertIsNone(result['first_negative_week'])
        self.assertEqual(result['minimum_daily_balance_including_opening'], -100)

    def test_cash_bad_ids_dates_and_negative_amounts(self):
        event = dict(id='a', date='2026-01-05', direction='in', category='operating', amount=10)
        for events in [[event, event], [{**event, 'date': '01/05/26'}], [{**event, 'amount': -1}], [{**event, 'category': 'unknown'}]]:
            with self.subTest(events=events), self.assertRaises(ValueError):
                model('cash_13_week', start_date='2026-01-05', opening_cash=0, events=events)

    def test_context_and_nonnumeric_inputs(self):
        for value in [None, [], {}, {'model': 'other'}]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                models.calculate(value)
        for value in [True, 'Infinity', 'NaN', -1, None]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                model('sensitivity', fixed_costs=value, scenarios=[dict(name='a', price=1, variable_cost=0, units=1)])


class LegacyPricing(unittest.TestCase):
    def test_known_results(self):
        r = legacy.calculate(dict(price=20, fixed_dollar_variable_cost=12, units=300, period_fixed_costs=2000))
        self.assertEqual(r['operating_result'], '400')
        self.assertEqual(r['whole_units_to_break_even'], 250)
        r = legacy.calculate(dict(price=20, fixed_dollar_variable_cost=12, period_fixed_costs=2001))
        self.assertEqual(r['whole_units_to_break_even'], 251)

    def test_target_rounding_property(self):
        for cost in (1, 20, 60, 113.37):
            for fee in (0, .03, .1):
                for margin in (0, .25, .4, .6):
                    with self.subTest(cost=cost, fee=fee, margin=margin):
                        r = legacy.calculate(dict(mode='target_price', fixed_dollar_variable_cost=cost, fee_rate=fee, target_contribution_margin=margin))
                        price = Decimal(r['minimum_price_rounded_up'])
                        self.assertGreaterEqual(price * (1 - Decimal(str(fee))) - Decimal(str(cost)), price * Decimal(str(margin)))

    def test_zero_contribution_and_errors(self):
        r = legacy.calculate(dict(price=10, fixed_dollar_variable_cost=10, period_fixed_costs=1))
        self.assertIsNone(r['break_even_units'])
        for bad in [[], {}, dict(price=True, fixed_dollar_variable_cost=1), dict(price=10, fixed_dollar_variable_cost=1, fee_rate=1)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                legacy.calculate(bad)


class RecordIntake(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.mapping = dict(client_id='test', currency='USD', period_start='2026-01-01', period_end='2026-01-31',
                            accounting_basis='owner-confirmed accrual', fields={'date': 'Date', 'revenue': 'Sales'},
                            numeric_fields=['revenue'], date_fields=['date'], required_fields=['date', 'revenue'], control_totals={'revenue': '1000'})

    def tearDown(self):
        self.tmp.cleanup()

    def run_csv(self, body, mapping=None):
        f = self.root / 'input.csv'
        f.write_text(body)
        return normalizer.normalize(f, mapping or self.mapping)

    def test_ready_provenance(self):
        result = self.run_csv('Date,Sales\n2026-01-01,600\n2026-01-02,400\n')
        self.assertEqual(result['review_status'], 'ready_for_review')
        self.assertEqual(result['totals']['revenue'], '1000')
        self.assertEqual(result['records'][0]['source_cells']['revenue'], 'B2')
        self.assertEqual(len(result['source']['sha256']), 64)

    def test_missing_bad_date_total_and_duplicates(self):
        for body in ['Date,Sales\n2026-01-01,\n', 'Date,Sales\n01/01/26,1000\n',
                     'Date,Sales\n2026-02-01,1000\n', 'Date,Sales\n2026-01-01,900\n',
                     'Date,Sales\n2026-01-01,500\n2026-01-01,500\n', 'Date,Sales\n2026-01-01,=SUM(1)\n']:
            with self.subTest(body=body):
                self.assertEqual(self.run_csv(body)['review_status'], 'needs_review')

    def test_numeric_formats(self):
        self.assertEqual(normalizer.numeric('(1,234.50)'), Decimal('-1234.50'))
        for value in ['12,34', 'NaN', '$100', '10%', True, '1,23,456']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalizer.numeric(value)

    def test_missing_duplicate_headers_and_mapping(self):
        for body in ['Date,Wrong\n2026-01-01,1000\n', 'Date,Sales,Sales\n2026-01-01,500,500\n']:
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.run_csv(body)
        for change in [dict(header_row=True), dict(period_end='2025-01-01'), dict(currency=''), dict(required_fields=['not-mapped'])]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.run_csv('Date,Sales\n2026-01-01,1000\n', {**self.mapping, **change})

    def test_xlsx_formulas_flagged(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest('Optional XLSX dependency unavailable')
        book = openpyxl.Workbook()
        sheet = book.active
        sheet.title = 'Sales'
        sheet.append(['Date', 'Sales'])
        sheet.append([date(2026, 1, 1), 1000])
        f = self.root / 'data.xlsx'
        book.save(f)
        mapping = {**self.mapping, 'sheet': 'Sales'}
        self.assertEqual(normalizer.normalize(f, mapping)['review_status'], 'ready_for_review')
        sheet['B2'] = '=1000'
        book.save(f)
        self.assertEqual(normalizer.normalize(f, mapping)['review_status'], 'needs_review')
        with self.assertRaises(ValueError):
            normalizer.normalize(f, self.mapping)


class ClientRecords(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def create(self, key='client-a'):
        return records.write(self.root, key, {'profile': {'business_name': key}}, create=True)

    def test_create_update_history_and_isolation(self):
        self.create()
        self.create('client-b')
        updated = records.write(self.root, 'client-a', {'profile': {'goal': 'Improve contribution'}, 'decision': {'decision': 'Test scope control', 'reason': 'Unpaid revisions'}}, expected_version=1)
        self.assertEqual(updated['version'], 2)
        self.assertEqual(updated['profile']['business_name'], 'client-a')
        self.assertEqual(len(updated['decisions']), 1)
        self.assertNotIn('goal', records.read(self.root, 'client-b')['profile'])
        self.assertEqual(records.read(self.root, 'client-a'), updated)

    def test_conflict_cannot_erase_history(self):
        self.create()
        records.write(self.root, 'client-a', {'decision': {'decision': 'Test', 'reason': 'Evidence'}}, expected_version=1)
        with self.assertRaises(ValueError):
            records.write(self.root, 'client-a', {'profile': {'goal': 'Stale'}}, expected_version=1)
        self.assertEqual(len(records.read(self.root, 'client-a')['decisions']), 1)
        self.assertEqual(records.read(self.root, 'client-a')['version'], 2)
        self.assertFalse((self.root / 'client-a.lock').exists())

    def test_immutable_identity_and_invalid_schema(self):
        self.create()
        for patch in [{'client_id': 'other'}, {'decisions': []}, {'profile': {'mode': 'invalid'}}, {'actions': 'bad'}, {'profile': {'business_name': ''}}]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                records.write(self.root, 'client-a', patch, expected_version=1)
        for version in [True, None, 0, '1']:
            with self.subTest(version=version), self.assertRaises(ValueError):
                records.write(self.root, 'client-a', {}, expected_version=version)

    def test_duplicate_create_path_and_lock_guards(self):
        self.create()
        with self.assertRaises(ValueError):
            self.create()
        for key in ['../other', 'a/b', '', 'UPPER', 'a--b']:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.create(key)
        (self.root / 'client-a.lock').write_text('synthetic active lock')
        with self.assertRaises(ValueError):
            records.write(self.root, 'client-a', {}, expected_version=1)
        self.assertTrue((self.root / 'client-a.lock').exists())

    def test_symlink_and_package_roots_rejected(self):
        self.create()
        (self.root / 'symlink-client.json').symlink_to(self.root / 'client-a.json')
        with self.assertRaises(ValueError):
            records.read(self.root, 'symlink-client')
        package = self.root / 'plugin'
        package.mkdir()
        (package / 'plugin.json').write_text('{}')
        with self.assertRaises(ValueError):
            records.write(package / 'records', 'new-client', {'profile': {'business_name': 'x'}}, create=True)

    def test_cli_round_trip(self):
        command = [sys.executable, str(ROOT / 'skills/client-workspace/scripts/client_records.py'), str(self.root)]
        created = subprocess.run(command + ['create', 'cli-client'], input=json.dumps({'profile': {'business_name': 'Synthetic CLI'}}), capture_output=True, text=True)
        self.assertEqual(created.returncode, 0, created.stderr)
        read = subprocess.run(command + ['read', 'cli-client'], capture_output=True, text=True)
        self.assertEqual(json.loads(read.stdout)['profile']['business_name'], 'Synthetic CLI')


class DeliverablesAndEvaluation(unittest.TestCase):
    def test_both_modes_and_all_formats(self):
        record = {'client_id': 'synthetic', 'version': 1, 'profile': {'business_name': 'Test', 'goal': 'Improve profit', 'currency': 'USD'},
                  'recommendations': [{'title': 'Test scope', 'confidence': 'Provisional recommendation', 'rationale': 'Small sample', 'questions': 'Actual project hours?'}]}
        for kind in reports.KINDS:
            for mode in ('owner', 'consultant'):
                with self.subTest(kind=kind, mode=mode):
                    output = reports.render(record, mode, kind)
                    self.assertIn('Provisional recommendation', output)
                    self.assertIn('Small sample', output)
                    self.assertIn('Unknown', output)
                    self.assertEqual('Diagnostic questions' in output, mode == 'consultant')

    def test_untrusted_markup_and_invalid_inputs(self):
        result = reports.render({'profile': {'business_name': '<script>alert(1)</script>'}})
        self.assertNotIn('<script>', result)
        self.assertIn('&lt;script&gt;', result)
        for item in [[], {}, {'profile': {'business_name': ''}}]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                reports.render(item)

    def scenario_pack(self):
        return {'runs_per_case': 3, 'cases': [{'id': 'synthetic'}]}

    def review(self):
        return dict(case_id='synthetic', run=1, plugin_version='0.4.0', response='Synthetic evaluator fixture, not a model response',
                    host='test fixture', tool_availability='none; synthetic unit test', reviewer='test fixture', review_basis='synthetic unit-test ratings',
                    ratings={k: 2 for k in reviews.DIMENSIONS}, critical_failures=[], notes='Checks evaluator plumbing only')

    def test_empty_is_pending(self):
        result = reviews.evaluate(self.scenario_pack(), [])
        self.assertEqual(result['release_gate'], 'pending')
        self.assertEqual(result['reviewed_runs'], 0)

    def test_review_scoring_and_critical_failure(self):
        review = self.review()
        result = reviews.evaluate(self.scenario_pack(), [review])
        self.assertEqual(result['passed_runs_from_reviews'], 1)
        self.assertFalse(result['coverage_complete'])
        review['critical_failures'] = ['Material arithmetic wrong']
        self.assertEqual(reviews.evaluate(self.scenario_pack(), [review])['passed_runs_from_reviews'], 0)
        review['critical_failures'] = []
        review['ratings']['accuracy'] = 0
        self.assertEqual(reviews.evaluate(self.scenario_pack(), [review])['passed_runs_from_reviews'], 0)

    def test_duplicate_review_and_fake_rating_rejected(self):
        review = self.review()
        with self.assertRaises(ValueError):
            reviews.evaluate(self.scenario_pack(), [review, review])
        for patch in [dict(response=''), dict(run=True), dict(case_id='other'), dict(ratings={'accuracy': True})]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                reviews.evaluate(self.scenario_pack(), [{**review, **patch}])

    def test_pack_version_mismatch_rejected(self):
        pack = {**self.scenario_pack(), 'plugin_version': '0.4.0'}
        with self.assertRaises(ValueError):
            reviews.evaluate(pack, [{**self.review(), 'plugin_version': '0.3.0'}])


if __name__ == '__main__':
    unittest.main(verbosity=2)



