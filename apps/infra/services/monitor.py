"""Uptime + SSL checks."""
import socket
import ssl
import time
from datetime import datetime, timezone as dt_tz
from urllib.parse import urlparse

import requests
from django.utils import timezone

from ..models import MonitorCheck, ProjectInfra

TIMEOUT = 15
DOWN_AFTER_FAILURES = 2  # avoid alerting on a single network blip


def ssl_expiry(hostname, port=443):
    ctx = ssl.create_default_context()
    with socket.create_connection((hostname, port), timeout=TIMEOUT) as sock:
        with ctx.wrap_socket(sock, server_hostname=hostname) as tls:
            cert = tls.getpeercert()
    return datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z').replace(tzinfo=dt_tz.utc).date()


def check_site(infra: ProjectInfra):
    """Run one check, persist it, update the snapshot. Returns dict with state transition info."""
    prev_status = infra.last_status
    url = infra.site_url
    is_up, code, ms, err = False, None, None, ''
    try:
        start = time.monotonic()
        r = requests.get(url, timeout=TIMEOUT, allow_redirects=True,
                         headers={'User-Agent': 'FreelancerCRM-Monitor/1.0'})
        ms = int((time.monotonic() - start) * 1000)
        code = r.status_code
        is_up = code < 500   # 401/403/404 still means the server is alive
        if not is_up:
            err = f'HTTP {code}'
    except requests.exceptions.SSLError as e:
        err = f'SSL error: {str(e)[:200]}'
    except requests.exceptions.RequestException as e:
        err = f'{type(e).__name__}: {str(e)[:200]}'

    ssl_date = infra.ssl_expires_at
    parsed = urlparse(url)
    if parsed.scheme == 'https' and parsed.hostname:
        try:
            ssl_date = ssl_expiry(parsed.hostname, parsed.port or 443)
        except Exception:  # SSL info is best-effort; uptime result still stands
            pass

    MonitorCheck.objects.create(infra=infra, is_up=is_up, status_code=code, response_ms=ms, error=err)

    infra.last_checked_at = timezone.now()
    infra.last_response_ms = ms
    infra.ssl_expires_at = ssl_date
    infra.consecutive_failures = 0 if is_up else infra.consecutive_failures + 1
    if is_up:
        infra.last_status = 'up'
    elif infra.consecutive_failures >= DOWN_AFTER_FAILURES or prev_status != 'up':
        infra.last_status = 'down'
    infra.save(update_fields=['last_checked_at', 'last_response_ms', 'ssl_expires_at',
                              'consecutive_failures', 'last_status'])
    return {'infra': infra, 'is_up': is_up, 'error': err, 'prev': prev_status, 'now': infra.last_status}


def prune_old_checks(days=30):
    cutoff = timezone.now() - timezone.timedelta(days=days)
    return MonitorCheck.objects.filter(checked_at__lt=cutoff).delete()[0]


def uptime_percent(infra, days=7):
    since = timezone.now() - timezone.timedelta(days=days)
    qs = infra.checks.filter(checked_at__gte=since)
    total = qs.count()
    if not total:
        return None
    return round(qs.filter(is_up=True).count() * 100 / total, 2)
