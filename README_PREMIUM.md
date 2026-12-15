# Premium DevOps layer (added on top of your existing CRM)

Kept your Django + templates app; added a new `apps/infra` module, dark glass UI, PWA and a REST API.

## Setup
```bash
pip install -r requirements/base.txt
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"   # put in .env as VAULT_KEYS
python manage.py migrate            # adds only the new infra_* tables; your data is untouched
python manage.py runserver
```
Production (`DEBUG=False`) refuses to start the vault without `VAULT_KEYS`.

## Background jobs
```bash
celery -A config worker -l info
celery -A config beat -l info       # site checks every 15 min, expiry alerts daily 09:00 IST
```
No Redis/Celery? Use cron instead: `python manage.py run_checks --expiry`

## Alerts
- Email: set `ALERT_EMAILS` + the SMTP vars already in `.env`.
- WhatsApp: Meta WhatsApp Cloud API → `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_TO`.
  (Note: free-form messages only deliver inside the 24h customer-service window; for guaranteed delivery create an approved template.)
- A site is marked down after 2 consecutive failures; repeat alert every 6h; recovery alert is sent.

## Vault security model
- Fernet (AES-128-CBC + HMAC-SHA256) with keys from `VAULT_KEYS` (rotatable: put new key first).
- Reveal/copy needs Master PIN (+ TOTP if enabled); unlock lasts 5 min; 5 wrong tries = 15 min lockout.
- Every unlock/reveal/copy is logged. Secrets are excluded from API, palette, backups and Django admin.
- Clipboard is cleared 30 s after copying a secret (browser limitation: works only while the tab is open; it retries when you return to the tab).

## Google Drive sync
1. Google Cloud → create a service account, download JSON, enable Drive API.
2. Create a Drive folder, share it with the service account email (Editor).
3. Set `GDRIVE_SERVICE_ACCOUNT_FILE` and `GDRIVE_FOLDER_ID`.

## Pages
`/infra/` Command Center · `/infra/vault/` · `/infra/radar/` · `/infra/finance/` · `/infra/backup/` · `Ctrl+K` palette anywhere.

## API (for Next.js / Flutter later)
`POST /api/token/` (JWT) → `/infra/api/v1/infra/`, `/infra/api/v1/renewals/`, `/infra/api/v1/radar/`, `/infra/api/v1/finance/`.

## Tests
`python manage.py test apps.infra`
