"""Email + WhatsApp (Meta WhatsApp Cloud API) alerts. Every send is logged in AlertLog."""
import requests
from django.conf import settings
from django.core.mail import send_mail

from ..models import AlertLog


def send_email(subject, body):
    to = [e for e in getattr(settings, 'ALERT_EMAILS', []) if e]
    if not to:
        return False, 'ALERT_EMAILS not configured'
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, to, fail_silently=False)
        return True, 'sent'
    except Exception as e:
        return False, str(e)[:290]


def send_whatsapp(body):
    token = getattr(settings, 'WHATSAPP_TOKEN', '')
    phone_id = getattr(settings, 'WHATSAPP_PHONE_ID', '')
    to = getattr(settings, 'WHATSAPP_TO', '')
    if not (token and phone_id and to):
        return False, 'WhatsApp not configured'
    try:
        r = requests.post(
            f'https://graph.facebook.com/v20.0/{phone_id}/messages',
            headers={'Authorization': f'Bearer {token}'},
            json={'messaging_product': 'whatsapp', 'to': to, 'type': 'text',
                  'text': {'body': body[:4000]}},
            timeout=15,
        )
        if r.ok:
            return True, 'sent'
        return False, f'HTTP {r.status_code}: {r.text[:250]}'
    except requests.RequestException as e:
        return False, str(e)[:290]


def notify(subject, body):
    """Send via all configured channels, log each."""
    results = []
    for channel, fn in (('email', lambda: send_email(subject, body)),
                        ('whatsapp', lambda: send_whatsapp(f'*{subject}*\n{body}'))):
        ok, detail = fn()
        if detail in ('ALERT_EMAILS not configured', 'WhatsApp not configured'):
            continue  # channel not set up: don't log noise
        AlertLog.objects.create(channel=channel, subject=subject[:200], body=body, success=ok, detail=detail)
        results.append((channel, ok))
    return results
