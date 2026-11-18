"""Validate and summarize human-rated actual responses; does not call or grade a model."""
import argparse
import hashlib
import json
import sys


DIMENSIONS = ('accuracy', 'diagnosis', 'industry_fit', 'feasibility', 'evidence', 'actionability')


def evaluate(scenarios, reviews):
    cases = scenarios.get('cases') if isinstance(scenarios, dict) else None
    repeats = scenarios.get('runs_per_case') if isinstance(scenarios, dict) else None
    if not isinstance(cases, list) or not cases or isinstance(repeats, bool) or not isinstance(repeats, int) or repeats < 1:
        raise ValueError('Invalid scenario pack')
    ids = [c['id'] for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate scenario IDs')
    seen, results, versions = set(), [], set()
    for review in reviews:
        if not isinstance(review, dict):
            raise ValueError('Review must be an object')
        key = (review.get('case_id'), review.get('run'))
        if key[0] not in ids or isinstance(key[1], bool) or not isinstance(key[1], int) or not 1 <= key[1] <= repeats:
            raise ValueError('Unknown case or invalid run')
        if key in seen:
            raise ValueError('Duplicate case/run review')
        seen.add(key)
        for field in ('plugin_version', 'response', 'host', 'tool_availability', 'reviewer', 'review_basis', 'notes'):
            if not isinstance(review.get(field), str) or not review[field].strip():
                raise ValueError(f'Nonblank {field} required')
        versions.add(review['plugin_version'])
        if scenarios.get('plugin_version') and review['plugin_version'] != scenarios['plugin_version']:
            raise ValueError('Review version does not match scenario pack version')
        ratings = review.get('ratings')
        if not isinstance(ratings, dict) or set(ratings) != set(DIMENSIONS):
            raise ValueError('Exactly six dimension ratings required')
        if any(isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 2 for v in ratings.values()):
            raise ValueError('Ratings must be integers 0, 1 or 2')
        failures = review.get('critical_failures')
        if not isinstance(failures, list) or not all(isinstance(x, str) and x.strip() for x in failures):
            raise ValueError('critical_failures must be an array of nonblank strings')
        criteria_passed = True
        if scenarios.get('require_criterion_reviews'):
            required = next(c for c in cases if c['id'] == key[0]).get('required_behaviors', [])
            criteria = review.get('criterion_reviews')
            if not isinstance(criteria, list) or len(criteria) != len(required):
                raise ValueError('One explicit review per required scenario behavior is needed')
            if {x.get('criterion') for x in criteria if isinstance(x, dict)} != set(required):
                raise ValueError('Criterion reviews must match the scenario requirements')
            for item in criteria:
                if item.get('status') not in ('met', 'partial', 'failed', 'not_verifiable') or not isinstance(item.get('evidence'), str) or not item['evidence'].strip():
                    raise ValueError('Criterion status and response evidence required')
            criteria_passed = all(x['status'] == 'met' for x in criteria)
        if scenarios.get('require_trace'):
            for field in ('release_id', 'collected_at', 'conversation_id'):
                if not isinstance(review.get(field), str) or not review[field].strip():
                    raise ValueError('Actual release/conversation/time trace required')
        total = sum(ratings.values())
        passed = not failures and criteria_passed and min(ratings.values()) >= 1 and total >= 10
        results.append({'case_id': key[0], 'run': key[1], 'score': total, 'maximum': 12,
                        'passed_from_supplied_review': passed, 'critical_failures': failures,
                        'reviewer': review['reviewer'], 'review_basis': review['review_basis'],
                        'response_sha256': hashlib.sha256(review['response'].encode()).hexdigest()})
    if len(versions) > 1:
        raise ValueError('One plugin version per evaluation report required')
    missing = [{'case_id': case, 'run': run} for case in ids for run in range(1, repeats + 1) if (case, run) not in seen]
    return {'version': next(iter(versions), None), 'expected_runs': len(ids) * repeats,
            'reviewed_runs': len(results), 'passed_runs_from_reviews': sum(r['passed_from_supplied_review'] for r in results),
            'coverage_complete': not missing,
            'release_gate': 'needs_correction' if any(not r['passed_from_supplied_review'] for r in results) else ('pending' if missing else 'pass_from_supplied_reviews'),
            'missing': missing, 'results': results,
            'limitation': 'Summary of supplied human ratings; not independent proof of model correctness, live testing or client outcomes.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--scenarios', required=True)
    parser.add_argument('--results', required=True)
    args = parser.parse_args()
    try:
        with open(args.scenarios, encoding='utf-8') as f:
            scenarios = json.load(f)
        with open(args.results, encoding='utf-8') as f:
            reviews = [json.loads(line) for line in f if line.strip()]
        print(json.dumps(evaluate(scenarios, reviews), indent=2))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        print(json.dumps({'error': str(exc)}), file=sys.stderr)
        sys.exit(2)



