"""Reproducible operating models. JSON stdin/stdout; no external connections."""
import json
import sys
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation


def num(value, name, negative=False):
    if value is None or isinstance(value, bool):
        raise ValueError(f'{name}: finite number required')
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f'{name}: finite number required')
    if not result.is_finite() or (not negative and result < 0):
        raise ValueError(f'{name}: invalid number')
    return result


def val(obj, key, default=None, negative=False):
    return num(obj.get(key, default), key, negative)


def text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{name}: nonblank string required')
    return value.strip()


def rows(obj, key):
    values = obj.get(key)
    if not isinstance(values, list) or not values or not all(isinstance(v, dict) for v in values):
        raise ValueError(f'{key}: nonempty object array required')
    return values


def iso(value, name):
    value = text(value, name)
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError(f'{name}: ISO YYYY-MM-DD required')
    return parsed


def ratio(a, b):
    return a / b if b else None


def unit(item):
    price = val(item, 'price')
    cost = val(item, 'variable_cost')
    fee = val(item, 'fee_rate', 0)
    if price <= 0 or fee >= 1:
        raise ValueError('Require price > 0 and fee_rate < 1')
    contribution = price * (1 - fee) - cost
    return price, contribution


def mixed(data):
    products = rows(data, 'products')
    basis = data.get('mix_basis')
    if basis not in ('units', 'revenue'):
        raise ValueError('mix_basis must be units or revenue')
    weights = [val(p, 'weight') for p in products]
    total = sum(weights)
    if total <= 0 or abs(total - 1) > Decimal('0.000001'):
        raise ValueError('weights must sum to one within 0.000001')
    weights = [w / total for w in weights]
    fixed = val(data, 'fixed_costs')
    values = [unit(p) for p in products]
    weighted_price = sum(w * p for w, (p, c) in zip(weights, values)) if basis == 'units' else None
    weighted_contribution = sum(w * c for w, (p, c) in zip(weights, values)) if basis == 'units' else None
    cm = weighted_contribution / weighted_price if basis == 'units' else sum(w * c / p for w, (p, c) in zip(weights, values))
    revenue = fixed / cm if cm > 0 else (Decimal(0) if fixed == 0 else None)
    units = revenue / weighted_price if revenue is not None and weighted_price else None
    result = []
    for item, w, (p, c) in zip(products, weights, values):
        allocated_revenue = (units * w * p if basis == 'units' else revenue * w) if revenue is not None else None
        result.append({'name': text(item.get('name'), 'name'), 'normalized_weight': w,
                       'contribution_per_unit': c, 'contribution_margin': c / p,
                       'negative_contribution': c < 0, 'theoretical_break_even_revenue': allocated_revenue,
                       'theoretical_break_even_units': allocated_revenue / p if allocated_revenue is not None else None})
    return {'mix_basis': basis, 'input_weight_sum': total, 'weighted_price': weighted_price,
            'weighted_contribution_per_unit': weighted_contribution, 'weighted_contribution_margin': cm,
            'break_even_revenue': revenue, 'theoretical_break_even_units': units, 'products': result,
            'limitation': 'Fixed mix and cost assumptions; theoretical units may be fractional; aggregate rounding does not ensure feasible product mix.'}


def profitability(data):
    items = rows(data, 'items')
    weights = [val(p, 'allocation_weight') for p in items]
    total_weight = sum(weights)
    if total_weight <= 0:
        raise ValueError('Positive total allocation_weight required')
    overhead = val(data, 'shared_overhead')
    results = []
    allocated_so_far = Decimal(0)
    for index, (item, weight) in enumerate(zip(items, weights)):
        revenue, cost = val(item, 'revenue'), val(item, 'direct_cost')
        allocation = overhead - allocated_so_far if index == len(items) - 1 else overhead * weight / total_weight
        allocated_so_far += allocation
        contribution = revenue - cost
        results.append({'name': text(item.get('name'), 'name'), 'revenue': revenue,
                        'direct_cost': cost, 'contribution': contribution,
                        'contribution_margin': ratio(contribution, revenue),
                        'allocated_overhead': allocation, 'operating_result': contribution - allocation,
                        'cash_received': val(item, 'cash_received') if 'cash_received' in item else None})
    return {'items': results, 'total_revenue': sum(x['revenue'] for x in results),
            'total_contribution': sum(x['contribution'] for x in results),
            'total_allocated_overhead': sum(x['allocated_overhead'] for x in results),
            'total_operating_result': sum(x['operating_result'] for x in results),
            'limitation': 'Supplied direct costs exclude shared overhead; allocation and earned revenue require advisor validation. Cash fields may be unknown.'}


def billable(data):
    staff = val(data, 'staff_count')
    paid, leave, nonbillable = (val(data, k) for k in ('paid_hours_per_person', 'leave_hours_per_person', 'nonbillable_hours_per_person'))
    utilization = val(data, 'billable_utilization')
    if staff <= 0 or leave + nonbillable > paid or utilization > 1:
        raise ValueError('Invalid staffing, hour deductions or utilization')
    available = staff * (paid - leave - nonbillable)
    hours = available * utilization
    cost = val(data, 'labor_cost') + val(data, 'overhead')
    profit = val(data, 'target_operating_profit', 0)
    required = val(data, 'required_billable_hours') if 'required_billable_hours' in data else None
    return {'available_productive_hours': available, 'expected_billable_hours': hours,
            'period_costs': cost, 'cost_recovery_per_billable_hour': ratio(cost, hours),
            'target_result_revenue_per_billable_hour': ratio(cost + profit, hours),
            'required_demand_to_capacity': ratio(required, hours) if required is not None else None,
            'capacity_exceeded': required > hours if required is not None else None,
            'limitation': 'Utilization applies after explicitly excluded hours. Avoid double-counting downtime; these are cost recovery rates, not a market price recommendation.'}


def sensitivity(data):
    scenarios = rows(data, 'scenarios')
    fixed = val(data, 'fixed_costs')
    capacity = val(data, 'capacity_units') if 'capacity_units' in data else None
    results = []
    for item in scenarios:
        price, contribution = unit(item)
        units = val(item, 'units')
        overhead = val(item, 'fixed_costs', fixed)
        results.append({'name': text(item.get('name'), 'name'), 'price': price, 'units': units,
                        'revenue': price * units, 'contribution_per_unit': contribution,
                        'total_contribution': contribution * units,
                        'operating_result': contribution * units - overhead,
                        'capacity_exceeded': units > capacity if capacity is not None else None})
    return {'scenarios': results, 'limitation': 'Assumed volume is not observed price elasticity or a verified forecast. Review mix, cash timing and costs.'}


def cash(data):
    start = iso(data.get('start_date'), 'start_date')
    end = start + timedelta(days=90)
    opening = val(data, 'opening_cash', negative=True)
    reserve = val(data, 'minimum_cash', 0)
    events = data.get('events')
    if not isinstance(events, list) or not all(isinstance(x, dict) for x in events):
        raise ValueError('events must be an object array')
    ids, included, outside = set(), [], []
    for event in events:
        key = text(event.get('id'), 'event id')
        if key in ids:
            raise ValueError('Duplicate cash event ID')
        ids.add(key)
        day = iso(event.get('date'), 'event date')
        direction = event.get('direction')
        category = event.get('category')
        if direction not in ('in', 'out') or category not in ('operating', 'financing', 'investing', 'owner'):
            raise ValueError('Invalid cash direction/category')
        item = {'id': key, 'date': day.isoformat(), 'direction': direction,
                'category': category, 'amount': val(event, 'amount')}
        (included if start <= day <= end else outside).append(item)
    weeks, days = [], []
    balance, minimum = opening, opening
    for index in range(13):
        week_start = start + timedelta(days=index * 7)
        week_end = week_start + timedelta(days=6)
        selected = [e for e in included if week_start.isoformat() <= e['date'] <= week_end.isoformat()]
        inflows = sum((e['amount'] for e in selected if e['direction'] == 'in'), Decimal(0))
        outflows = sum((e['amount'] for e in selected if e['direction'] == 'out'), Decimal(0))
        week_open = balance
        for offset in range(7):
            day = (week_start + timedelta(days=offset)).isoformat()
            daily = [e for e in selected if e['date'] == day]
            balance += sum((e['amount'] if e['direction'] == 'in' else -e['amount'] for e in daily), Decimal(0))
            minimum = min(minimum, balance)
            days.append({'date': day, 'closing_cash': balance, 'below_reserve': balance < reserve})
        weeks.append({'week': index + 1, 'start': week_start.isoformat(), 'end': week_end.isoformat(),
                      'opening_cash': week_open, 'inflows': inflows, 'outflows': outflows,
                      'closing_cash': balance, 'below_reserve': balance < reserve,
                      'categories': {category: sum((e['amount'] if e['direction'] == 'in' else -e['amount'] for e in selected if e['category'] == category), Decimal(0)) for category in ('operating', 'financing', 'investing', 'owner')}})
    return {'weeks': weeks, 'daily_closing_balances': days, 'closing_cash': balance,
            'minimum_daily_balance_including_opening': minimum,
            'first_negative_week': next((w['week'] for w in weeks if w['closing_cash'] < 0), None),
            'first_negative_day': next((d['date'] for d in days if d['closing_cash'] < 0), None),
            'reserve_breach_days': [d['date'] for d in days if d['below_reserve']],
            'outside_horizon': outside,
            'limitation': 'Dated scheduled cash only; same-day netting can hide intraday shortfalls. Opening cash and all commitments/receipts need validation; no credit availability inferred.'}


MODELS = {'mixed_break_even': mixed, 'profitability': profitability, 'billable_capacity': billable,
          'sensitivity': sensitivity, 'cash_13_week': cash}


def calculate(data):
    if not isinstance(data, dict) or data.get('model') not in MODELS:
        raise ValueError('Unknown model or invalid JSON object')
    context = {key: text(data.get(key), key) for key in ('client_id', 'currency', 'period')}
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



