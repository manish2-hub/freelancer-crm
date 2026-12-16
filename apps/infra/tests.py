import json
import threading
from datetime import timedelta
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.clients.models import Client
from apps.expenses.models import Expense
from apps.maintenance.models import MaintenanceContract
from apps.payments.models import Payment
from apps.projects.models import Project

from . import tasks
from .models import AlertLog, Command, Credential, ProjectInfra, Renewal, VaultAccessLog
from .services import backup, crypto, radar, vault_auth

from cryptography.fernet import Fernet

PIN = 'correct-horse-9'
TEST_KEY = Fernet.generate_key().decode()


@override_settings(VAULT_KEYS=[TEST_KEY])
class Base(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('tester', password='pw12345!')
        self.client.force_login(self.user)
        self.c = Client.objects.create(name='Acme Owner', company_name='Acme', phone='9999999999')
        self.infra = ProjectInfra.objects.create(client=self.c, name='Acme HR', site_url='http://127.0.0.1:1',
                                                 server_ip='10.0.0.5', github_url='https://github.com/x/y')
        Command.objects.create(infra=self.infra, label='Restart', command='sudo systemctl restart gunicorn')


class CryptoVaultTests(Base):
    def test_roundtrip_and_ciphertext_differs(self):
        tok = crypto.encrypt('S3cret!')
        self.assertNotIn('S3cret', tok)
        self.assertEqual(crypto.decrypt(tok), 'S3cret!')

    def test_rotation_keeps_old_data_readable(self):
        from cryptography.fernet import Fernet
        old, new = Fernet.generate_key().decode(), Fernet.generate_key().decode()
        with override_settings(VAULT_KEYS=[old]):
            tok = crypto.encrypt('abc')
        with override_settings(VAULT_KEYS=[new, old]):
            self.assertEqual(crypto.decrypt(tok), 'abc')
            self.assertEqual(crypto.decrypt(crypto.rotate(tok)), 'abc')

    def test_secret_never_plaintext_in_db(self):
        cred = Credential(infra=self.infra, kind='root_password', label='root')
        cred.set_secret('hunter2-root')
        cred.save()
        raw = Credential.objects.values_list('encrypted_value', flat=True).get(pk=cred.pk)
        self.assertNotIn('hunter2', raw)

    def test_reveal_requires_unlock_then_works_and_is_logged(self):
        vault_auth.set_pin(self.user, PIN)
        cred = Credential(infra=self.infra, kind='db_password', label='db'); cred.set_secret('dbpass'); cred.save()
        r = self.client.post(f'/infra/vault/credential/{cred.pk}/reveal/')
        self.assertEqual(r.status_code, 403)
        bad = self.client.post('/infra/vault/unlock/', json.dumps({'pin': 'nope'}), content_type='application/json')
        self.assertEqual(bad.status_code, 403)
        ok = self.client.post('/infra/vault/unlock/', json.dumps({'pin': PIN}), content_type='application/json')
        self.assertEqual(ok.status_code, 200)
        r = self.client.post(f'/infra/vault/credential/{cred.pk}/reveal/')
        self.assertEqual(r.json()['value'], 'dbpass')
        self.assertIn('no-store', r['Cache-Control'])
        self.assertTrue(VaultAccessLog.objects.filter(action='reveal', credential=cred).exists())

    def test_lockout_after_five_failures(self):
        vault_auth.set_pin(self.user, PIN)
        for _ in range(5):
            self.client.post('/infra/vault/unlock/', json.dumps({'pin': 'x'}), content_type='application/json')
        r = self.client.post('/infra/vault/unlock/', json.dumps({'pin': PIN}), content_type='application/json')
        self.assertEqual(r.status_code, 403)
        self.assertIn('Too many', r.json()['message'])

    def test_totp_required_when_enabled(self):
        import pyotp
        vault_auth.set_pin(self.user, PIN)
        secret, _ = vault_auth.start_totp_setup(self.user)
        self.assertTrue(vault_auth.confirm_totp(self.user, pyotp.TOTP(secret).now()))
        r = self.client.post('/infra/vault/unlock/', json.dumps({'pin': PIN}), content_type='application/json')
        self.assertEqual(r.status_code, 403)
        r = self.client.post('/infra/vault/unlock/', json.dumps({'pin': PIN, 'totp': pyotp.TOTP(secret).now()}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)

    def test_api_and_palette_never_leak_secrets(self):
        cred = Credential(infra=self.infra, kind='root_password', label='root'); cred.set_secret('TOPSECRET123'); cred.save()
        for url in ('/infra/api/v1/infra/', f'/infra/api/v1/infra/{self.infra.pk}/', '/infra/palette.json',
                    f'/infra/{self.infra.pk}/drawer/', '/infra/vault/'):
            body = self.client.get(url).content.decode()
            self.assertNotIn('TOPSECRET123', body, url)
            self.assertNotIn(cred.encrypted_value, body, url)


class PagesTests(Base):
    def test_all_pages_render(self):
        Renewal.objects.create(kind='domain', title='acme.in', client=self.c, expiry_date=timezone.now().date() + timedelta(days=10), cost=800)
        for name in ('center', 'create', 'vault', 'radar', 'renewal_create', 'finance', 'backup', 'print_sheet'):
            from django.urls import reverse
            r = self.client.get(reverse(f'infra:{name}'))
            self.assertEqual(r.status_code, 200, name)
        self.assertEqual(self.client.get(f'/infra/{self.infra.pk}/edit/').status_code, 200)
        self.assertEqual(self.client.get('/dashboard/').status_code, 200)
        self.assertIn(b'manifest', self.client.get('/dashboard/').content)
        self.assertEqual(self.client.get('/manifest.webmanifest').status_code, 200)
        self.assertEqual(self.client.get('/sw.js').status_code, 200)

    def test_login_required(self):
        self.client.logout()
        for url in ('/infra/', '/infra/vault/', '/infra/palette.json', '/infra/api/v1/infra/'):
            self.assertIn(self.client.get(url).status_code, (302, 401, 403), url)

    def test_command_add_returns_drawer(self):
        r = self.client.post(f'/infra/{self.infra.pk}/commands/add/', {'label': 'Logs', 'command': 'journalctl -u app'}, follow=True)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'journalctl -u app')

    def test_totp_page_has_qr_when_unlocked(self):
        vault_auth.set_pin(self.user, PIN)
        self.client.post('/infra/vault/unlock/', json.dumps({'pin': PIN}), content_type='application/json')
        r = self.client.get('/infra/vault/2fa/')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'data:image/svg+xml')


class RadarFinanceTests(Base):
    def test_levels_and_amc_merge(self):
        t = timezone.now().date()
        Renewal.objects.create(kind='domain', title='d1', expiry_date=t + timedelta(days=5))
        Renewal.objects.create(kind='vps', title='v1', expiry_date=t + timedelta(days=20))
        Renewal.objects.create(kind='ssl', title='s1', expiry_date=t + timedelta(days=90))
        Renewal.objects.create(kind='domain', title='old', expiry_date=t - timedelta(days=2))
        MaintenanceContract.objects.create(client=self.c, contract_name='AMC', monthly_cost=1000, yearly_cost=12000,
                                           start_date=t, renewal_date=t + timedelta(days=200))
        items, summary = radar.build_radar()
        self.assertEqual(summary, {'expired': 1, 'red': 1, 'amber': 1, 'green': 2})
        self.assertEqual(items[0]['title'], 'old')

    def test_finance_net_profit(self):
        t = timezone.now().date()
        p = Project.objects.create(project_name='P', client=self.c, service_type='web_development', start_date=t, project_cost=100000)
        Payment.objects.create(project=p, amount=60000, payment_type='advance', status='completed', payment_date=t)
        Expense.objects.create(title='VPS', category='vps_hosting', amount=5000, expense_date=t, project=p)
        Renewal.objects.create(kind='vps', title='vps', client=self.c, expiry_date=t + timedelta(days=100), cost=Decimal('1200'), cycle_months=12)
        r = self.client.get('/infra/api/v1/finance/')
        d = r.json()
        self.assertEqual(d['revenue'], 60000.0)
        self.assertEqual(d['net_profit'], 55000.0)
        self.assertEqual(d['pending'], 40000.0)
        self.assertEqual(d['clients'][0]['net'], 60000 - 5000 - 1200)


class _H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path == '/ok' else 503); self.end_headers(); self.wfile.write(b'x')
    def log_message(self, *a): pass


class MonitorTests(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.srv = HTTPServer(('127.0.0.1', 0), _H)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); super().tearDownClass()

    @override_settings(ALERT_EMAILS=['me@example.com'], EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_down_alert_then_recovery(self):
        self.infra.site_url = f'http://127.0.0.1:{self.port}/bad'; self.infra.save()
        tasks.check_all_sites()                       # failure 1: not yet "down"
        tasks.check_all_sites()                       # failure 2: down + alert
        self.infra.refresh_from_db()
        self.assertEqual(self.infra.last_status, 'down')
        self.assertEqual(len([m for m in mail.outbox if 'SITE DOWN' in m.subject]), 1)
        tasks.check_all_sites()                       # still down within 6h: no duplicate alert
        self.assertEqual(len([m for m in mail.outbox if 'SITE DOWN' in m.subject]), 1)
        self.infra.site_url = f'http://127.0.0.1:{self.port}/ok'; self.infra.save()
        tasks.check_all_sites()
        self.infra.refresh_from_db()
        self.assertEqual(self.infra.last_status, 'up')
        self.assertTrue(any('RECOVERED' in m.subject for m in mail.outbox))
        self.assertTrue(AlertLog.objects.filter(channel='email', success=True).exists())

    @override_settings(ALERT_EMAILS=['me@example.com'], EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_expiry_alert_fires_once_per_threshold(self):
        Renewal.objects.create(kind='domain', title='acme.in', expiry_date=timezone.now().date() + timedelta(days=6))
        self.assertEqual(tasks.expiry_alerts(), 1)
        self.assertEqual(tasks.expiry_alerts(), 0)
        self.assertIn('acme.in', mail.outbox[0].body)


class BackupTests(Base):
    def test_backup_has_no_secrets_and_builds_pdf_zip(self):
        cred = Credential(infra=self.infra, kind='root_password', label='root'); cred.set_secret('ZZZ-SECRET'); cred.save()
        md = backup.build_markdown()
        self.assertIn('Acme HR', md); self.assertIn('systemctl restart gunicorn', md)
        self.assertNotIn('ZZZ-SECRET', md); self.assertNotIn(cred.encrypted_value, md)
        self.assertTrue(backup.build_pdf().startswith(b'%PDF'))
        r = self.client.get('/infra/backup/download/zip/')
        self.assertEqual(r['Content-Type'], 'application/zip')
        import io, zipfile
        names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
        self.assertEqual(sorted(n.rsplit('.', 1)[1] for n in names), ['md', 'pdf'])


class VaultAddFlowTests(Base):
    def _unlock(self):
        vault_auth.set_pin(self.user, PIN)
        self.client.post('/infra/vault/unlock/', json.dumps({'pin': PIN}), content_type='application/json')

    def test_add_secret_with_project_picker(self):
        self._unlock()
        page = self.client.get('/infra/vault/add/')
        self.assertContains(page, 'name="infra"')
        r = self.client.post('/infra/vault/add/', {'infra': self.infra.pk, 'kind': 'root_password', 'label': 'root',
                                                   'username': 'root', 'secret': 'P@ss-123'})
        self.assertEqual(r.status_code, 302)
        cred = Credential.objects.get()
        self.assertEqual(cred.get_secret(), 'P@ss-123')
        self.assertEqual(cred.infra, self.infra)

    def test_add_requires_unlock_and_project(self):
        self.assertEqual(self.client.get('/infra/vault/add/').status_code, 302)
        self._unlock()
        ProjectInfra.objects.all().delete()
        self.assertEqual(self.client.get('/infra/vault/add/').status_code, 302)

    def test_vault_page_shows_add_button(self):
        vault_auth.set_pin(self.user, PIN)
        self.assertContains(self.client.get('/infra/vault/'), 'Add secret')


class ClientIPTests(Base):
    def test_ip_from_proxy_header_is_logged(self):
        vault_auth.set_pin(self.user, PIN)
        self.client.post('/infra/vault/unlock/', json.dumps({'pin': PIN}), content_type='application/json',
                         HTTP_X_FORWARDED_FOR='203.0.113.7, 10.0.0.1')
        self.assertEqual(VaultAccessLog.objects.filter(action='unlock').first().ip_address, '203.0.113.7')
