"""One JSON operation interface for intake, records, imports, calculators and reports."""
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bga_runtime.record_schema import LIST_FIELDS, DICT_FIELDS, normalize_record, readiness, client_key


def module(name, relative):
    spec = importlib.util.spec_from_file_location('bga_' + name, ROOT / relative)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def capability_status():
    return {'python_runtime': True, 'csv': True, 'xlsx': importlib.util.find_spec('openpyxl') is not None,
            'model_families': ['general', 'service', 'food', 'unit_economics'],
            'local_records': True, 'markdown_reports': True,
            'strategic_reports': importlib.util.find_spec('jsonschema') is not None,
            'strategic_pdf': all(importlib.util.find_spec(name) is not None for name in ('jsonschema', 'reportlab')),
            'durable_host_storage': 'Requires an available host storage tool and successful save; not performed by this runtime',
            'research': 'Requires available host browsing or supplied sources',
            'native_remote_tools': False, 'background_monitoring': False}


def intake(request):
    answers = request.get('answers')
    if not isinstance(answers, dict):
        raise ValueError('answers object required')
    allowed = {'business_name', 'industry', 'territory', 'goal', 'timeframe', 'period', 'currency',
               'challenge', 'business_model', 'constraints', 'capacity', 'offers', 'tools', 'mode'}
    if set(answers) - allowed:
        raise ValueError('Unknown intake fields')
    key = client_key(request.get('client_id'))
    if request.get('record') is not None:
        record = normalize_record(request['record'], expected_client=key)
    else:
        record = normalize_record({'client_id': key, 'profile': {'business_name': answers.get('business_name')}})
    record['profile'].update(copy.deepcopy(answers))
    record['intake'].update({'status': 'draft', 'answer_source': 'user supplied; not independently verified'})
    record = normalize_record(record, expected_client=key)
    questions = []
    for field, question in [('industry', 'What business type and operating model are we assessing?'),
                            ('territory', 'Where and through which territory or channels does the business operate?'),
                            ('goal', 'What outcome matters most and over what timeframe?'),
                            ('challenge', 'What specific problem and prior attempts should we investigate?'),
                            ('constraints', 'What cash, time, staffing and capacity constraints must the plan respect?')]:
        if record['profile'].get(field) in (None, '', [], {}):
            questions.append({'field': field, 'question': question})
    return {'record': record, 'next_questions': questions[:5], 'readiness': readiness(record),
            'save_status': 'not saved; use save and then durable host storage when available'}


def append_unique(items, item):
    if any(x.get('id') == item.get('id') for x in items):
        raise ValueError('Duplicate record item ID; review instead of silently overwriting')
    items.append(item)


def calculate(request):
    record = normalize_record(request.get('record'))
    inputs = request.get('input')
    if not isinstance(inputs, dict):
        raise ValueError('input model object required')
    key = record.get('client_id')
    client_key(key)
    if inputs.get('client_id') != key:
        raise ValueError('Model/client identity mismatch')
    for field in ('currency', 'period'):
        if not isinstance(inputs.get(field), str) or not inputs[field].strip():
            raise ValueError(f'Explicit model {field} required')
        expected = record['profile'].get(field)
        if expected and inputs.get(field) != expected:
            exception = request.get('context_exception')
            if not isinstance(exception, dict) or not isinstance(exception.get(field), str) or not exception[field].strip():
                raise ValueError(f'Model {field} differs from client record; explicit documented context_exception required')
    name = inputs.get('model')
    general = module('models', 'skills/financial-modeling/scripts/models.py')
    food = module('food_models', 'skills/financial-modeling/scripts/food_models.py')
    if name in general.MODELS:
        output = general.calculate(inputs)
    elif name in food.MODELS:
        output = food.calculate(inputs)
    elif name in ('service_quote', 'job_variance', 'retainer_capacity'):
        output = module('service_models', 'skills/financial-modeling/scripts/service_models.py').calculate(inputs)
    elif name == 'unit_economics':
        raw = module('unit_economics', 'skills/pricing-profitability/scripts/unit_economics.py').calculate(inputs)
        output = {'context': {x: inputs.get(x) for x in ('client_id', 'currency', 'period')}, 'results': raw}
    else:
        raise ValueError('Unknown model')
    # Normalize Decimal output into the same JSON representation as calculator CLIs.
    output = json.loads(json.dumps(output, default=general.encode, allow_nan=False))
    source_refs = request.get('source_refs', [])
    if not isinstance(source_refs, list) or not all(isinstance(x, str) for x in source_refs):
        raise ValueError('source_refs must be a string array')
    known = {x.get('id') for x in record['sources']} | {x.get('id') for x in record['evidence']}
    if any(x not in known for x in source_refs):
        raise ValueError('Unknown source reference')
    lookup = {x['id']: x for x in [*record['sources'], *record['evidence']] if x.get('id')}
    if inputs.get('evidence_status') == 'actual':
        if not source_refs:
            raise ValueError('Actual-input calculations require linked source records; use a labeled scenario for unverified inputs')
        for ref in source_refs:
            item = lookup[ref]
            source = lookup.get(item.get('source'), item)
            status = source.get('review_status', source.get('status'))
            if status not in ('reviewed', 'verified', 'owner_reported', 'owner-provided actual'):
                raise ValueError('Actual-input calculation source is not reviewed; reconcile it or use an explicit scenario')
    calc_id = request.get('calculation_id')
    if not isinstance(calc_id, str) or not calc_id.strip():
        raise ValueError('calculation_id required')
    status = inputs.get('evidence_status', 'scenario')
    entry = {'id': calc_id, 'model': name, 'label': request.get('label', name),
             'input': copy.deepcopy(inputs), 'output': output, 'source_refs': source_refs,
             'evidence_status': status,
             'limitations': request.get('limitations', 'Inputs are supplied assumptions unless independently verified; arithmetic is not business validation.'),
             'context_exception': request.get('context_exception')}
    append_unique(record['calculations'], entry)
    if not source_refs:
        record['assumptions'].append({'assumption': f'Calculation {calc_id} has no linked source records; input status is {status}.'})
    return {'record': normalize_record(record), 'calculation': entry, 'save_status': 'not saved'}


def ingest(request):
    record = normalize_record(request.get('record'))
    mapping = request.get('mapping')
    if not isinstance(mapping, dict) or mapping.get('client_id') != record.get('client_id'):
        raise ValueError('Import mapping/client identity mismatch')
    currency = record['profile'].get('currency')
    if currency and mapping.get('currency') != currency:
        raise ValueError('Import/client currency mismatch')
    normalized = module('normalizer', 'skills/financial-record-intake/scripts/normalize_records.py').normalize(request.get('path'), mapping)
    source_id = 'source-' + normalized['source']['sha256'][:16]
    entry = {'id': source_id, **normalized['source'], 'context': normalized['context'],
             'review_status': normalized['review_status'], 'issues': normalized['issues']}
    append_unique(record['sources'], entry)
    record['evidence'].append({'id': 'evidence-' + source_id, 'finding': 'Imported record totals: ' + json.dumps(normalized['totals']),
                               'status': normalized['review_status'], 'source': source_id,
                               'period': mapping.get('period_start', '') + ' to ' + mapping.get('period_end', '')})
    record['assumptions'].append({'assumption': 'Import parsing is not accounting reconciliation or approval; review issues and source meaning before advice.'})
    return {'record': normalize_record(record), 'normalized': normalized, 'save_status': 'not saved'}


def execute(request):
    if not isinstance(request, dict):
        raise ValueError('Operation object required')
    operation = request.get('operation')
    if operation == 'capabilities':
        return capability_status()
    if operation == 'intake':
        return intake(request)
    if operation == 'validate':
        record = normalize_record(request.get('record'))
        return {'record': record, 'readiness': readiness(record)}
    if operation == 'ingest':
        return ingest(request)
    if operation == 'calculate':
        return calculate(request)
    if operation == 'strategic_report':
        try:
            from bga_runtime import strategic
        except ModuleNotFoundError as exc:
            if exc.name != 'jsonschema':
                raise
            raise ValueError('Strategic reports require jsonschema; install the package server requirements') from exc
        record = normalize_record(request.get('record'))
        key = client_key(record.get('client_id'))
        report = strategic.validate(request.get('report'), key)
        kind = request.get('kind', 'combined')
        edition = request.get('edition', 'consultant')
        result = {'report': report, 'scores': strategic.scores(report),
                  'report_markdown': strategic.markdown(report, kind, edition), 'save_status': 'not saved'}
        if request.get('include_pdf') is True:
            import base64
            try:
                from bga_runtime import strategic_pdf
            except ModuleNotFoundError as exc:
                if exc.name != 'reportlab':
                    raise
                raise ValueError('PDF rendering requires ReportLab; install the package server requirements') from exc
            result['pdf_base64'] = base64.b64encode(strategic_pdf.render(report, kind, edition)).decode('ascii')
        return result
    if operation == 'report':
        record = normalize_record(request.get('record'))
        renderer = module('renderer', 'skills/consulting-deliverables/scripts/render_report.py')
        return {'report_markdown': renderer.render(record, request.get('mode', record['profile'].get('mode', 'owner')), request.get('kind', 'assessment')),
                'record': record, 'readiness': readiness(record), 'save_status': 'not saved'}
    if operation == 'resume':
        store = module('records', 'skills/client-workspace/scripts/client_records.py')
        record = store.read(request.get('root'), request.get('client_id'))
        return {'record': record, 'readiness': readiness(record), 'storage': 'local only; durability requires host storage'}
    if operation == 'save':
        store = module('records', 'skills/client-workspace/scripts/client_records.py')
        record = normalize_record(request.get('record'))
        if request.get('create') is True and (record['decisions'] or record.get('version', 1) != 1):
            raise ValueError('Use host materialization to restore an existing durable record before resume; do not recreate its history/version as a new record')
        patch = {key: record[key] for key in (*[x for x in LIST_FIELDS if x != 'decisions'], *DICT_FIELDS, 'next_review')}
        if request.get('decision') is not None:
            patch['decision'] = request['decision']
        saved = store.write(request.get('root'), record.get('client_id'), patch,
                            create=request.get('create') is True, expected_version=request.get('expected_version'))
        return {'record': saved, 'storage': 'saved locally; not a durable host save', 'local_version': saved['version']}
    raise ValueError('Unknown operation')


if __name__ == '__main__':
    try:
        print(json.dumps(execute(json.load(sys.stdin)), indent=2, allow_nan=False))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        print(json.dumps({'error': str(exc)}), file=sys.stderr)
        sys.exit(2)
