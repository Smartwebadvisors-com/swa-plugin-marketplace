"""Service-specific deterministic regressions; hypothetical data only."""
import copy
import importlib.util
import json
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/financial-modeling/scripts/service_models.py'
spec = importlib.util.spec_from_file_location('service_models', SCRIPT)
service = importlib.util.module_from_spec(spec)
spec.loader.exec_module(service)


def quote(**updates):
    data = dict(model='service_quote', client_id='hypothetical-test', currency='USD', period='one job',
                labor=[dict(role='technician', people=2, hours_per_person=4, hourly_cost=30, hourly_cost_basis='base_wage', burden_rate=.25)],
                materials=200, subcontractors=0, equipment=0, permits_disposal=0, other_variable=0, explicit_contingency=0,
                allocated_overhead=100, revenue_fee_rate=.03, target_margin=.30, margin_basis='allocated_operating', realized_price=900)
    data.update(updates)
    return data


def retainer(**updates):
    data = dict(model='retainer_capacity', client_id='hypothetical-test', currency='USD', period='monthly',
                monthly_fee=3000, fully_loaded_hourly_cost=50, other_direct_cost_per_account=200,
                allocated_overhead_per_account=300, revenue_fee_rate=.03, target_allocated_operating_margin=.20,
                proposed_accounts=3, available_capacity_hours=160, existing_committed_hours=40,
                scenarios=[dict(name='Expected', delivery_hours=25, account_hours=5, support_hours=0, carryover_hours=0),
                           dict(name='Stress', delivery_hours=35, account_hours=5, support_hours=0, carryover_hours=0)])
    data.update(updates)
    return data


def variance(**updates):
    data = dict(model='job_variance', client_id='hypothetical-test', currency='USD', period='one job',
                planned=dict(revenue=20000, direct_costs=dict(labor=6000, materials=8000, other=1000), allocated_overhead=1000, labor_hours=160),
                actual=dict(revenue=20000, direct_costs=dict(labor=7500, materials=8500, other=1000), allocated_overhead=1000, labor_hours=200))
    data.update(updates)
    return data


def run(data):
    return service.calculate(data)['results']


class ServiceQuoteTests(unittest.TestCase):
    def test_trade_crew_hours_burden_and_target(self):
        result = run(quote())
        self.assertEqual(result['total_labor_hours'], 8)
        self.assertEqual(result['labor'][0]['economic_labor_cost'], 300)
        self.assertEqual(result['direct_economic_cost'], 500)
        self.assertEqual(result['minimum_price_rounded_up'], Decimal('895.53'))
        self.assertEqual(result['at_supplied_price']['contribution'], 373)
        self.assertEqual(result['at_supplied_price']['allocated_operating_result'], 273)

    def test_contribution_target_not_operating_target(self):
        result = run(quote(margin_basis='contribution'))
        self.assertEqual(result['minimum_price_rounded_up'], Decimal('746.27'))
        self.assertGreaterEqual(result['contribution_margin_at_minimum_price'], Decimal('.30'))
        self.assertLess(result['allocated_operating_margin_at_minimum_price'], Decimal('.30'))

    def test_professional_project_all_work_time(self):
        data = quote(labor=[dict(role='consultant prep-delivery-followup', people=1, hours_per_person=50, hourly_cost=50, hourly_cost_basis='fully_loaded')],
                     materials=0, allocated_overhead=500, revenue_fee_rate=0, target_margin=.2, realized_price=2500)
        result = run(data)
        self.assertEqual(result['minimum_price_rounded_up'], 3750)
        self.assertEqual(result['at_supplied_price']['contribution'], 0)
        self.assertEqual(result['at_supplied_price']['allocated_operating_result'], -500)

    def test_loaded_labor_cannot_add_burden(self):
        data = quote()
        data['labor'][0]['hourly_cost_basis'] = 'fully_loaded'
        with self.assertRaises(ValueError):
            run(data)

    def test_omitted_cost_is_not_confirmed_zero(self):
        for key in ['materials', 'explicit_contingency', 'allocated_overhead', 'revenue_fee_rate', 'target_margin']:
            data = quote()
            del data[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                run(data)

    def test_impossible_or_undefined_margins(self):
        for patch in [dict(target_margin=.98), dict(target_margin=1), dict(revenue_fee_rate=-.1), dict(margin_basis='markup')]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                run(quote(**patch))
        self.assertIsNone(run(quote(realized_price=0))['at_supplied_price']['contribution_margin'])

    def test_cent_rounding_preserves_target(self):
        for margin in [.1, .25, .4, .6]:
            for fee in [0, .03, .1]:
                with self.subTest(margin=margin, fee=fee):
                    result = run(quote(target_margin=margin, revenue_fee_rate=fee))
                    self.assertGreaterEqual(result['allocated_operating_margin_at_minimum_price'], Decimal(str(margin)))

    def test_multiple_roles_and_contingency_count_once(self):
        data = quote(explicit_contingency=50)
        data['labor'].append(dict(role='owner preparation', people=1, hours_per_person=2, hourly_cost=50, hourly_cost_basis='fully_loaded'))
        result = run(data)
        self.assertEqual(result['total_labor_hours'], 10)
        self.assertEqual(result['direct_economic_cost'], 650)


class JobVarianceTests(unittest.TestCase):
    def test_result_bridge_and_cost_categories(self):
        result = run(variance())
        self.assertEqual(result['planned']['allocated_operating_result'], 4000)
        self.assertEqual(result['actual']['allocated_operating_result'], 2000)
        self.assertEqual(result['direct_cost_variance_by_category']['labor'], 1500)
        self.assertEqual(result['direct_cost_variance_by_category']['materials'], 500)
        self.assertEqual(result['labor_hours_variance'], 40)
        self.assertEqual(result['operating_result_change'], -2000)
        self.assertEqual(result['result_bridge'], -2000)

    def test_changed_revenue_and_overhead_bridge(self):
        data = variance()
        data['actual']['revenue'] = 23000
        data['actual']['allocated_overhead'] = 1200
        result = run(data)
        self.assertEqual(result['operating_result_change'], 800)
        self.assertEqual(result['result_bridge'], 800)

    def test_zero_revenue_and_hours(self):
        data = variance()
        data['actual']['revenue'] = 0
        data['actual']['labor_hours'] = 0
        result = run(data)
        self.assertIsNone(result['actual']['contribution_margin'])
        self.assertIsNone(result['actual']['realized_revenue_per_labor_hour'])

    def test_unmatched_costs_and_missing_values_rejected(self):
        data = variance()
        del data['actual']['direct_costs']['other']
        with self.assertRaises(ValueError):
            run(data)
        data = variance()
        del data['actual']['labor_hours']
        with self.assertRaises(ValueError):
            run(data)

    def test_programming_scope_overrun(self):
        data = variance(planned=dict(revenue=12000, direct_costs=dict(labor=4800), allocated_overhead=1000, labor_hours=120),
                        actual=dict(revenue=12000, direct_costs=dict(labor=6400), allocated_overhead=1000, labor_hours=160))
        result = run(data)
        self.assertEqual(result['actual']['realized_revenue_per_labor_hour'], 75)
        self.assertEqual(result['operating_result_change'], -1600)

    def test_whitespace_cost_collision_rejected(self):
        data = variance()
        data['actual']['direct_costs'][' labor '] = 100
        with self.assertRaises(ValueError):
            run(data)


class RetainerTests(unittest.TestCase):
    def test_expected_and_stress_economics(self):
        expected, stress = run(retainer())['scenarios']
        self.assertEqual(expected['total_account_hours'], 30)
        self.assertEqual(expected['direct_cost_per_account'], 1700)
        self.assertEqual(expected['contribution_per_account'], 1210)
        self.assertEqual(expected['allocated_operating_result_per_account'], 910)
        self.assertEqual(expected['total_committed_and_proposed_hours'], 130)
        self.assertEqual(stress['allocated_operating_result_per_account'], 410)
        self.assertEqual(stress['total_committed_and_proposed_hours'], 160)
        self.assertFalse(stress['capacity_exceeded'])

    def test_extra_work_and_carryover_exceed_capacity(self):
        data = retainer()
        data['scenarios'][1]['carryover_hours'] = 1
        result = run(data)['scenarios'][1]
        self.assertEqual(result['total_committed_and_proposed_hours'], 163)
        self.assertTrue(result['capacity_exceeded'])

    def test_committed_capacity_is_not_subtracted_twice(self):
        result = run(retainer())
        self.assertEqual(result['remaining_capacity_before_proposal'], 120)
        self.assertEqual(result['scenarios'][0]['proposed_portfolio_hours'], 90)

    def test_zero_hours_and_fee_are_undefined_ratios(self):
        data = retainer(monthly_fee=0, scenarios=[dict(name='zero', delivery_hours=0, account_hours=0, support_hours=0, carryover_hours=0)])
        result = run(data)['scenarios'][0]
        self.assertIsNone(result['allocated_operating_margin'])
        self.assertIsNone(result['realized_fee_per_account_hour'])
        self.assertEqual(result['allocated_operating_result_per_account'], -500)

    def test_target_fee_meets_margin(self):
        data = retainer()
        result = run(data)['scenarios'][0]
        target = result['minimum_economic_fee_for_target_rounded_up']
        self.assertGreaterEqual((target * Decimal('.97') - result['direct_cost_per_account'] - 300) / target, Decimal('.2'))

    def test_fractional_boolean_or_zero_accounts_rejected(self):
        for count in [True, 1.5, 0, -1, '3']:
            with self.subTest(count=count), self.assertRaises(ValueError):
                run(retainer(proposed_accounts=count))

    def test_missing_work_and_invalid_fee_rejected(self):
        data = retainer()
        del data['scenarios'][0]['support_hours']
        with self.assertRaises(ValueError):
            run(data)
        with self.assertRaises(ValueError):
            run(retainer(target_allocated_operating_margin=.98))


class ServiceCLITests(unittest.TestCase):
    def test_all_three_models_run_as_json_cli(self):
        for data in [quote(), variance(), retainer()]:
            with self.subTest(model=data['model']):
                result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(data), text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)['model'], data['model'])

    def test_invalid_input_cli_reports_error(self):
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(quote(materials='NaN')), text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('error', json.loads(result.stderr))

    def test_invalid_model_context_and_nonfinite_inputs(self):
        for data in [None, {}, quote(client_id=''), quote(materials=True), quote(materials='Infinity')]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                service.calculate(data)


if __name__ == '__main__':
    unittest.main(verbosity=2)


