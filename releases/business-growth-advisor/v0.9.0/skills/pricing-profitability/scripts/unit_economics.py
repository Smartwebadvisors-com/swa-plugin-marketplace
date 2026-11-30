"""Small, deterministic operating calculator. JSON object on stdin; JSON on stdout."""
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_CEILING


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError('Input must be a JSON object')

    def number(key, default=None):
        value = data.get(key, default)
        if value is None or isinstance(value, bool):
            raise ValueError(f'{key} must be a finite number')
        try:
            result = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValueError(f'{key} must be a finite number')
        if not result.is_finite() or result < 0:
            raise ValueError(f'{key} must be a finite nonnegative number')
        return result

    mode = data.get('mode', 'unit')
    if mode == 'target_price':
        cost = number('fixed_dollar_variable_cost')
        fee = number('fee_rate', 0)
        margin = number('target_contribution_margin')
        denominator = 1 - fee - margin
        if denominator <= 0 or cost <= 0:
            raise ValueError('Require positive cost and fee_rate + margin < 1')
        price = cost / denominator
        rounded = price.quantize(Decimal('0.01'), rounding=ROUND_CEILING)
        return {'unrounded_price': str(price), 'minimum_price_rounded_up': str(rounded),
                'realized_contribution_margin': str((rounded * (1 - fee) - cost) / rounded)}
    if mode != 'unit':
        raise ValueError('mode must be unit or target_price')
    price = number('price')
    cost = number('fixed_dollar_variable_cost')
    fee = number('fee_rate', 0)
    units = number('units', 0)
    fixed = number('period_fixed_costs', 0)
    if price <= 0 or fee >= 1:
        raise ValueError('Require price > 0 and 0 <= fee_rate < 1')
    contribution = price * (1 - fee) - cost
    break_even = fixed / contribution if contribution > 0 else None
    # With no fixed costs, no units are needed to cover fixed costs, even at zero contribution.
    if fixed == 0:
        break_even = Decimal(0)
    return {'revenue': str(price * units), 'contribution_per_unit': str(contribution),
            'contribution_margin': str(contribution / price),
            'total_contribution': str(contribution * units),
            'operating_result': str(contribution * units - fixed),
            'break_even_units': str(break_even) if break_even is not None else None,
            'whole_units_to_break_even': int(break_even.to_integral_value(rounding=ROUND_CEILING)) if break_even is not None else None,
            'limits': 'Same currency/period; stable unit costs and mix; excludes omitted costs, tax and cash timing; operating result depends on supplied cost definitions.'}


if __name__ == '__main__':
    try:
        print(json.dumps(calculate(json.load(sys.stdin)), indent=2))
    except (ValueError, TypeError, InvalidOperation, OverflowError) as exc:
        print(json.dumps({'error': str(exc)}), file=sys.stderr)
        sys.exit(2)




