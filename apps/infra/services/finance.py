"""Finance aggregation: revenue vs expense, pending, per-client net profit."""
from collections import defaultdict
from datetime import date
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from apps.clients.models import Client
from apps.expenses.models import Expense
from apps.maintenance.models import MaintenanceContract
from apps.payments.models import Payment
from apps.projects.models import Project

from ..models import Renewal

ZERO = Decimal('0')


def month_buckets(n=12, today=None):
    today = today or timezone.now().date()
    y, m = today.year, today.month
    out = []
    for _ in range(n):
        out.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(out))


def monthly_series(n=12):
    buckets = month_buckets(n)
    first = date(buckets[0][0], buckets[0][1], 1)
    rev, exp = defaultdict(lambda: ZERO), defaultdict(lambda: ZERO)
    for p in Payment.objects.filter(status='completed', payment_date__gte=first).values('payment_date', 'amount'):
        rev[(p['payment_date'].year, p['payment_date'].month)] += p['amount']
    for e in Expense.objects.filter(expense_date__gte=first).values('expense_date', 'amount'):
        exp[(e['expense_date'].year, e['expense_date'].month)] += e['amount']
    labels = [date(y, m, 1).strftime('%b %y') for y, m in buckets]
    r = [float(rev[b]) for b in buckets]
    x = [float(exp[b]) for b in buckets]
    return {'labels': labels, 'revenue': r, 'expense': x, 'profit': [a - b for a, b in zip(r, x)]}


def finance_summary(year=None):
    today = timezone.now().date()
    year = year or today.year
    ystart, yend = date(year, 1, 1), date(year, 12, 31)

    revenue = Payment.objects.filter(status='completed', payment_date__range=(ystart, yend)) \
        .aggregate(t=Sum('amount'))['t'] or ZERO
    expenses = Expense.objects.filter(expense_date__range=(ystart, yend)).aggregate(t=Sum('amount'))['t'] or ZERO
    infra_exp = Expense.objects.filter(expense_date__range=(ystart, yend),
                                       category__in=['vps_hosting', 'domain']) \
        .aggregate(t=Sum('amount'))['t'] or ZERO

    pending = ZERO
    per_client = {}
    for c in Client.objects.all():
        per_client[c.id] = {'client': c, 'revenue': ZERO, 'expense': ZERO, 'infra_cost': ZERO,
                            'pending': ZERO, 'amc_yearly': ZERO}

    for p in Payment.objects.filter(status='completed', payment_date__range=(ystart, yend)) \
            .select_related('project'):
        per_client[p.project.client_id]['revenue'] += p.amount
    for e in Expense.objects.filter(expense_date__range=(ystart, yend), project__isnull=False) \
            .select_related('project'):
        per_client[e.project.client_id]['expense'] += e.amount
    for pr in Project.objects.exclude(status='cancelled').select_related('client'):
        rem = pr.remaining_amount
        if rem > 0:
            per_client[pr.client_id]['pending'] += rem
            pending += rem
    for r in Renewal.objects.filter(is_active=True, client__isnull=False):
        per_client[r.client_id]['infra_cost'] += r.annual_cost
        per_client[r.client_id]['amc_yearly'] += r.annual_billed
    for c in MaintenanceContract.objects.filter(status__in=['active', 'expiring_soon']):
        per_client[c.client_id]['amc_yearly'] += c.yearly_cost

    rows = []
    for d in per_client.values():
        d['net'] = d['revenue'] - d['expense'] - d['infra_cost']
        if any([d['revenue'], d['expense'], d['infra_cost'], d['pending'], d['amc_yearly']]):
            rows.append(d)
    rows.sort(key=lambda d: d['net'], reverse=True)

    amc_yearly = sum((d['amc_yearly'] for d in rows), ZERO)
    renewal_cost = sum((d['infra_cost'] for d in rows), ZERO)

    receivables = Payment.objects.filter(status='pending').select_related('project__client') \
        .order_by('due_date')[:15]

    return {
        'year': year, 'revenue': revenue, 'expenses': expenses, 'infra_expenses': infra_exp,
        'net_profit': revenue - expenses, 'pending': pending, 'amc_yearly': amc_yearly,
        'renewal_cost': renewal_cost, 'clients': rows, 'receivables': receivables,
        'margin': round(float((revenue - expenses) * 100 / revenue), 1) if revenue else 0,
    }
