"""Offline campaign records and Basic GHL draft handoffs. No network or CRM writes."""
import argparse
import csv
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

HEADERS = ['postAtSpecificTime (YYYY-MM-DD HH:mm:ss)', 'content', 'link (OGmetaUrl)', 'imageUrls', 'gifUrl', 'videoUrls']
SUPPORTED = {'facebook', 'linkedin'}
IDENTIFIER = re.compile(r'^[a-z0-9][a-z0-9_-]{0,79}$')
PLACEHOLDER = re.compile(r'\[(?:insert|town|link|url|name|price|date|placeholder)[^\]]*\]|\{\{.+?\}\}', re.I)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def template(client, campaign):
    return {'schema_version': '1.0', 'client_id': client, 'campaign_id': campaign,
            'record_version': 1, 'updated_at': None, 'brand_profile_ref': '',
            'objective': '', 'audience': {'status': 'hypothesis', 'description': '', 'source_refs': []},
            'offer': {}, 'cta': {}, 'timezone': '', 'timezone_confirmed': False,
            'tracking': {'utm_medium': 'organic_social', 'utm_campaign': campaign},
            'items': [], 'history_refs': [], 'performance': [], 'change_log': []}


def valid_url(url):
    try:
        p = urlsplit(url)
        return (p.scheme == 'https' and bool(p.hostname) and not p.username and not p.password
                and p.hostname not in {'localhost', 'example.com', 'example.org', 'example.net'}
                and not p.hostname.endswith(('.invalid', '.test', '.localhost'))
                and not any(c.isspace() for c in url))
    except (ValueError, TypeError):
        return False


def tracked_url(record, item):
    url = item.get('destination_url', '')
    if not url or not item.get('tracking_enabled', False):
        return url
    p = urlsplit(url)
    values = {'utm_source': item['utm_source'], 'utm_medium': record['tracking']['utm_medium'],
              'utm_campaign': record['tracking']['utm_campaign'], 'utm_content': item['utm_content']}
    query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k not in values]
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(query + list(values.items())), p.fragment))


def schedule_value(record, item, now):
    if record.get('timezone_confirmed') is not True:
        raise ValueError('destination timezone is not confirmed')
    zone = ZoneInfo(record['timezone'])
    value = datetime.fromisoformat(item['scheduled_at'].replace('Z', '+00:00'))
    if value.tzinfo is None:
        raise ValueError('scheduled_at needs an explicit UTC offset')
    if value.astimezone(timezone.utc) <= now + timedelta(minutes=10):
        raise ValueError('scheduled_at needs more than 10 minutes of future buffer')
    local = value.astimezone(zone)
    if local.replace(fold=0).utcoffset() != local.replace(fold=1).utcoffset():
        raise ValueError('DST-ambiguous local schedule cannot be represented safely in CSV')
    return local.strftime('%Y-%m-%d %H:%M:%S')


def validate(record, scheduled=False, now=None):
    errors, warnings = [], []
    now = now or datetime.now(timezone.utc)
    if not isinstance(record, dict):
        return ['record must be an object'], []
    for key in ['client_id', 'campaign_id']:
        if not isinstance(record.get(key), str) or not IDENTIFIER.fullmatch(record[key]):
            errors.append(key + ': invalid identifier')
    if record.get('schema_version') != '1.0':
        errors.append('unsupported schema_version')
    if type(record.get('record_version')) is not int or record['record_version'] < 1:
        errors.append('record_version must be a positive integer')
    items = record.get('items')
    if not isinstance(items, list):
        return errors + ['items must be an array'], warnings
    if not items:
        warnings.append('empty campaign; no content to export')
    seen = set()
    for n, item in enumerate(items):
        prefix = 'item ' + str(n + 1) + ': '
        if not isinstance(item, dict):
            errors.append(prefix + 'must be an object'); continue
        for key in ['item_id', 'post_id', 'platform']:
            if not isinstance(item.get(key), str) or not IDENTIFIER.fullmatch(item[key]):
                errors.append(prefix + key + ' is invalid')
        identity = item.get('item_id')
        if isinstance(identity, str):
            if identity in seen: errors.append(prefix + 'duplicate item_id')
            seen.add(identity)
        if item.get('client_id') != record.get('client_id'):
            errors.append(prefix + 'client mismatch')
        content = item.get('content')
        if not isinstance(content, str) or not content.strip():
            errors.append(prefix + 'blank content')
        elif PLACEHOLDER.search(content):
            errors.append(prefix + 'unresolved copy placeholder')
        if item.get('editorial_status') != 'reviewed':
            errors.append(prefix + 'copy has not been editorially reviewed')
        if item.get('approval_status') not in {'pending', 'approved'}:
            errors.append(prefix + 'invalid approval_status')
        if item.get('platform') not in SUPPORTED:
            warnings.append(prefix + 'manual-channel handoff only: ' + str(item.get('platform')))
        if item.get('post_type', 'post') != 'post':
            errors.append(prefix + 'only basic feed posts are supported')
        url = item.get('destination_url', '')
        if not isinstance(url, str) or (url and not valid_url(url)):
            errors.append(prefix + 'invalid destination HTTPS URL')
        if type(item.get('tracking_enabled', False)) is not bool:
            errors.append(prefix + 'tracking_enabled must be boolean')
        if item.get('tracking_enabled'):
            tracking = record.get('tracking', {})
            if not url: errors.append(prefix + 'tracking needs a destination URL')
            for key in ['utm_medium', 'utm_campaign']:
                if not isinstance(tracking, dict) or not isinstance(tracking.get(key), str) or not tracking[key].strip():
                    errors.append(prefix + 'missing ' + key)
            for key in ['utm_source', 'utm_content']:
                if not isinstance(item.get(key), str) or not item[key].strip():
                    errors.append(prefix + 'missing ' + key)
            if item.get('utm_source') != item.get('platform'):
                errors.append(prefix + 'utm_source does not match platform')
            if isinstance(content, str) and isinstance(url, str) and url and url.split('?')[0].split('#')[0] in content:
                errors.append(prefix + 'remove destination from caption; exporter appends tracked URL')
        media = item.get('media', [])
        if not isinstance(media, list):
            errors.append(prefix + 'media must be an array'); media = []
        if len(media) > 1:
            errors.append(prefix + 'basic exporter supports one media asset per item')
        if item.get('media_required') and not media:
            warnings.append(prefix + 'required media missing; text-only draft')
            if scheduled: errors.append(prefix + 'required media missing for scheduled export')
        for asset in media:
            if not isinstance(asset, dict):
                errors.append(prefix + 'media asset must be an object'); continue
            if asset.get('client_id') != record.get('client_id'):
                errors.append(prefix + 'media client mismatch')
            if asset.get('kind') not in {'image', 'video', 'gif'}:
                errors.append(prefix + 'invalid media kind')
            media_url = asset.get('url', '')
            if not isinstance(media_url, str) or (media_url and not valid_url(media_url)):
                errors.append(prefix + 'invalid media HTTPS URL')
            if not media_url:
                warnings.append(prefix + 'media URL missing; attach file manually')
                if scheduled: errors.append(prefix + 'media URL missing for scheduled export')
            else:
                warnings.append(prefix + 'media accessibility/type/dimensions unverified offline')
        if scheduled and item.get('platform') in SUPPORTED:
            if item.get('approval_status') != 'approved':
                errors.append(prefix + 'scheduled export needs recorded copy approval')
            try:
                schedule_value(record, item, now)
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                errors.append(prefix + 'invalid schedule: ' + str(exc))
    return errors, warnings


def fingerprint(text):
    normalized = re.sub(r'\W+', ' ', text.casefold()).strip()
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def freshness(record, history=None):
    history = history or {'client_id': record['client_id'], 'items': []}
    if history.get('client_id') != record.get('client_id'):
        raise ValueError('history belongs to another client')
    seen, matches = {}, []
    for source, items in [('history', history.get('items', [])), ('current', record['items'])]:
        for item in items:
            fp = fingerprint(item['content'])
            if source == 'current' and fp in seen:
                matches.append({'item_id': item['item_id'], 'matches': list(seen[fp]), 'kind': 'exact_normalized_text'})
            seen.setdefault(fp, []).append({'source': source, 'item_id': item['item_id']})
    return {'scope': 'provided records only; exact normalized text, not semantic review', 'matches': matches}


def export(record, out, scheduled=False):
    now = datetime.now(timezone.utc)
    errors, warnings = validate(record, scheduled, now)
    if errors: raise ValueError('; '.join(errors))
    if not record['items']: raise ValueError('no content to export')
    out = Path(out)
    if out.exists(): raise ValueError('output directory already exists; use a new versioned directory')
    groups, checklist = {}, []
    for item in record['items']:
        url = tracked_url(record, item)
        content = item['content'].rstrip()
        if url and url not in content: content += '\n\n' + url
        row = dict.fromkeys(HEADERS, '')
        row['content'] = content
        if scheduled and item['platform'] in SUPPORTED:
            row[HEADERS[0]] = schedule_value(record, item, now)
        assets = item.get('media', [])
        if assets and assets[0].get('url'):
            row[{'image': 'imageUrls', 'video': 'videoUrls', 'gif': 'gifUrl'}[assets[0]['kind']]] = assets[0]['url']
        entry = {'item_id': item['item_id'], 'post_id': item['post_id'], 'client_id': record['client_id'],
                 'platform': item['platform'], 'content': content, 'destination_url': url, 'media': assets,
                 'media_status': 'url_unverified' if assets and assets[0].get('url') else ('manual_attachment_required' if assets else ('missing_required_media' if item.get('media_required') else 'not_requested')),
                 'approval_status': item['approval_status'], 'delivery': 'csv' if item['platform'] in SUPPORTED else 'manual'}
        if item['platform'] in SUPPORTED:
            index = len(groups.get(item['platform'], []))
            entry['csv_file'] = f'{record["campaign_id"]}_{item["platform"]}_{index // 90 + 1:02d}.csv'
            entry['spreadsheet_row'] = index % 90 + 2
        checklist.append(entry)
        if item['platform'] in SUPPORTED: groups.setdefault(item['platform'], []).append(row)
    out.mkdir(parents=True)
    files = []
    for platform, rows in sorted(groups.items()):
        for start in range(0, len(rows), 90):
            name = f'{record["campaign_id"]}_{platform}_{start // 90 + 1:02d}.csv'
            with (out/name).open('w', encoding='utf-8-sig', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=HEADERS); writer.writeheader(); writer.writerows(rows[start:start+90])
            files.append(name)
    (out/'media-checklist.json').write_text(json.dumps(checklist, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    report = {'status': 'offline_checks_passed', 'mode': 'scheduled_times_prepared' if scheduled else 'draft_import',
              'client_id': record['client_id'], 'campaign_id': record['campaign_id'], 'item_count': len(checklist),
              'csv_rows': sum(map(len, groups.values())), 'files': files, 'warnings': warnings,
              'freshness': freshness(record), 'media_fetch': 'not_performed', 'ghl_import': 'not_tested',
              'publication': 'not_executed', 'generated_at': now.isoformat()}
    (out/'validation-report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    init = subs.add_parser('init'); init.add_argument('--client', required=True); init.add_argument('--campaign', required=True); init.add_argument('--out', required=True)
    for name in ['validate', 'export', 'freshness']:
        sub = subs.add_parser(name); sub.add_argument('record')
        if name == 'export': sub.add_argument('--out', required=True); sub.add_argument('--scheduled', action='store_true')
        if name == 'freshness': sub.add_argument('--history')
    args = parser.parse_args()
    try:
        if args.command == 'init':
            result = template(args.client, args.campaign)
            errors, _ = validate(result)
            if errors: raise ValueError('; '.join(errors))
            with Path(args.out).open('x', encoding='utf-8') as f: json.dump(result, f, indent=2)
            result = {'status': 'blank_draft_record_created', 'path': args.out}
        else:
            record = read(args.record)
            if args.command == 'validate':
                errors, warnings = validate(record); result = {'errors': errors, 'warnings': warnings}
                print(json.dumps(result, indent=2)); return 1 if errors else 0
            if args.command == 'freshness': result = freshness(record, read(args.history) if args.history else None)
            if args.command == 'export': result = export(record, args.out, args.scheduled)
        print(json.dumps(result, indent=2)); return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)})); return 1


if __name__ == '__main__':
    sys.exit(main())
