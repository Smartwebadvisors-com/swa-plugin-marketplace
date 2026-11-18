"""One portable client record contract; lossless v1 read migration and explicit readiness."""
import copy
import json
import math
import re

SCHEMA_VERSION = 2
LIST_FIELDS = ('evidence', 'assumptions', 'diagnosis', 'recommendations', 'actions', 'metrics',
               'experiments', 'decisions', 'sources', 'calculations', 'market_research', 'report_sections')
DICT_FIELDS = ('profile', 'intake', 'meeting', 'plan', 'extensions')
PATCH_FIELDS = (set(LIST_FIELDS) - {'decisions'}) | set(DICT_FIELDS) | {'next_review', 'decision'}
RECOMMENDATION_FIELDS = ('problem', 'evidence', 'change', 'mechanism', 'confidence', 'rationale',
                         'owner', 'timing', 'dependencies', 'one_time_cost', 'recurring_cost',
                         'hours', 'measure', 'baseline', 'target', 'review', 'stop_condition')


def client_key(value):
    if not isinstance(value, str) or len(value) > 64 or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', value):
        raise ValueError('Invalid client_id')
    return value


def check_json(value):
    # Reject nonfinite numbers and unsupported object types before persistence.
    json.dumps(value, allow_nan=False)


def validate_patch(payload):
    if not isinstance(payload, dict) or set(payload) - PATCH_FIELDS:
        raise ValueError('Unknown record fields or nonobject payload')
    check_json(payload)
    for key in LIST_FIELDS:
        if key in payload and (not isinstance(payload[key], list) or not all(isinstance(v, dict) for v in payload[key])):
            raise ValueError(f'{key}: object array required')
    for key in DICT_FIELDS:
        if key in payload and not isinstance(payload[key], dict):
            raise ValueError(f'{key}: object required')
    if 'next_review' in payload and payload['next_review'] is not None and not isinstance(payload['next_review'], dict):
        raise ValueError('next_review must be an object or null')
    if 'decision' in payload:
        decision = payload['decision']
        if not isinstance(decision, dict) or set(decision) - {'decision', 'reason', 'evidence_refs'}:
            raise ValueError('Invalid decision object')
        if any(not isinstance(decision.get(k), str) or not decision[k].strip() for k in ('decision', 'reason')):
            raise ValueError('Decision and reason required')
        if 'evidence_refs' in decision and not isinstance(decision['evidence_refs'], list):
            raise ValueError('evidence_refs must be an array')


def normalize_record(value, strict=False, expected_client=None):
    if not isinstance(value, dict):
        raise ValueError('Record must be an object')
    check_json(value)
    record = copy.deepcopy(value)
    version = record.get('schema_version', 1)
    if type(version) is not int or version not in (1, 2):
        raise ValueError('Unsupported record schema')
    record['schema_version'] = SCHEMA_VERSION
    for key in LIST_FIELDS:
        record.setdefault(key, [])
        if not isinstance(record[key], list) or not all(isinstance(x, dict) for x in record[key]):
            raise ValueError(f'{key}: object array required')
    for key in DICT_FIELDS:
        record.setdefault(key, {})
        if not isinstance(record[key], dict):
            raise ValueError(f'{key}: object required')
    record.setdefault('next_review', None)
    if record['next_review'] is not None and not isinstance(record['next_review'], dict):
        raise ValueError('next_review must be an object or null')
    profile = record['profile']
    if not isinstance(profile.get('business_name'), str) or not profile['business_name'].strip():
        raise ValueError('Nonblank business_name required')
    profile.setdefault('mode', 'owner')
    if profile['mode'] not in ('owner', 'consultant'):
        raise ValueError('mode must be owner or consultant')
    if record.get('client_id') is not None:
        client_key(record['client_id'])
    if expected_client is not None and record.get('client_id') != expected_client:
        raise ValueError('Client identity mismatch')
    if strict:
        client_key(record.get('client_id'))
        if type(record.get('version')) is not int or record['version'] < 1:
            raise ValueError('Positive record version required')
    for key in ('actions', 'metrics', 'calculations', 'sources', 'recommendations'):
        ids = [x['id'] for x in record[key] if x.get('id') is not None]
        if not all(isinstance(x, str) and x.strip() for x in ids) or len(ids) != len(set(ids)):
            raise ValueError(f'{key}: duplicate or invalid IDs')
    return record


def readiness(record):
    r = normalize_record(record)
    gaps = []
    for key in ('industry', 'territory', 'goal', 'period', 'currency', 'constraints'):
        if r['profile'].get(key) in (None, '', {}, []):
            gaps.append({'section': 'profile', 'field': key, 'reason': 'Unknown; ask only if decision-relevant'})
    for index, item in enumerate(r['recommendations']):
        for key in RECOMMENDATION_FIELDS:
            if item.get(key) in (None, '', {}, []):
                gaps.append({'section': f'recommendations[{index}]', 'field': key, 'reason': 'Recommendation field not supplied'})
    for index, item in enumerate(r['metrics']):
        for key in ('name', 'definition', 'source', 'period', 'baseline', 'actual'):
            if item.get(key) in (None, '', {}, []):
                gaps.append({'section': f'metrics[{index}]', 'field': key, 'reason': 'Metric field not supplied'})
    return {'status': 'needs_confirmation' if gaps else 'complete_for_recorded_fields', 'gaps': gaps,
            'limitation': 'Field readiness only; not verification of business facts, diagnosis or strategy.'}
