"""
Client Management Views
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.core.paginator import Paginator
from django.http import JsonResponse
from .models import Client
from .forms import ClientForm


@login_required
def client_list(request):
    qs = Client.objects.all()
    search = request.GET.get('search', '')
    status = request.GET.get('status', '')
    source = request.GET.get('source', '')
    
    if search:
        qs = qs.filter(Q(name__icontains=search) | Q(company_name__icontains=search) | Q(email__icontains=search) | Q(phone__icontains=search))
    if status:
        qs = qs.filter(status=status)
    if source:
        qs = qs.filter(source=source)
    
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    
    context = {
        'page_title': 'Clients',
        'clients': page_obj,
        'total_count': qs.count(),
        'search': search,
        'status': status,
        'source': source,
        'status_choices': Client.STATUS_CHOICES,
        'source_choices': Client.SOURCE_CHOICES,
    }
    return render(request, 'clients/list.html', context)


@login_required
def client_create(request):
    if request.method == 'POST':
        form = ClientForm(request.POST, request.FILES)
        if form.is_valid():
            client = form.save(commit=False)
            client.created_by = request.user
            client.save()
            messages.success(request, f'Client "{client.name}" created successfully!')
            return redirect('clients:detail', pk=client.pk)
    else:
        form = ClientForm()
    return render(request, 'clients/form.html', {'form': form, 'page_title': 'Add Client'})


@login_required
def client_detail(request, pk):
    client = get_object_or_404(Client, pk=pk)
    projects = client.projects.all().order_by('-created_at')
    payments = []
    for p in projects:
        payments.extend(list(p.payments.filter(status='completed').order_by('-payment_date')))
    payments = sorted(payments, key=lambda x: x.payment_date, reverse=True)[:10]
    documents = client.documents.all().order_by('-created_at')[:10]
    notes = client.crm_notes.all().order_by('-created_at')[:10]
    contracts = client.maintenance_contracts.all().order_by('-created_at')
    tasks = client.tasks.all().order_by('-created_at')[:10]
    
    total_revenue = sum(p.total_received for p in projects)
    pending_amount = sum(p.remaining_amount for p in projects if p.status not in ['completed', 'cancelled'])
    
    context = {
        'client': client,
        'projects': projects,
        'payments': payments,
        'documents': documents,
        'notes': notes,
        'contracts': contracts,
        'tasks': tasks,
        'total_revenue': total_revenue,
        'pending_amount': pending_amount,
        'page_title': client.name,
    }
    return render(request, 'clients/detail.html', context)


@login_required
def client_edit(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        form = ClientForm(request.POST, request.FILES, instance=client)
        if form.is_valid():
            form.save()
            messages.success(request, f'Client "{client.name}" updated successfully!')
            return redirect('clients:detail', pk=client.pk)
    else:
        form = ClientForm(instance=client)
    return render(request, 'clients/form.html', {'form': form, 'client': client, 'page_title': f'Edit {client.name}'})


@login_required
def client_delete(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        name = client.name
        client.delete()
        messages.success(request, f'Client "{name}" deleted successfully!')
        return redirect('clients:list')
    return render(request, 'clients/confirm_delete.html', {'client': client})
