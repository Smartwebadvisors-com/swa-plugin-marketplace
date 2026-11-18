"""Food-business operating arithmetic. JSON stdin/stdout; no safety/compliance claims."""
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR


def num(value, name):
    if value is None or isinstance(value, bool):
        raise ValueError(f'{name}: finite nonnegative number required')
    try:
        value = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f'{name}: finite nonnegative number required')
    if not value.is_finite() or value < 0:
        raise ValueError(f'{name}: invalid number')
    return value


def val(data, key):
    return num(data.get(key), key)


def positive(data, key):
    value = val(data, key)
    if value <= 0:
        raise ValueError(f'{key}: must be positive')
    return value


def text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{name}: nonblank string required')
    return value.strip()


def fraction(data, key, allow_one=False):
    value = val(data, key)
    if value > 1 or (value == 1 and not allow_one):
        raise ValueError(f'{key}: invalid decimal fraction')
    return value


def ratio(a, b):
    return a / b if b else None


def rows(data, key):
    value = data.get(key)
    if not isinstance(value, list) or not value or not all(isinstance(x, dict) for x in value):
        raise ValueError(f'{key}: nonempty object array required')
    return value


def mapping_costs(data, key):
    values = data.get(key)
    if not isinstance(values, dict) or not values:
        raise ValueError(f'{key}: explicit cost mapping required')
    checked = {}
    for k, v in values.items():
        name = text(k, 'cost category')
        if name in checked:
            raise ValueError('Duplicate normalized cost category')
        checked[name] = num(v, name)
    return checked


def recipe(data):
    ingredients = []
    for item in rows(data, 'ingredients'):
        purchase_unit = text(item.get('purchase_unit'), 'purchase_unit')
        recipe_unit = text(item.get('recipe_unit'), 'recipe_unit')
        if purchase_unit != recipe_unit:
            raise ValueError('Purchase and recipe units must match after an explicit confirmed conversion')
        purchase_qty = positive(item, 'purchase_quantity')
        yield_fraction = fraction(item, 'usable_yield_fraction', True)
        if yield_fraction <= 0:
            raise ValueError('usable_yield_fraction must be positive')
        usable_unit_cost = val(item, 'purchase_cost') / purchase_qty / yield_fraction
        ingredients.append({'name': text(item.get('name'), 'ingredient name'), 'unit': purchase_unit,
                            'usable_unit_cost': usable_unit_cost,
                            'recipe_cost': usable_unit_cost * val(item, 'recipe_quantity')})
    produced = positive(data, 'produced_portions')
    sell_through = fraction(data, 'sell_through_fraction', True)
    sold = produced * sell_through
    ingredient_cost = sum((x['recipe_cost'] for x in ingredients), Decimal(0))
    batch_cost = ingredient_cost + val(data, 'batch_labor_cost') + val(data, 'other_batch_cost') + produced * val(data, 'packaging_per_produced_unit')
    price = val(data, 'realized_price')
    fee = fraction(data, 'revenue_fee_rate')
    per_sold_cost = val(data, 'per_sold_unit_cost')
    margin = fraction(data, 'target_contribution_margin')
    denominator = 1 - fee - margin
    if denominator <= 0:
        raise ValueError('Revenue fee plus target margin must be below 1')
    revenue = sold * price
    contribution = sold * (price * (1 - fee) - per_sold_cost) - batch_cost
    recovery = (batch_cost / sold + per_sold_cost) / denominator if sold else None
    return {'ingredients': ingredients, 'batch_ingredient_cost': ingredient_cost,
            'total_batch_production_cost': batch_cost, 'produced_portions': produced,
            'expected_sold_portions': sold, 'unsold_portions': produced - sold,
            'production_cost_per_produced_portion': batch_cost / produced,
            'batch_cost_recovery_per_sold_portion': ratio(batch_cost, sold),
            'expected_revenue': revenue, 'expected_batch_contribution': contribution,
            'expected_contribution_margin': ratio(contribution, revenue),
            'target_recovery_price_rounded_up': recovery.quantize(Decimal('.01'), rounding=ROUND_CEILING) if recovery is not None else None,
            'limitation': 'Full produced-batch costs charged against expected sold portions; excludes unlisted costs/shared overhead. Physical yields, demand, safe process and shelf life are not verified.'}


def menu(data):
    items = rows(data, 'items')
    fixed = val(data, 'period_fixed_costs')
    output = []
    for item in items:
        price = val(item, 'realized_price')
        units = val(item, 'sold_units')
        fee = fraction(item, 'revenue_fee_rate')
        cost = val(item, 'variable_cost_per_unit')
        contribution = price * (1 - fee) - cost
        minutes = val(item, 'constraint_minutes_per_unit') if item.get('constraint_minutes_per_unit') is not None else None
        output.append({'name': text(item.get('name'), 'item name'), 'sold_units': units,
                       'net_sales': units * price, 'unit_contribution': contribution,
                       'total_contribution': units * contribution,
                       'contribution_per_named_constraint_minute': ratio(contribution, minutes) if minutes is not None else None})
    units = sum(x['sold_units'] for x in output)
    revenue = sum(x['net_sales'] for x in output)
    contribution = sum(x['total_contribution'] for x in output)
    for item in output:
        item['unit_popularity_share'] = ratio(item['sold_units'], units)
    return {'items': output, 'total_sold_units': units, 'total_net_sales': revenue,
            'total_contribution': contribution, 'period_operating_result': contribution - fixed,
            'contribution_margin': ratio(contribution, revenue),
            'limitation': 'Actual/scenario mix as supplied; no basket effects, demand or bottleneck causation inferred. Define variable costs and a real named resource; overhead counted once.'}


def event(data):
    units = val(data, 'orders_or_guests')
    price = val(data, 'realized_price_per_unit')
    cost = val(data, 'variable_cost_per_unit')
    fee = fraction(data, 'revenue_fee_rate')
    direct = mapping_costs(data, 'event_direct_costs')
    direct_total = sum(direct.values())
    overhead = val(data, 'allocated_overhead')
    hours = val(data, 'total_event_labor_hours')
    unit_contribution = price * (1 - fee) - cost
    contribution = unit_contribution * units - direct_total
    break_even = direct_total / unit_contribution if unit_contribution > 0 else (Decimal(0) if direct_total == 0 else None)
    return {'revenue': units * price, 'unit_contribution_before_event_costs': unit_contribution,
            'event_direct_costs': direct, 'event_contribution_before_shared_overhead': contribution,
            'allocated_operating_result': contribution - overhead,
            'event_contribution_per_total_labor_hour': ratio(contribution, hours),
            'theoretical_orders_to_cover_event_direct_costs': break_even,
            'whole_orders_to_cover_event_direct_costs': int(break_even.to_integral_value(rounding=ROUND_CEILING)) if break_even is not None else None,
            'limitation': 'Fee rate applies to supplied net sales; include all actual prep/service/travel/cleanup costs once. Event break-even excludes shared overhead; demand, steps in capacity and cash timing remain separate.'}


def production(data):
    unit = text(data.get('quantity_unit'), 'quantity_unit')
    raw = positive(data, 'input_quantity')
    output = positive(data, 'saleable_output_quantity')
    package = positive(data, 'package_quantity')
    packages = output / package
    whole = int(packages.to_integral_value(rounding=ROUND_FLOOR))
    raw_processing = val(data, 'raw_material_cost') + val(data, 'processing_cost')
    per_package = val(data, 'packaging_cost_per_package') + val(data, 'other_cost_per_package')
    return {'quantity_unit': unit, 'saleable_yield_ratio': output / raw,
            'output_exceeds_input': output > raw, 'theoretical_package_count': packages,
            'whole_package_count': whole, 'remaining_output_quantity': output - package * whole,
            'cost_per_output_quantity_unit': raw_processing / output,
            'production_cost_per_theoretical_package': raw_processing / packages + per_package,
            'full_batch_recovery_cost_per_whole_package': raw_processing / whole + per_package if whole else None,
            'limitation': 'Same quantity unit throughout; fraction/whole package costs use different recovery assumptions. Remaining output is not automatically waste. Output/input may exceed one for hydration; validate process data. No shelf-life/safety inference.'}


def channel(data):
    fixed = val(data, 'period_fixed_costs')
    output = []
    for item in rows(data, 'channels'):
        price = val(item, 'producer_realized_price')
        fee = fraction(item, 'revenue_fee_rate')
        production_cost = val(item, 'production_cost_per_unit')
        fulfillment = val(item, 'channel_cost_per_unit')
        units = val(item, 'sold_units')
        contribution = price * (1 - fee) - production_cost - fulfillment
        output.append({'name': text(item.get('name'), 'channel name'), 'sold_units': units,
                       'producer_revenue': price * units, 'contribution_per_unit': contribution,
                       'total_contribution': contribution * units,
                       'contribution_margin': ratio(contribution, price)})
    revenue = sum(x['producer_revenue'] for x in output)
    contribution = sum(x['total_contribution'] for x in output)
    return {'channels': output, 'total_producer_revenue': revenue, 'total_contribution': contribution,
            'period_operating_result': contribution - fixed,
            'weighted_contribution_margin': ratio(contribution, revenue),
            'limitation': 'Producer receipts/earned net prices, not downstream shelf prices. Match per-meal/order/route/bag allocations and actual fee bases; periods, demand, returns and cash timing need validation.'}


def inventory(data):
    beginning, purchases = val(data, 'beginning_inventory_at_cost'), val(data, 'net_purchases_at_cost')
    incoming, outgoing = val(data, 'transfers_in_at_cost'), val(data, 'transfers_out_at_cost')
    ending = val(data, 'ending_inventory_at_cost')
    theoretical = val(data, 'theoretical_recipe_usage_cost')
    waste = val(data, 'logged_waste_cost_included_in_usage')
    usage = beginning + purchases + incoming - outgoing - ending
    return {'actual_inventory_usage_cost': usage, 'theoretical_recipe_usage_cost': theoretical,
            'total_usage_variance': usage - theoretical,
            'known_logged_waste_already_in_usage': waste,
            'residual_variance_after_logged_waste': usage - theoretical - waste,
            'negative_usage_requires_review': usage < 0,
            'limitation': 'Same period, valuation and recipe basis; usage already includes waste. Variance does not prove theft or waste causation; check counts, purchase returns, transfers, price/mix/recipe changes and adjustments.'}


MODELS = {'recipe_sell_through': recipe, 'menu_mix': menu, 'event_profitability': event,
          'production_yield': production, 'channel_margin': channel, 'inventory_variance': inventory}


def calculate(data):
    if not isinstance(data, dict) or data.get('model') not in MODELS:
        raise ValueError('Unknown food model or invalid object')
    context = {k: text(data.get(k), k) for k in ('client_id', 'currency', 'period')}
    context['evidence_status'] = data.get('evidence_status', 'scenario')
    if context['evidence_status'] not in ('actual', 'owner_estimate', 'scenario', 'mixed'):
        raise ValueError('Invalid evidence_status')
    return {'model': data['model'], 'context': context, 'results': MODELS[data['model']](data)}


def encode(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(type(value).__name__)


if __name__ == '__main__':
    try:
        print(json.dumps(calculate(json.load(sys.stdin)), default=encode, indent=2))
    except (ValueError, TypeError, KeyError, InvalidOperation, OverflowError) as exc:
        print(json.dumps({'error': str(exc)}), file=sys.stderr)
        sys.exit(2)

