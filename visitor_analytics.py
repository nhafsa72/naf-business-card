"""Private encrypted daily totals. No IPs, device fingerprints or customer data."""
import base64
import csv
import hashlib
import io
import json
import secrets
from datetime import datetime, timedelta
from functools import lru_cache
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet, InvalidToken

EVENTS = ('view', 'social', 'contact', 'product', 'qr', 'directions', 'calendar',
          'email', 'copy', 'collection', 'order_info', 'contact_page')
LABELS = {'view': 'Card visits', 'social': 'Social / Instagram clicks',
          'contact': 'Save contact clicks', 'product': 'Product clicks',
          'qr': 'QR download clicks', 'directions': 'Get directions clicks',
          'calendar': 'Calendar download clicks', 'email': 'Email clicks',
          'copy': 'Copy link clicks', 'collection': 'Collection tab opens',
          'order_info': 'Order info tab opens', 'contact_page': 'Contact page opens'}
ZONE = ZoneInfo('America/Chicago')


@lru_cache(maxsize=4)
def cipher(secret, salt):
    key = hashlib.scrypt(secret.encode(), salt=salt, n=16384, r=8, p=1, dklen=32)
    return Fernet(base64.urlsafe_b64encode(key))


class Analytics:
    def __init__(self, store):
        self.store = store
        self.repo = getattr(store, 'analytics_repo', store.repo)
        self.token = getattr(store, 'analytics_token', store.token)
        self.branch = getattr(store, 'analytics_branch', 'analytics')
        self.secret = getattr(store, 'analytics_secret', '')
        self.enabled = getattr(store, 'analytics_enabled', True)
        self.url = f'https://api.github.com/repos/{self.repo}/contents/data/visitor-totals.enc.json'

    @property
    def ready(self):
        return bool(self.enabled and self.repo and self.token and len(self.secret) >= 16)

    def request(self, method, payload=None):
        headers = {'Authorization': f'Bearer {self.token}', 'Accept': 'application/vnd.github+json',
                   'User-Agent': 'NAF-private-analytics'}
        url = self.url + ('?' + urlencode({'ref': self.branch}) if method == 'GET' else '')
        raw = json.dumps(payload).encode() if payload is not None else None
        if raw is not None:
            headers['Content-Type'] = 'application/json'
        with urlopen(Request(url, data=raw, headers=headers, method=method), timeout=8) as response:
            return json.load(response)

    def load(self):
        if not self.ready:
            raise ValueError('Analytics setup is incomplete.')
        try:
            obj = self.request('GET')
        except HTTPError as error:
            if error.code == 404:
                # A missing file is expected initially. A bad branch/token fails on first write.
                return {'days': {}, 'started': None}, None
            raise
        envelope = json.loads(base64.b64decode(obj['content']))
        if envelope.get('version') != 1:
            raise ValueError('Unrecognized analytics format.')
        salt = base64.b64decode(envelope['salt'], validate=True)
        data = json.loads(cipher(self.secret, salt).decrypt(envelope['ciphertext'].encode()))
        if not isinstance(data.get('days'), dict):
            raise ValueError('Invalid analytics totals.')
        return data, obj['sha']

    def count(self, event, event_id=None):
        if not self.ready or event not in EVENTS:
            return False
        # Event IDs identify actions only, not people; persist hashes for retry deduplication.
        if event_id is None:
            event_id = secrets.token_hex(16)
        if not isinstance(event_id, str) or not 1 <= len(event_id) <= 160:
            return False
        digest = hashlib.sha256((event + ':' + event_id).encode()).hexdigest()
        for attempt in range(4):
            try:
                data, sha = self.load()
                day = datetime.now(ZONE).date().isoformat()
                bucket = data['days'].setdefault(day, {'counts': {}, 'actions': []})
                if digest in bucket['actions']:
                    return True
                bucket['counts'][event] = int(bucket['counts'].get(event, 0)) + 1
                bucket['actions'] = (bucket['actions'] + [digest])[-5000:]
                data['started'] = data.get('started') or day
                # Keep daily totals; only recent days need action IDs to deduplicate retries.
                cutoff = (datetime.now(ZONE).date() - timedelta(days=7)).isoformat()
                for date, value in data['days'].items():
                    if date < cutoff:
                        value['actions'] = []
                salt = secrets.token_bytes(16)
                envelope = {'version': 1, 'salt': base64.b64encode(salt).decode(),
                            'ciphertext': cipher(self.secret, salt).encrypt(json.dumps(data).encode()).decode()}
                payload = {'message': 'Update encrypted visitor totals', 'branch': self.branch,
                           'content': base64.b64encode(json.dumps(envelope).encode()).decode()}
                if sha:
                    payload['sha'] = sha
                self.request('PUT', payload)
                return True
            except HTTPError as error:
                if error.code not in (409, 422):
                    return False
            except (URLError, TimeoutError, ValueError, KeyError, TypeError, InvalidToken):
                return False
        return False


def report(data, days=None, today=None):
    today = today or datetime.now(ZONE).date()
    cutoff = (today - timedelta(days=days - 1)).isoformat() if days else '0000-00-00'
    rows = []
    for day, bucket in sorted(data.get('days', {}).items()):
        if cutoff <= day <= today.isoformat():
            rows.append({'Date (Dallas time)': day, **{k: int(bucket.get('counts', {}).get(k, 0)) for k in EVENTS}})
    totals = {key: sum(row[key] for row in rows) for key in EVENTS}
    return rows, totals


def csv_totals(rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=['Date (Dallas time)', *EVENTS])
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def analytics_panel(st, store):
    st.subheader('Private visitor dashboard')
    st.caption('Visible only after admin sign-in. Visits count new app sessions, not exact unique people. '
               'Refreshes, repeat visits, bots and blocked callbacks can affect totals. Your admin preview is excluded.')
    tracker = Analytics(store)
    if not tracker.ready:
        st.info('Tracking is not active yet. Add admin_password and GitHub storage settings in Streamlit Secrets. '
                'The password must be at least 16 characters. See ANALYTICS_SETUP.md in your repository.')
        return
    st.button('Refresh visitor totals', key='refresh_visitor_totals')
    try:
        data, _ = tracker.load()
    except (HTTPError, URLError, TimeoutError, ValueError, KeyError, TypeError, InvalidToken):
        st.error('Could not read private totals. Check the token, analytics branch and encryption secret. '
                 'If the secret changed, restore the original; existing totals have not been overwritten.')
        return
    period = st.selectbox('Show activity for', ['Last 7 days', 'Today', 'Last 30 days', 'All time'])
    days = {'Today': 1, 'Last 7 days': 7, 'Last 30 days': 30, 'All time': None}[period]
    rows, totals = report(data, days)
    _, all_totals = report(data)
    cols = st.columns(3)
    cols[0].metric('All-time visits', all_totals['view'])
    cols[1].metric('Visits in selected period', totals['view'])
    cols[2].metric('Action clicks in selected period', sum(v for k, v in totals.items() if k != 'view'))
    if data.get('started'):
        st.caption('Tracking began ' + data['started'] + '. Dates use America/Chicago (Dallas time).')
    else:
        st.info('No visits saved yet. After setup, open the public card in another browser, then refresh here. '
                'A zero here alone does not confirm that storage permissions are working.')
    if rows:
        start = datetime.fromisoformat(rows[0]['Date (Dallas time)']).date()
        end = datetime.now(ZONE).date()
        by_day = {row['Date (Dallas time)']: row['view'] for row in rows}
        dates = [(start + timedelta(days=i)).isoformat() for i in range((end-start).days+1)]
        st.line_chart({'Date': dates, 'Visits': [by_day.get(day, 0) for day in dates]}, x='Date', y='Visits')
        st.dataframe([{'Action': LABELS[key], 'Count': value} for key, value in totals.items() if key != 'view'],
                     hide_index=True, use_container_width=True)
        st.dataframe(rows[::-1], hide_index=True, use_container_width=True)
    st.download_button('Download activity CSV', csv_totals(rows), 'NAF-private-activity.csv', 'text/csv')
    st.caption('Only encrypted daily totals and short-lived action hashes are stored. No customer names, '
               'IP addresses, locations or persistent visitor identifiers are collected. Clicks indicate '
               'button use, not confirmed messages, saved contacts or completed purchases.')
