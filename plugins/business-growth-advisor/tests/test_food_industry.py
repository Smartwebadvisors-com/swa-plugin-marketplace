"""Food-industry deterministic regressions; all fixtures hypothetical."""
import importlib.util
import json
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/financial-modeling/scripts/food_models.py'
spec = importlib.util.spec_from_file_location('food_models', SCRIPT)
food = importlib.util.module_from_spec(spec)
spec.loader.exec_module(food)


def data(model, **values):
    return {'model': model, 'client_id': 'hypothetical-food', 'currency': 'USD', 'period': 'test-period', **values}


def recipe(**updates):
    values = dict(ingredients=[dict(name='ingredient', purchase_quantity=10, purchase_cost=40, purchase_unit='kg',
                                    recipe_quantity=5, recipe_unit='kg', usable_yield_fraction=.8)],
                  produced_portions=20, sell_through_fraction=.75, batch_labor_cost=20, other_batch_cost=5,
                  packaging_per_produced_unit=.5, realized_price=8, revenue_fee_rate=.03,
                  per_sold_unit_cost=.2, target_contribution_margin=.3)
    values.update(updates)
    return data('recipe_sell_through', **values)


def menu(**updates):
    values = dict(period_fixed_costs=100, items=[dict(name='A', realized_price=10, sold_units=20, variable_cost_per_unit=4, revenue_fee_rate=0, constraint_minutes_per_unit=2),
                                                dict(name='B', realized_price=5, sold_units=10, variable_cost_per_unit=2, revenue_fee_rate=0, constraint_minutes_per_unit=1)])
    values.update(updates)
    return data('menu_mix', **values)


def event(**updates):
    values = dict(orders_or_guests=100, realized_price_per_unit=40, variable_cost_per_unit=15, revenue_fee_rate=0,
                  event_direct_costs=dict(labor=700, rental_travel_other=500), allocated_overhead=200, total_event_labor_hours=20)
    values.update(updates)
    return data('event_profitability', **values)


def production(**updates):
    values = dict(quantity_unit='lb', input_quantity=100, saleable_output_quantity=85, package_quantity=1,
                  raw_material_cost=500, processing_cost=85, packaging_cost_per_package=1, other_cost_per_package=0)
    values.update(updates)
    return data('production_yield', **values)


def channel(**updates):
    values = dict(period_fixed_costs=100, channels=[dict(name='wholesale', producer_realized_price=10, production_cost_per_unit=6,
                                                      channel_cost_per_unit=1, revenue_fee_rate=0, sold_units=100),
                                                  dict(name='direct', producer_realized_price=15, production_cost_per_unit=6,
                                                       channel_cost_per_unit=2, revenue_fee_rate=.1, sold_units=20)])
    values.update(updates)
    return data('channel_margin', **values)


def inventory(**updates):
    values = dict(beginning_inventory_at_cost=1000, net_purchases_at_cost=2000, transfers_in_at_cost=0, transfers_out_at_cost=0,
                  ending_inventory_at_cost=800, theoretical_recipe_usage_cost=1800, logged_waste_cost_included_in_usage=200)
    values.update(updates)
    return data('inventory_variance', **values)


def run(values):
    return food.calculate(values)['results']


class RecipeTests(unittest.TestCase):
    def test_usable_yield_and_full_batch_cost(self):
        r = run(recipe())
        self.assertEqual(r['batch_ingredient_cost'], 25)
        self.assertEqual(r['total_batch_production_cost'], 60)
        self.assertEqual(r['expected_sold_portions'], 15)
        self.assertEqual(r['expected_batch_contribution'], Decimal('53.4000'))
        self.assertEqual(r['target_recovery_price_rounded_up'], Decimal('6.27'))

    def test_unsold_units_do_not_erase_production_cost(self):
        r = run(recipe(sell_through_fraction=.5))
        self.assertEqual(r['total_batch_production_cost'], 60)
        self.assertEqual(r['batch_cost_recovery_per_sold_portion'], 6)

    def test_zero_sold_is_loss_and_undefined_recovery(self):
        r = run(recipe(sell_through_fraction=0))
        self.assertEqual(r['expected_batch_contribution'], -60)
        self.assertIsNone(r['target_recovery_price_rounded_up'])
        self.assertIsNone(r['expected_contribution_margin'])

    def test_unit_mismatch_and_impossible_yield(self):
        for field, value in [('recipe_unit', 'g'), ('usable_yield_fraction', 0), ('usable_yield_fraction', 1.2), ('purchase_quantity', 0)]:
            d = recipe(); d['ingredients'][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                run(d)

    def test_missing_costs_invalid_sell_through_and_fees(self):
        d = recipe(); del d['batch_labor_cost']
        with self.assertRaises(ValueError): run(d)
        for updates in [dict(sell_through_fraction=1.1), dict(produced_portions=0), dict(target_contribution_margin=.99), dict(revenue_fee_rate=-1)]:
            with self.subTest(updates=updates), self.assertRaises(ValueError): run(recipe(**updates))


class MenuAndEventTests(unittest.TestCase):
    def test_menu_weighted_totals(self):
        r = run(menu())
        self.assertEqual(r['total_net_sales'], 250)
        self.assertEqual(r['total_contribution'], 150)
        self.assertEqual(r['period_operating_result'], 50)
        self.assertEqual(r['items'][0]['total_contribution'], 120)
        self.assertEqual(r['items'][0]['contribution_per_named_constraint_minute'], 3)

    def test_zero_sales_and_zero_constraint_denominators(self):
        d = menu()
        for item in d['items']: item['sold_units'] = 0; item['constraint_minutes_per_unit'] = 0
        r = run(d)
        self.assertIsNone(r['contribution_margin'])
        self.assertIsNone(r['items'][0]['unit_popularity_share'])
        self.assertIsNone(r['items'][0]['contribution_per_named_constraint_minute'])

    def test_catering_event_economics(self):
        r = run(event())
        self.assertEqual(r['revenue'], 4000)
        self.assertEqual(r['event_contribution_before_shared_overhead'], 1300)
        self.assertEqual(r['allocated_operating_result'], 1100)
        self.assertEqual(r['event_contribution_per_total_labor_hour'], 65)
        self.assertEqual(r['whole_orders_to_cover_event_direct_costs'], 48)

    def test_mobile_event_and_fee_basis(self):
        r = run(event(orders_or_guests=300, realized_price_per_unit=20, variable_cost_per_unit=12,
                      event_direct_costs={'event_cost': 600}, allocated_overhead=0))
        self.assertEqual(r['event_contribution_before_shared_overhead'], 1800)
        r = run(event(revenue_fee_rate=.1))
        self.assertEqual(r['event_contribution_before_shared_overhead'], 900)

    def test_nonpositive_contribution_and_zero_hours(self):
        r = run(event(realized_price_per_unit=10, variable_cost_per_unit=15, total_event_labor_hours=0))
        self.assertIsNone(r['whole_orders_to_cover_event_direct_costs'])
        self.assertIsNone(r['event_contribution_per_total_labor_hour'])
        self.assertLess(r['allocated_operating_result'], 0)

    def test_duplicate_cost_keys_and_missing_inputs(self):
        for d in [event(event_direct_costs={'labor': 10, ' labor ': 20}), event(event_direct_costs={}), event(revenue_fee_rate=True)]:
            with self.subTest(d=d), self.assertRaises(ValueError): run(d)


class ProductionAndChannelTests(unittest.TestCase):
    def test_roast_yield_and_package_cost(self):
        r = run(production())
        self.assertEqual(r['saleable_yield_ratio'], Decimal('.85'))
        self.assertEqual(r['whole_package_count'], 85)
        self.assertAlmostEqual(r['production_cost_per_theoretical_package'], Decimal(585) / 85 + 1)

    def test_partial_package_and_remainder_not_erased(self):
        r = run(production(saleable_output_quantity=2.5, package_quantity=1))
        self.assertEqual(r['whole_package_count'], 2)
        self.assertEqual(r['remaining_output_quantity'], Decimal('.5'))
        self.assertGreater(r['full_batch_recovery_cost_per_whole_package'], r['production_cost_per_theoretical_package'])

    def test_subpackage_and_hydration(self):
        self.assertIsNone(run(production(saleable_output_quantity=.5))['full_batch_recovery_cost_per_whole_package'])
        self.assertTrue(run(production(saleable_output_quantity=120))['output_exceeds_input'])
        for updates in [dict(input_quantity=0), dict(package_quantity=0), dict(saleable_output_quantity=0)]:
            with self.subTest(updates=updates), self.assertRaises(ValueError): run(production(**updates))

    def test_channel_prices_and_weighted_result(self):
        r = run(channel())
        self.assertEqual(r['total_producer_revenue'], 1300)
        self.assertEqual(r['channels'][0]['contribution_per_unit'], 3)
        self.assertEqual(r['channels'][1]['contribution_per_unit'], Decimal('5.5'))
        self.assertEqual(r['total_contribution'], 410)
        self.assertEqual(r['period_operating_result'], 310)
        self.assertEqual(r['weighted_contribution_margin'], Decimal(410) / 1300)

    def test_zero_revenue_channel_and_negative_contribution(self):
        d = channel();d['channels'][0]['producer_realized_price'] = 0
        r = run(d)
        self.assertIsNone(r['channels'][0]['contribution_margin'])
        self.assertEqual(r['channels'][0]['contribution_per_unit'], -7)


class InventoryAndCLITests(unittest.TestCase):
    def test_usage_waste_and_residual(self):
        r = run(inventory())
        self.assertEqual(r['actual_inventory_usage_cost'], 2200)
        self.assertEqual(r['total_usage_variance'], 400)
        self.assertEqual(r['residual_variance_after_logged_waste'], 200)

    def test_transfers_and_negative_usage_flag(self):
        r = run(inventory(transfers_in_at_cost=100, transfers_out_at_cost=50))
        self.assertEqual(r['actual_inventory_usage_cost'], 2250)
        self.assertTrue(run(inventory(ending_inventory_at_cost=5000))['negative_usage_requires_review'])

    def test_all_six_models_cli(self):
        for d in [recipe(), menu(), event(), production(), channel(), inventory()]:
            with self.subTest(model=d['model']):
                r = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(d), capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(json.loads(r.stdout)['model'], d['model'])

    def test_invalid_input_context_and_nonfinite_numbers(self):
        for d in [None, {}, recipe(client_id=''), recipe(realized_price='NaN'), production(processing_cost=True)]:
            with self.subTest(d=d), self.assertRaises(ValueError): food.calculate(d)
        r = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(recipe(revenue_fee_rate=1)), capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn('error', json.loads(r.stderr))


if __name__ == '__main__':
    unittest.main(verbosity=2)

