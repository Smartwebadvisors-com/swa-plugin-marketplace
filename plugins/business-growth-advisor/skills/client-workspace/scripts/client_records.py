"""Isolated, version-protected local client records; no claim of cloud persistence."""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bga_runtime.record_schema import LIST_FIELDS, PATCH_FIELDS, normalize_record, validate_patch

LISTS = tuple(k for k in LIST_FIELDS if k != 'decisions')
ALLOWED = PATCH_FIELDS


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def validate_payload(payload):
    validate_patch(payload)


def validate_record(record, client_id):
    normalize_record(record, strict=True, expected_client=client_id)


def record_path(root, client_id):
    if not isinstance(client_id, str) or len(client_id) > 64 or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', client_id):
        raise ValueError('Invalid client ID')
    root = Path(root).absolute()
    for ancestor in [root, *root.parents]:
        if ancestor.is_symlink():
            raise ValueError('Symlink record directory is not allowed')
    # Keep all client data outside plugin source and installed package directories.
    for ancestor in [root, *root.parents]:
        if (ancestor / 'plugin.json').is_file() or (ancestor / '.codex-plugin/plugin.json').is_file():
            raise ValueError('Client records must be outside plugin source')
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = root / f'{client_id}.json'
    if target.is_symlink():
        raise ValueError('Symlink record is not allowed')
    return target


def read(root, client_id):
    target = record_path(root, client_id)
    with target.open(encoding='utf-8') as source:
        record = json.load(source)
    return normalize_record(record, strict=True, expected_client=client_id)


def write(root, client_id, payload, create=False, expected_version=None):
    validate_payload(payload)
    if create and 'decision' in payload:
        raise ValueError('Append decisions using a versioned update after creation')
    if not create and (isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1):
        raise ValueError('Valid expected_version required')
    target = record_path(root, client_id)
    lock = target.with_suffix('.lock')
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise ValueError('Record locked: inspect active writer; do not force overwrite')
    temp_name = None
    try:
        os.write(descriptor, str(os.getpid()).encode())
        os.close(descriptor)
        if create:
            if target.exists():
                raise ValueError('Record already exists')
            now = timestamp()
            record = {'schema_version': 2, 'client_id': client_id, 'version': 1,
                      'created_at': now, 'updated_at': now, 'profile': {}, 'next_review': None,
                      'decisions': [], **{key: [] for key in LISTS}, 'intake': {}, 'meeting': {}, 'plan': {}, 'extensions': {}}
        else:
            record = read(root, client_id)
            if record['version'] != expected_version:
                raise ValueError('Version conflict: read latest record and reconcile before retrying')
            record['version'] += 1
            record['updated_at'] = timestamp()
        for key, value in payload.items():
            if key == 'profile':
                record['profile'].update(value)
            elif key == 'decision':
                record['decisions'].append({**value, 'recorded_at': timestamp(), 'record_version': record['version']})
            else:
                record[key] = value
        record['profile'].setdefault('mode', 'owner')
        record = normalize_record(record, strict=True, expected_client=client_id)
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=target.parent, delete=False) as temp:
            temp_name = temp.name
            os.chmod(temp_name, 0o600)
            json.dump(record, temp, indent=2, allow_nan=False)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp_name, target)
        temp_name = None
        return record
    finally:
        if temp_name is not None:
            Path(temp_name).unlink(missing_ok=True)
        lock.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root')
    parser.add_argument('command', choices=('create', 'read', 'update'))
    parser.add_argument('client_id')
    parser.add_argument('--expected-version', type=int)
    args = parser.parse_args()
    try:
        if args.command == 'read':
            result = read(args.root, args.client_id)
        else:
            result = write(args.root, args.client_id, json.load(sys.stdin), args.command == 'create', args.expected_version)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, TypeError, OSError) as exc:
        print(json.dumps({'error': str(exc)}), file=sys.stderr)
        sys.exit(2)



