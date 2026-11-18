"""Reviewable CSV/XLSX mapping with provenance. Never modifies source files."""
import argparse
import csv
import hashlib
import json
import re
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


def numeric(value):
    if isinstance(value, bool):
        raise ValueError('Boolean is not a numeric amount')
    value = str(value).strip()
    if value.startswith('(') and value.endswith(')'):
        value = '-' + value[1:-1]
    if not re.fullmatch(r'[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?', value):
        raise ValueError('Unrecognized numeric format')
    number = Decimal(value.replace(',', ''))
    if not number.is_finite():
        raise ValueError('Nonfinite amount')
    return number


def iso(value):
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        return value.isoformat()
    parsed = date.fromisoformat(str(value))
    if parsed.isoformat() != str(value):
        raise ValueError('Date must be ISO YYYY-MM-DD')
    return parsed.isoformat()


def normalize(path, mapping):
    if not isinstance(mapping, dict):
        raise ValueError('Mapping must be an object')
    context = {}
    for key in ('client_id', 'currency', 'period_start', 'period_end', 'accounting_basis'):
        v = mapping.get(key)
        if not isinstance(v, str) or not v.strip():
            raise ValueError(f'Missing context: {key}')
        context[key] = v
    start, end = iso(context['period_start']), iso(context['period_end'])
    if start > end:
        raise ValueError('Reversed period')
    fields = mapping.get('fields')
    if not isinstance(fields, dict) or not fields or not all(isinstance(k, str) and isinstance(v, str) and k and v for k, v in fields.items()):
        raise ValueError('Explicit field mapping required')
    nums, dates, required = (mapping.get(k, []) for k in ('numeric_fields', 'date_fields', 'required_fields'))
    for values in (nums, dates, required):
        if not isinstance(values, list) or any(not isinstance(v, str) or v not in fields for v in values) or len(values) != len(set(values)):
            raise ValueError('Field lists must be unique mapped names')
    if set(nums) & set(dates):
        raise ValueError('Field cannot be both numeric and date')
    header_row = mapping.get('header_row', 1)
    if isinstance(header_row, bool) or not isinstance(header_row, int) or header_row < 1:
        raise ValueError('header_row must be a positive integer')
    path = Path(path)
    suffix = path.suffix.lower()
    sheet = None
    if suffix == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as source:
            table = list(csv.reader(source))
    elif suffix == '.xlsx':
        try:
            import openpyxl
        except ImportError:
            raise ValueError('XLSX requires optional openpyxl support')
        sheet = mapping.get('sheet')
        if not isinstance(sheet, str) or not sheet:
            raise ValueError('Explicit XLSX sheet required')
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=False)
        try:
            if sheet not in workbook.sheetnames:
                raise ValueError('Named sheet not found')
            table = list(workbook[sheet].values)
        finally:
            workbook.close()
    else:
        raise ValueError('Supported files are CSV and XLSX')
    if len(table) < header_row:
        raise ValueError('Header row absent')
    headers = [str(h).strip() if h is not None else '' for h in table[header_row - 1]]
    for column in fields.values():
        if headers.count(column) != 1:
            raise ValueError(f'Missing or duplicate mapped header: {column}')
    indices = {name: headers.index(column) for name, column in fields.items()}
    totals = {k: Decimal(0) for k in nums}
    records, issues, seen = [], [], {}
    for row_number, row in enumerate(table[header_row:], start=header_row + 1):
        if all(v is None or str(v).strip() == '' for v in row):
            continue
        values, row_issues, provenance = {}, [], {}
        for field, index in indices.items():
            raw = row[index] if index < len(row) else None
            # Source cell address without depending on openpyxl for CSV use.
            n, column = index + 1, ''
            while n:
                n, r = divmod(n - 1, 26)
                column = chr(65 + r) + column
            provenance[field] = f'{sheet + "!" if sheet else ""}{column}{row_number}'
            if raw is None or str(raw).strip() == '':
                values[field] = None
                if field in required:
                    row_issues.append(f'{field}: required value missing')
                elif field in nums:
                    row_issues.append(f'{field}: blank numeric value remains unknown')
                continue
            try:
                if isinstance(raw, str) and raw.startswith('='):
                    raise ValueError('Formula requires independently verified value')
                if field in nums:
                    value = numeric(raw)
                    values[field] = str(value)
                    totals[field] += value
                elif field in dates:
                    values[field] = iso(raw)
                    if not start <= values[field] <= end:
                        row_issues.append(f'{field}: date outside period')
                else:
                    values[field] = str(raw)
            except (ValueError, InvalidOperation) as exc:
                values[field] = None
                row_issues.append(f'{field}: {exc}')
        signature = json.dumps(values, sort_keys=True)
        if signature in seen:
            row_issues.append(f'Possible duplicate of source row {seen[signature]}; retained')
        else:
            seen[signature] = row_number
        record = {'source_row': row_number, 'source_cells': provenance, 'values': values, 'issues': row_issues}
        records.append(record)
        issues.extend({'row': row_number, 'issue': issue} for issue in row_issues)
    controls = mapping.get('control_totals', {})
    if not isinstance(controls, dict) or any(k not in nums for k in controls):
        raise ValueError('control_totals must reference numeric fields')
    tolerance = numeric(mapping.get('tolerance', '0.01'))
    if tolerance < 0:
        raise ValueError('Negative tolerance')
    differences = {k: totals[k] - numeric(v) for k, v in controls.items()}
    issues.extend({'row': None, 'issue': f'Control total mismatch: {k}', 'difference': str(v)} for k, v in differences.items() if abs(v) > tolerance)
    if not records:
        issues.append({'row': None, 'issue': 'No nonempty data rows'})
    return {'context': context, 'source': {'filename': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'sheet': sheet, 'header_row': header_row},
            'records': records, 'totals': {k: str(v) for k, v in totals.items()},
            'control_differences': {k: str(v) for k, v in differences.items()}, 'issues': issues,
            'review_status': 'needs_review' if issues else 'ready_for_review',
            'limitation': 'Technical parsing only. Advisor must confirm classification, cost completeness, tax/basis, source totals and client identity before conclusions.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('path')
    parser.add_argument('--mapping', required=True)
    args = parser.parse_args()
    try:
        with open(args.mapping, encoding='utf-8') as f:
            mapping = json.load(f)
        print(json.dumps(normalize(args.path, mapping), indent=2))
    except (ValueError, TypeError, OSError, InvalidOperation) as exc:
        print(json.dumps({'error': str(exc)}), file=sys.stderr)
        sys.exit(2)



