"""Offline regression cases; fixtures are fictional and never sent to a CRM."""
import copy
import csv
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import campaign_tools as c


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.r = c.template('fictional-client', 'test-campaign')
        self.item = {'item_id': 'post_01_facebook', 'post_id': 'post_01', 'client_id': 'fictional-client',
                     'platform': 'facebook', 'content': 'A clear offer, a useful next step.\nWhat would you change?',
                     'angle': 'clarity', 'destination_url': 'https://www.python.org/about/?ref=campaign#intro',
                     'tracking_enabled': True, 'utm_source': 'facebook', 'utm_content': 'post_01',
                     'scheduled_at': '', 'editorial_status': 'reviewed', 'approval_status': 'pending',
                     'media_required': False, 'media': [], 'source_refs': []}
        self.r['items'] = [self.item]

    def errors(self): return c.validate(self.r)[0]

    def test_valid_draft(self): self.assertEqual([], self.errors())
    def test_client_isolation(self):
        self.item['client_id'] = 'other'; self.assertTrue(self.errors())
    def test_media_isolation(self):
        self.item['media'] = [{'client_id': 'other', 'kind': 'image', 'filename': 'a.png', 'url': ''}]
        self.assertTrue(self.errors())
    def test_duplicate_item_ids(self):
        self.r['items'].append(copy.deepcopy(self.item)); self.assertTrue(self.errors())
    def test_unreviewed_copy(self):
        self.item['editorial_status'] = 'draft'; self.assertTrue(self.errors())
    def test_placeholder(self):
        self.item['content'] = 'Serving [Town]'; self.assertTrue(self.errors())
    def test_query_and_fragment_survive_tracking(self):
        self.item['destination_url'] += '?unused'
        url = urlsplit(c.tracked_url(self.r, self.item)); query = parse_qs(url.query)
        self.assertEqual(query['ref'], ['campaign']); self.assertEqual(query['utm_source'], ['facebook'])
        self.assertEqual(url.fragment, 'intro?unused')
    def test_utm_replacement_no_duplicates(self):
        self.item['destination_url'] = 'https://www.python.org/?utm_source=old&utm_source=older&ref=1'
        q = parse_qs(urlsplit(c.tracked_url(self.r, self.item)).query)
        self.assertEqual(q['utm_source'], ['facebook']); self.assertEqual(q['ref'], ['1'])
    def test_source_matches_platform(self):
        self.item['utm_source'] = 'linkedin'; self.assertTrue(self.errors())
    def test_local_media_url_rejected(self):
        self.item['media'] = [{'client_id': 'fictional-client', 'kind': 'image', 'url': 'sandbox:/image.png'}]
        self.assertTrue(self.errors())
    def test_no_mixed_media(self):
        self.item['media'] = [{'client_id': 'fictional-client', 'kind': k, 'url': ''} for k in ['video', 'gif']]
        self.assertTrue(self.errors())
    def test_advanced_type_rejected(self):
        self.item['post_type'] = 'reel'; self.assertTrue(self.errors())
    def test_missing_filename_not_called_generated(self):
        self.item['media_required'] = True
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'export'; report = c.export(self.r, out)
            checklist = json.loads((out/'media-checklist.json').read_text())
            self.assertEqual(checklist[0]['media_status'], 'missing_required_media')
            self.assertTrue(any('missing' in w for w in report['warnings']))
    def test_csv_roundtrip_and_draft_dates(self):
        self.item['content'] = 'He said "clear", not "clever".\nUseful café advice.'
        self.item['scheduled_at'] = '2099-05-01T14:00:00+00:00'
        with tempfile.TemporaryDirectory() as tmp:
            report = c.export(self.r, Path(tmp)/'out')
            with (Path(tmp)/'out'/report['files'][0]).open(encoding='utf-8-sig', newline='') as f:
                reader = csv.DictReader(f); rows = list(reader); self.assertEqual(reader.fieldnames, c.HEADERS)
            self.assertTrue(rows[0]['content'].startswith(self.item['content']))
            self.assertEqual(rows[0][c.HEADERS[0]], '')
    def test_batches_platforms_and_manual_items(self):
        self.r['items'] = []
        for n in range(91):
            item = copy.deepcopy(self.item); item['item_id'] = f'post_{n}_facebook'; self.r['items'].append(item)
        for platform in ['linkedin', 'alignable']:
            item = copy.deepcopy(self.item); item.update(item_id='post_'+platform, platform=platform, utm_source=platform)
            self.r['items'].append(item)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'export'; report = c.export(self.r, out)
            self.assertEqual(report['csv_rows'], 92); self.assertEqual(report['item_count'], 93)
            self.assertEqual(len(report['files']), 3)
            checklist = json.loads((out/'media-checklist.json').read_text())
            self.assertEqual(checklist[90]['spreadsheet_row'], 2)
            self.assertTrue(checklist[90]['csv_file'].endswith('facebook_02.csv'))
            for name in report['files']:
                with (out/name).open(encoding='utf-8-sig') as f: self.assertLessEqual(len(list(csv.DictReader(f))), 90)
    def test_existing_directory_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError): c.export(self.r, tmp)
    def test_invalid_input_creates_no_package(self):
        self.item['client_id'] = 'wrong'
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'out'
            with self.assertRaises(ValueError): c.export(self.r, out)
            self.assertFalse(out.exists())
    def test_scheduling_requires_approval_timezone(self):
        self.item['scheduled_at'] = '2099-05-01T14:00:00+00:00'
        self.assertTrue(c.validate(self.r, scheduled=True)[0])
    def test_schedule_conversion(self):
        self.r.update(timezone='America/New_York', timezone_confirmed=True)
        self.item.update(approval_status='approved', scheduled_at='2099-05-01T14:00:00+00:00')
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.assertEqual(c.schedule_value(self.r, self.item, now), '2099-05-01 10:00:00')
    def test_past_schedule(self):
        self.r.update(timezone='UTC', timezone_confirmed=True)
        self.item.update(approval_status='approved', scheduled_at='2020-01-01T12:00:00+00:00')
        self.assertTrue(c.validate(self.r, scheduled=True)[0])
    def test_dst_ambiguous_schedule_rejected(self):
        self.r.update(timezone='America/New_York', timezone_confirmed=True)
        self.item.update(approval_status='approved', scheduled_at='2026-11-01T01:30:00-04:00')
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            c.schedule_value(self.r, self.item, datetime(2026, 10, 1, tzinfo=timezone.utc))
    def test_duplicate_report_not_self_matching(self):
        history = copy.deepcopy(self.r); history['items'][0]['item_id'] = 'old_01'
        result = c.freshness(self.r, history)
        self.assertEqual(result['matches'][0]['matches'], [{'source': 'history', 'item_id': 'old_01'}])
    def test_history_client_mismatch(self):
        with self.assertRaises(ValueError): c.freshness(self.r, {'client_id': 'other', 'items': []})
    def test_no_automatic_publication_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = c.export(self.r, Path(tmp)/'out')
            self.assertEqual(report['ghl_import'], 'not_tested'); self.assertEqual(report['publication'], 'not_executed')


if __name__ == '__main__': unittest.main()
