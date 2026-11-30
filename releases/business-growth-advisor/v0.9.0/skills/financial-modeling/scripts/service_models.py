"""Service-business operating models; JSON stdin/stdout, no external data or actions."""
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_CEILING


def number(value, label, negative=False):
    if value is None or isinstance(value, bool):
        raise ValueError(f'{label}: finite number required')
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f'{label}: finite number required')
    if not result.is_finite() or (result < 0 and not negative):
        raise ValueError(f'{label}: invalid number')
    return result


def val(obj, key, default=None):
    return number(obj.get(key, default), key)


def text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{label}: nonblank string required')
    return value.strip()


def rate(obj, key, default=None):
    result = val(obj, key, default)
    if result >= 1:
        raise ValueError(f'{key}: decimal fraction must be below 1')
    return result


def ratio(a, b):
    return a / b if b else None


def ceil_cent(value):
    return value.quantize(Decimal('.01'), rounding=ROUND_CEILING)


def quote(data):
    labor = data.get('labor')
    if not isinstance(labor, list) or not labor or not all(isinstance(x, dict) for x in labor):
        raise ValueError('labor: nonempty object array required')
    roles = []
    for item in labor:
        people = val(item, 'people')
        hours = val(item, 'hours_per_person')
        hourly = val(item, 'hourly_cost')
        burden = val(item, 'burden_rate', 0)
        basis = item.get('hourly_cost_basis')
        if people <= 0 or basis not in ('base_wage', 'fully_loaded'):
            raise ValueError('Positive people and explicit hourly_cost_basis required')
        if basis == 'fully_loaded' and burden != 0:
            raise ValueError('Do not add burden to an already fully loaded hourly cost')
        labor_hours = people * hours
        roles.append({'role': text(item.get('role'), 'role'), 'labor_hours': labor_hours,
                      'economic_labor_cost': labor_hours * hourly * (1 + burden)})
    cost_keys = ('materials', 'subcontractors', 'equipment', 'permits_disposal', 'other_variable', 'explicit_contingency')
    # Require explicit zeros: omitted cost categories cannot silently look confirmed absent.
    other_costs = {k: val(data, k) for k in cost_keys}
    direct = sum((r['economic_labor_cost'] for r in roles), Decimal(0)) + sum(other_costs.values())
    overhead = val(data, 'allocated_overhead')
    fee = rate(data, 'revenue_fee_rate')
    margin = rate(data, 'target_margin')
    basis = data.get('margin_basis')
    if basis not in ('contribution', 'allocated_operating'):
        raise ValueError('margin_basis must be contribution or allocated_operating')
    denominator = 1 - fee - margin
    if denominator <= 0:
        raise ValueError('revenue_fee_rate + target_margin must be below 1')
    economic_cost = direct + (overhead if basis == 'allocated_operating' else 0)
    price = ceil_cent(economic_cost / denominator)
    contribution = price * (1 - fee) - direct
    result = {'labor': roles, 'total_labor_hours': sum((r['labor_hours'] for r in roles), Decimal(0)),
              'other_direct_costs': other_costs, 'direct_economic_cost': direct,
              'allocated_overhead': overhead, 'margin_basis': basis,
              'minimum_price_rounded_up': price, 'contribution_at_minimum_price': contribution,
              'contribution_margin_at_minimum_price': ratio(contribution, price),
              'allocated_operating_result_at_minimum_price': contribution - overhead,
              'allocated_operating_margin_at_minimum_price': ratio(contribution - overhead, price),
              'limitation': 'Economic planning price, not customer willingness to pay or a legal quote. Hours are per person; all preparation/travel/setup/rework assumptions and owner compensation must be classified once.'}
    if 'realized_price' in data:
        actual_price = val(data, 'realized_price')
        actual_contribution = actual_price * (1 - fee) - direct
        result['at_supplied_price'] = {'realized_price': actual_price, 'contribution': actual_contribution,
                                       'allocated_operating_result': actual_contribution - overhead,
                                       'contribution_margin': ratio(actual_contribution, actual_price),
                                       'allocated_operating_margin': ratio(actual_contribution - overhead, actual_price)}
    return result


def variance(data):
    def stage(key):
        item = data.get(key)
        if not isinstance(item, dict):
            raise ValueError(f'{key}: object required')
        costs = item.get('direct_costs')
        if not isinstance(costs, dict) or not costs:
            raise ValueError(f'{key}: explicit direct_costs mapping required')
        checked = {}
        for key, value in costs.items():
            normalized = text(key, 'cost category')
            if normalized in checked:
                raise ValueError('Duplicate normalized direct-cost category')
            checked[normalized] = number(value, key)
        revenue = val(item, 'revenue')
        overhead = val(item, 'allocated_overhead')
        hours = val(item, 'labor_hours')
        cost = sum(checked.values())
        contribution = revenue - cost
        return {'revenue': revenue, 'direct_costs': checked, 'total_direct_cost': cost,
                'allocated_overhead': overhead, 'labor_hours': hours, 'contribution': contribution,
                'allocated_operating_result': contribution - overhead,
                'contribution_margin': ratio(contribution, revenue),
                'allocated_operating_margin': ratio(contribution - overhead, revenue),
                'realized_revenue_per_labor_hour': ratio(revenue, hours)}
    planned, actual = stage('planned'), stage('actual')
    if set(planned['direct_costs']) != set(actual['direct_costs']):
        raise ValueError('Planned and actual cost categories must match; enter explicit zeros when confirmed')
    revenue_change = actual['revenue'] - planned['revenue']
    direct_change = actual['total_direct_cost'] - planned['total_direct_cost']
    overhead_change = actual['allocated_overhead'] - planned['allocated_overhead']
    delta = actual['allocated_operating_result'] - planned['allocated_operating_result']
    return {'planned': planned, 'actual': actual,
            'direct_cost_variance_by_category': {k: actual['direct_costs'][k] - planned['direct_costs'][k] for k in planned['direct_costs']},
            'labor_hours_variance': actual['labor_hours'] - planned['labor_hours'],
            'revenue_change': revenue_change, 'direct_cost_change': direct_change,
            'overhead_change': overhead_change, 'operating_result_change': delta,
            'result_bridge': revenue_change - direct_change - overhead_change,
            'limitation': 'Positive cost/hour variances mean actual exceeds estimate, not proof of a cause. Callback/change costs must not also be counted in another category; collections remain separate.'}


def retainer(data):
    monthly_fee = val(data, 'monthly_fee')
    hourly = val(data, 'fully_loaded_hourly_cost')
    fixed_variable = val(data, 'other_direct_cost_per_account')
    overhead = val(data, 'allocated_overhead_per_account')
    fee_rate = rate(data, 'revenue_fee_rate')
    margin = rate(data, 'target_allocated_operating_margin')
    denominator = 1 - fee_rate - margin
    if denominator <= 0:
        raise ValueError('Revenue fee plus target margin must be below 1')
    count = data.get('proposed_accounts')
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError('proposed_accounts must be a positive integer')
    capacity = val(data, 'available_capacity_hours')
    committed = val(data, 'existing_committed_hours')
    scenarios = data.get('scenarios')
    if not isinstance(scenarios, list) or not scenarios or not all(isinstance(x, dict) for x in scenarios):
        raise ValueError('scenarios must be a nonempty object array')
    output = []
    for item in scenarios:
        hours = {k: val(item, k) for k in ('delivery_hours', 'account_hours', 'support_hours', 'carryover_hours')}
        total_hours = sum(hours.values())
        direct_cost = total_hours * hourly + fixed_variable
        contribution = monthly_fee * (1 - fee_rate) - direct_cost
        operating = contribution - overhead
        minimum_fee = ceil_cent((direct_cost + overhead) / denominator)
        required_hours = total_hours * count
        output.append({'name': text(item.get('name'), 'scenario name'), 'hours_by_activity': hours,
                       'total_account_hours': total_hours, 'direct_cost_per_account': direct_cost,
                       'contribution_per_account': contribution, 'allocated_operating_result_per_account': operating,
                       'allocated_operating_margin': ratio(operating, monthly_fee),
                       'realized_fee_per_account_hour': ratio(monthly_fee, total_hours),
                       'minimum_economic_fee_for_target_rounded_up': minimum_fee,
                       'proposed_portfolio_hours': required_hours,
                       'total_committed_and_proposed_hours': committed + required_hours,
                       'capacity_exceeded': committed + required_hours > capacity,
                       'portfolio_allocated_result_for_proposed_accounts': operating * count})
    return {'scenarios': output, 'remaining_capacity_before_proposal': capacity - committed,
            'limitation': 'Monthly same-role/blended-cost scenario only. Review roles separately when capacity is not interchangeable; workload, rollover, renewal value, cash and demand are assumptions unless evidenced.'}


def calculate(data):
    functions = {'service_quote': quote, 'job_variance': variance, 'retainer_capacity': retainer}
    if not isinstance(data, dict) or data.get('model') not in functions:
        raise ValueError('Unknown service model or invalid object')
    context = {key: text(data.get(key), key) for key in ('client_id', 'currency', 'period')}
    context['evidence_status'] = data.get('evidence_status', 'scenario')
    if context['evidence_status'] not in ('actual', 'owner_estimate', 'scenario', 'mixed'):
        raise ValueError('Invalid evidence_status')
    return {'model': data['model'], 'context': context, 'results': functions[data['model']](data)}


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


