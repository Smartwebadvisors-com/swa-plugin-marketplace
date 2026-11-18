"""Collect actual responses through an explicitly configured, authorized runner. No fake fallback."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def collect(suite, command, output, version, release, selected=None, runs=3, timeout=90):
    if not isinstance(command, list) or not command or not all(isinstance(x, str) and x for x in command):
        raise ValueError('Explicit trusted runner command array required; no default inference service')
    if suite.get('plugin_version') != version:
        raise ValueError('Suite/plugin version mismatch')
    if not isinstance(release, str) or not release.strip():
        raise ValueError('Observed release ID required')
    if type(runs) is not int or runs < 1 or runs > suite['runs_per_case']:
        raise ValueError('Invalid run count')
    ids = {x['id'] for x in suite['cases']}
    if selected and set(selected) - ids:
        raise ValueError('Unknown selected scenario')
    # Never overwrite prior actual results.
    with Path(output).open('x', encoding='utf-8') as stream:
        for case in suite['cases']:
            if selected and case['id'] not in selected:
                continue
            for run in range(1, runs + 1):
                request = {'case_id': case['id'], 'run': run, 'prompt': case['prompt'],
                           'plugin_version': version, 'release_id': release,
                           'isolation': 'fresh conversation required', 'data_status': 'hypothetical scenario'}
                response = subprocess.run(command, input=json.dumps(request), capture_output=True, text=True,
                                          timeout=timeout, check=True)
                value = json.loads(response.stdout)
                for field in ('response', 'actual_plugin_version', 'actual_release_id', 'host', 'tool_availability', 'conversation_id'):
                    if not isinstance(value.get(field), str) or not value[field].strip():
                        raise ValueError(f'Runner omitted actual {field}')
                if value['actual_plugin_version'] != version or value['actual_release_id'] != release:
                    raise ValueError('Runner did not use the requested plugin release')
                item = {**value, 'case_id': case['id'], 'run': run, 'plugin_version': version,
                        'release_id': release, 'prompt': case['prompt'],
                        'collected_at': datetime.now(timezone.utc).isoformat(),
                        'response_sha256': hashlib.sha256(value['response'].encode()).hexdigest(),
                        'review_status': 'pending human criterion review'}
                stream.write(json.dumps(item) + '\n');stream.flush()
    return {'status': 'responses_collected_not_graded', 'output': str(output)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--suite', required=True)
    parser.add_argument('--runner-command', required=True, help='JSON array; never a shell string')
    parser.add_argument('--output', required=True)
    parser.add_argument('--plugin-version', required=True)
    parser.add_argument('--release-id', required=True)
    parser.add_argument('--case', action='append')
    parser.add_argument('--runs', type=int, default=3)
    args = parser.parse_args()
    try:
        suite = json.loads(Path(args.suite).read_text())
        print(json.dumps(collect(suite, json.loads(args.runner_command), args.output, args.plugin_version,
                                 args.release_id, args.case, args.runs)))
    except (ValueError, TypeError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({'error': str(exc), 'status': 'blocked_or_partial; no synthetic response fallback'}), file=sys.stderr)
        sys.exit(2)
