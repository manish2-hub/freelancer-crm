"""
Reports Views
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Avg
from django.utils import timezone
from datetime import timedelta
import json


@login_required
def reports_index(request):
    return render(request, 'reports/index.html', {'page_title': 'Reports'})


@login_required
def revenue_report(request):
    from apps.payments.models import Payment
    from apps.expenses.models import Expense
    today = timezone.now().date()
    year = int(request.GET.get('year', today.year))
    monthly_data = []
    for month in range(1, 13):
        rev = Payment.objects.filter(
            status='completed', payment_date__year=year, payment_date__month=month
        ).aggregate(total=Sum('amount'))['total'] or 0
        exp = Expense.objects.filter(
            expense_date__year=year, expense_date__month=month
        ).aggregate(total=Sum('amount'))['total'] or 0
        monthly_data.append({
            'month': month, 'revenue': float(rev),
            'expense': float(exp), 'profit': float(rev - exp)
        })
    total_revenue = sum(m['revenue'] for m in monthly_data)
    total_expense = sum(m['expense'] for m in monthly_data)
    return render(request, 'reports/revenue.html', {
        'page_title': 'Revenue Report',
        'monthly_data': monthly_data,
        'monthly_data_json': json.dumps(monthly_data),
        'total_revenue': total_revenue,
        'total_expense': total_expense,
        'net_profit': total_revenue - total_expense,
        'year': year,
        'years': range(2022, today.year + 2),
    })


@login_required
def expense_report(request):
    from apps.expenses.models import Expense
    today = timezone.now().date()
    year = int(request.GET.get('year', today.year))
    by_category = Expense.objects.filter(
        expense_date__year=year
    ).values('category').annotate(
        total=Sum('amount'), count=Count('id')
    ).order_by('-total')
    total = sum(c['total'] for c in by_category)
    return render(request, 'reports/expenses.html', {
        'page_title': 'Expense Report',
        'by_category': by_category,
        'total': total,
        'year': year,
        'years': range(2022, today.year + 2),
    })


@login_required
def client_report(request):
    from apps.clients.models import Client
    clients = Client.objects.annotate(
        project_count=Count('projects')
    ).order_by('-project_count')[:30]
    return render(request, 'reports/clients.html', {
        'page_title': 'Client Report', 'clients': clients
    })


@login_required
def project_report(request):
    from apps.projects.models import Project
    status_data = Project.objects.values('status').annotate(
        count=Count('id'), total=Sum('project_cost')
    ).order_by('status')
    # Fix None totals
    for row in status_data:
        if row['total'] is None:
            row['total'] = 0
    return render(request, 'reports/projects.html', {
        'page_title': 'Project Report', 'status_data': status_data
    })


@login_required
def export_excel(request):
    from django.http import HttpResponse
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        from apps.payments.models import Payment
        from apps.expenses.models import Expense

        wb = openpyxl.Workbook()

        # Revenue Sheet
        ws1 = wb.active
        ws1.title = "Revenue"
        headers = ['Date', 'Client', 'Project', 'Amount (INR)', 'Type', 'Mode', 'Status']
        ws1.append(headers)
        for cell in ws1[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color='2563EB', end_color='2563EB', fill_type='solid')
            cell.font = Font(bold=True, color='FFFFFF')

        for p in Payment.objects.filter(status='completed').select_related(
            'project', 'project__client'
        ).order_by('-payment_date'):
            ws1.append([
                str(p.payment_date), p.project.client.name,
                p.project.project_name, float(p.amount),
                p.get_payment_type_display(), p.get_payment_mode_display(),
                p.get_status_display()
            ])

        # Expenses Sheet
        ws2 = wb.create_sheet("Expenses")
        ws2.append(['Date', 'Title', 'Category', 'Amount (INR)', 'Vendor', 'Mode'])
        for cell in ws2[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(start_color='EF4444', end_color='EF4444', fill_type='solid')

        for e in Expense.objects.all().order_by('-expense_date'):
            ws2.append([
                str(e.expense_date), e.title,
                e.get_category_display(), float(e.amount),
                e.vendor or '', e.get_payment_mode_display()
            ])

        # Auto-size columns
        for ws in [ws1, ws2]:
            for col in ws.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename="freelancer_crm_report.xlsx"'
        wb.save(response)
        return response
    except ImportError:
        from django.http import HttpResponse
        return HttpResponse("openpyxl not installed. Run: pip install openpyxl", status=500)
