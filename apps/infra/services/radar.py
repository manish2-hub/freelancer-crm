"""Smart Expiry & AMC Radar: merges Renewal rows and MaintenanceContract rows into one timeline."""
from django.utils import timezone

from apps.maintenance.models import MaintenanceContract

from ..models import Renewal

RED, AMBER = 15, 30


def level(days):
    if days < 0:
        return 'expired'
    if days < RED:
        return 'red'
    if days < AMBER:
        return 'amber'
    return 'green'


def build_radar():
    today = timezone.now().date()
    items = []
    for r in Renewal.objects.filter(is_active=True).select_related('client', 'infra'):
        d = (r.expiry_date - today).days
        items.append({
            'source': 'renewal', 'id': r.id, 'kind': r.kind, 'kind_label': r.get_kind_display(),
            'title': r.title, 'client': r.client.display_name if r.client else '',
            'date': r.expiry_date, 'days': d, 'level': level(d), 'cost': r.cost,
        })
    contracts = MaintenanceContract.objects.filter(status__in=['active', 'expiring_soon', 'expired']) \
        .select_related('client')
    for c in contracts:
        d = (c.renewal_date - today).days
        items.append({
            'source': 'amc', 'id': c.id, 'kind': 'amc', 'kind_label': 'AMC contract',
            'title': c.contract_name, 'client': c.client.display_name,
            'date': c.renewal_date, 'days': d, 'level': level(d), 'cost': c.yearly_cost,
        })
    items.sort(key=lambda x: x['days'])
    summary = {k: sum(1 for i in items if i['level'] == k) for k in ('expired', 'red', 'amber', 'green')}
    return items, summary
