"""
Dashboard Views - Main analytics and overview
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Sum, Count, Q
from datetime import timedelta
import json

from apps.clients.models import Client
from apps.leads.models import Lead
from apps.projects.models import Project
from apps.payments.models import Payment
from apps.maintenance.models import MaintenanceContract
from apps.expenses.models import Expense
from apps.tasks.models import Task


@login_required
def index(request):
    today = timezone.now().date()
    current_month = today.month
    current_year = today.year
    start_of_month = today.replace(day=1)
    start_of_year = today.replace(month=1, day=1)

    # --- Stats Cards ---
    total_clients = Client.objects.filter(status='active').count()
    total_leads = Lead.objects.count()
    active_projects = Project.objects.filter(status__in=['planning', 'in_progress', 'testing', 'review']).count()
    completed_projects = Project.objects.filter(status='completed').count()
    pending_projects = Project.objects.filter(status='planning').count()

    # Revenue
    total_revenue = Payment.objects.filter(status='completed').aggregate(total=Sum('amount'))['total'] or 0
    monthly_revenue = Payment.objects.filter(
        status='completed', payment_date__gte=start_of_month).aggregate(total=Sum('amount'))['total'] or 0
    
    # Expenses
    total_expenses_month = Expense.objects.filter(
        expense_date__gte=start_of_month).aggregate(total=Sum('amount'))['total'] or 0
    total_expenses_year = Expense.objects.filter(
        expense_date__gte=start_of_year).aggregate(total=Sum('amount'))['total'] or 0
    total_revenue_year = Payment.objects.filter(
        status='completed', payment_date__gte=start_of_year).aggregate(total=Sum('amount'))['total'] or 0
    net_profit = total_revenue_year - total_expenses_year

    # Pending payments
    pending_payments = sum(
        p.remaining_amount for p in Project.objects.filter(
            status__in=['planning', 'in_progress', 'testing', 'review', 'completed']
        )
    )
    
    # Maintenance
    active_contracts = MaintenanceContract.objects.filter(status__in=['active', 'expiring_soon']).count()

    # --- Charts Data (last 6 months) ---
    monthly_revenue_data = []
    monthly_expense_data = []
    months_labels = []
    
    for i in range(5, -1, -1):
        month_date = today - timedelta(days=30 * i)
        month_start = month_date.replace(day=1)
        if month_date.month == 12:
            month_end = month_date.replace(day=31)
        else:
            month_end = (month_date.replace(month=month_date.month + 1, day=1) - timedelta(days=1))
        
        rev = Payment.objects.filter(
            status='completed',
            payment_date__gte=month_start,
            payment_date__lte=month_end
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        exp = Expense.objects.filter(
            expense_date__gte=month_start,
            expense_date__lte=month_end
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        monthly_revenue_data.append(float(rev))
        monthly_expense_data.append(float(exp))
        months_labels.append(month_date.strftime('%b %Y'))

    # Lead Status Distribution
    lead_stats = {
        'new': Lead.objects.filter(status='new').count(),
        'contacted': Lead.objects.filter(status='contacted').count(),
        'follow_up': Lead.objects.filter(status='follow_up').count(),
        'proposal_sent': Lead.objects.filter(status='proposal_sent').count(),
        'negotiation': Lead.objects.filter(status='negotiation').count(),
        'won': Lead.objects.filter(status='won').count(),
        'lost': Lead.objects.filter(status='lost').count(),
    }

    # Project Category Distribution
    project_categories = Project.objects.values('service_type').annotate(count=Count('id')).order_by('-count')[:6]

    # Recent Items
    recent_clients = Client.objects.order_by('-created_at')[:5]
    recent_payments = Payment.objects.filter(status='completed').order_by('-payment_date')[:5]
    recent_projects = Project.objects.order_by('-created_at')[:5]
    upcoming_renewals = MaintenanceContract.objects.filter(
        status__in=['active', 'expiring_soon'],
        renewal_date__lte=today + timedelta(days=30)
    ).order_by('renewal_date')[:5]
    overdue_tasks = Task.objects.filter(
        status__in=['pending', 'in_progress'],
        due_date__lt=timezone.now()
    ).order_by('due_date')[:5]

    context = {
        'page_title': 'Dashboard',
        # Stats
        'total_clients': total_clients,
        'total_leads': total_leads,
        'active_projects': active_projects,
        'completed_projects': completed_projects,
        'pending_projects': pending_projects,
        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,
        'total_expenses_month': total_expenses_month,
        'net_profit': net_profit,
        'pending_payments': pending_payments,
        'active_contracts': active_contracts,
        # Chart Data (JSON)
        'months_labels_json': json.dumps(months_labels),
        'monthly_revenue_json': json.dumps(monthly_revenue_data),
        'monthly_expense_json': json.dumps(monthly_expense_data),
        'lead_stats_json': json.dumps(lead_stats),
        'project_categories': list(project_categories),
        # Recent
        'recent_clients': recent_clients,
        'recent_payments': recent_payments,
        'recent_projects': recent_projects,
        'upcoming_renewals': upcoming_renewals,
        'overdue_tasks': overdue_tasks,
    }
    return render(request, 'dashboard/index.html', context)


def error_404(request, exception):
    return render(request, 'errors/404.html', status=404)


def error_500(request):
    return render(request, 'errors/500.html', status=500)
