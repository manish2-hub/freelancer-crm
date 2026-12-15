"""Celery tasks. Also callable directly (see management command `run_checks`)."""
from celery import shared_task
from django.utils import timezone

from .models import ProjectInfra, Renewal
from .services import alerts, monitor, radar

ALERT_REPEAT_HOURS = 6      # re-alert while a site stays down
SSL_ALERT_DAYS = (14, 7, 3, 1)


@shared_task
def check_all_sites():
    """Every 15 min: ping all monitored sites, alert on down/recovery/SSL expiry."""
    summary = {'checked': 0, 'down': 0}
    for infra in ProjectInfra.objects.filter(monitor_enabled=True).exclude(site_url=''):
        res = monitor.check_site(infra)
        infra.refresh_from_db()
        summary['checked'] += 1
        now = timezone.now()

        if infra.last_status == 'down':
            summary['down'] += 1
            due = (not infra.last_alert_at or
                   (now - infra.last_alert_at).total_seconds() > ALERT_REPEAT_HOURS * 3600 or
                   res['prev'] != 'down')
            if due:
                alerts.notify(f'SITE DOWN: {infra.name}',
                              f'{infra.site_url} is not responding.\nReason: {res["error"] or "unknown"}\n'
                              f'Client: {infra.client.display_name}\nServer: {infra.server_ip or "-"}')
                infra.last_alert_at = now
                infra.save(update_fields=['last_alert_at'])
        elif res['prev'] == 'down' and infra.last_status == 'up':
            alerts.notify(f'RECOVERED: {infra.name}', f'{infra.site_url} is back online.')

        d = infra.ssl_days_left
        if d is not None and d in SSL_ALERT_DAYS:
            alerts.notify(f'SSL expiring in {d} day(s): {infra.name}',
                          f'Certificate for {infra.site_url} expires on {infra.ssl_expires_at}.')
    monitor.prune_old_checks()
    return summary


@shared_task
def expiry_alerts():
    """Daily: alert once per threshold crossing for domain/VPS/AMC renewals."""
    thresholds = [(0, '0'), (7, '7'), (15, '15'), (30, '30')]
    lines = []
    for r in Renewal.objects.filter(is_active=True):
        d = r.days_left
        lvl = next((lab for lim, lab in thresholds if d <= lim), '')
        if lvl and r.last_alert_level != lvl:
            when = 'EXPIRED' if d < 0 else f'in {d} day(s)'
            lines.append(f'- {r.get_kind_display()}: {r.title} ({r.client or "-"}) expires {when} [{r.expiry_date}]')
            r.last_alert_level = lvl
            r.save(update_fields=['last_alert_level'])
    items, _ = radar.build_radar()
    for i in items:
        if i['source'] == 'amc' and i['days'] in (30, 15, 7, 1, 0):
            lines.append(f'- AMC: {i["title"]} ({i["client"]}) renews in {i["days"]} day(s) [{i["date"]}]')
    if lines:
        alerts.notify('Expiry radar: action needed', '\n'.join(lines))
    return len(lines)
