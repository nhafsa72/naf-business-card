import base64
import copy
import json
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError

from cryptography.fernet import InvalidToken
from visitor_analytics import Analytics, report, csv_totals


def store(**kwargs):
    values = dict(repo='owner/repo', token='test-token', analytics_secret='random-test-password-123456789')
    values.update(kwargs)
    return SimpleNamespace(**values)


class MemoryAPI:
    def __init__(self):
        self.content = None
        self.version = 0
        self.conflict = False

    def request(self, method, payload=None):
        if method == 'GET':
            if self.content is None:
                raise HTTPError('test', 404, 'missing', {}, None)
            return {'content': self.content, 'sha': str(self.version)}
        if self.conflict:
            self.conflict = False
            raise HTTPError('test', 409, 'conflict', {}, None)
        assert payload.get('sha') == (str(self.version) if self.content else None)
        self.content = payload['content']
        self.version += 1


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.tracker = Analytics(store())
        self.api = MemoryAPI()
        self.tracker.request = self.api.request

    def test_encrypted_roundtrip_and_action_dedup(self):
        self.assertTrue(self.tracker.count('view', 'session-one'))
        self.assertTrue(self.tracker.count('view', 'session-one'))
        self.assertTrue(self.tracker.count('directions', 'click-two'))
        data, _ = self.tracker.load()
        _, totals = report(data)
        self.assertEqual(totals['view'], 1)
        self.assertEqual(totals['directions'], 1)
        envelope = json.loads(base64.b64decode(self.api.content))
        self.assertEqual(set(envelope), {'version', 'salt', 'ciphertext'})
        self.assertNotIn('session-one', json.dumps(envelope))
        self.assertNotIn('counts', json.dumps(envelope))

    def test_concurrent_conflict_retries_without_extra_counts(self):
        self.api.conflict = True
        self.assertTrue(self.tracker.count('view', 'one'))
        data, _ = self.tracker.load()
        self.assertEqual(report(data)[1]['view'], 1)

    def test_wrong_key_never_overwrites_saved_data(self):
        self.tracker.count('view', 'one')
        original = self.api.content
        other = Analytics(store(analytics_secret='different-test-secret-12345'))
        other.request = self.api.request
        self.assertFalse(other.count('view', 'two'))
        self.assertEqual(original, self.api.content)
        with self.assertRaises(InvalidToken):
            other.load()

    def test_missing_disabled_and_invalid_event_do_not_write(self):
        for config in [store(analytics_secret=''), store(analytics_enabled=False), store(token='')]:
            tracker = Analytics(config)
            tracker.request = lambda *args: self.fail('must not call GitHub')
            self.assertFalse(tracker.count('view'))
        self.assertFalse(self.tracker.count('arbitrary-counter', 'one'))
        self.assertFalse(self.tracker.count('view', 'x' * 161))
        self.assertIsNone(self.api.content)

    def test_reports_and_csv_have_same_columns_and_date_filter(self):
        data = {'days': {'2026-12-04': {'counts': {'view': 2}},
                         '2026-12-05': {'counts': {'view': 3, 'calendar': 1}}}}
        rows, totals = report(data, 1, date(2026, 12, 5))
        self.assertEqual(totals['view'], 3)
        self.assertEqual(len(rows), 1)
        self.assertIn('calendar', csv_totals(rows).splitlines()[0])
        self.assertIn('2026-12-05', csv_totals(rows))

    def test_permission_failure_returns_false(self):
        def denied(*args):
            raise HTTPError('test', 403, 'denied', {}, None)
        self.tracker.request = denied
        self.assertFalse(self.tracker.count('view', 'one'))

    def test_admin_login_gates_dashboard(self):
        import app
        class Form:
            def __enter__(self): return self
            def __exit__(self, *args): pass
        class FakeUI:
            session_state = {}
            query_params = {'page': 'analytics'}
            def title(self, *args): pass
            def form(self, *args): return Form()
            def text_input(self, *args, **kwargs): return ''
            def form_submit_button(self, *args): return False
        with patch.object(app, 'analytics_panel') as panel:
            app.render_admin(FakeUI(), store(), {'admin_password': 'test-password-at-least-16'})
            panel.assert_not_called()


if __name__ == '__main__':
    unittest.main()
