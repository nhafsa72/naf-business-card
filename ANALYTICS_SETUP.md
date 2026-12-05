# Private visitor dashboard

Open https://naf-business-card.streamlit.app/?page=analytics and sign in with
your admin password. The existing `?page=admin` editor also shows the dashboard.
There is no public dashboard link or public visitor counter.

## Activate in Streamlit Cloud

In the app's Settings > Secrets, preserve any existing settings. Set a long,
random `admin_password` at the TOP level (before any `[section]` headings).
Use at least 16 characters, preferably 24+ random characters. Never commit
your actual password or token, and never put them in the public frontend.

```toml
admin_password = "YOUR-LONG-RANDOM-PRIVATE-PASSWORD"

[github]
repository = "nhafsa72/naf-business-card"
branch = "main"
token = "YOUR-FINE-GRAINED-GITHUB-TOKEN"
```

The token needs access to this repository with Contents read/write. The
separate `analytics` branch has been prepared for counters so visits do not
create commits on the deployed `main` branch. A missing file is created on
the first successful visit. No separate analytics account is required.

Optionally use an independent random encryption secret (recommended):

```toml
[analytics]
enabled = true
branch = "analytics"
encryption_secret = "YOUR-SEPARATE-LONG-RANDOM-ENCRYPTION-SECRET"
```

Without that override, encryption uses `admin_password`. Keep the original
encryption secret safe: changing it makes old totals unreadable. If rotating
the login password later, first set `analytics.encryption_secret` to the OLD
password so the analytics encryption key remains unchanged. Do not delete
the encrypted file to resolve an error. To pause collection, set enabled=false.

An optional `analytics.repository` / `analytics.token` can direct encrypted
storage to a private repository. Create the configured branch there first.

## Confirm tracking works

1. Save Secrets and let the app restart.
2. Open the PUBLIC card in an incognito window, then click Collection,
   Instagram, directions or calendar. A visit is counted once for a new
   Streamlit session; reruns caused by clicks do not add visits.
3. Open `?page=analytics` in your regular browser, sign in and select Today.
   Click Refresh visitor totals. Verify the visit increased. A zero before
   any record exists does not prove that token/branch access is correct.
4. Admin previews are excluded. An already authenticated admin session is
   excluded from tracking even if it opens the public view. Incognito keeps
   your verification visit separate from your admin session.

## What the numbers mean

- Visits: new public app sessions, NOT distinct human visitors. Refreshes,
  return visits and reconnects may count again. Bots can count too. No
  device fingerprints, IPs or persistent visitor IDs are collected.
- Action clicks: social links, save-contact, products, QR downloads,
  directions, calendar, email, copy-link, and tab navigation. A click does
  not prove a download, message, saved contact or purchase completed.
- Dates use America/Chicago, including daylight saving, for Dallas events.
- Daily totals are stored durably in an authenticated encrypted JSON file.
  Random action hashes are kept for seven days to prevent double counts on
  retries; each day's recent hash list is capped at 5,000. Totals remain.
- Public repositories can reveal that an encrypted file changed and when,
  but cannot directly display its counts without the secret. Use a private
  repository if commit timing itself needs to stay private.
- No historical visits can be reconstructed. This installation found no
  legacy `data/analytics.json` in the main branch; old plaintext counters
  are not imported or created.
- GitHub is a small-business, low-volume storage solution: per-event writes
  may be delayed, rate limited or fail under heavy traffic. Counts are
  approximate. Public card rendering continues when tracking fails.

## Validation

Run `python -m unittest discover -s tests` and
`node --check frontend/script.js`. Tests cover encrypted roundtrips,
deduplication, concurrent-update retries, corrupted data protection,
disabled/missing setup, Dallas reporting, exports and admin login gating.
