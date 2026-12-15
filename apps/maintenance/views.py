from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from django.utils import timezone
from .models import MaintenanceContract
from .forms import MaintenanceContractForm

@login_required
def contract_list(request):
    today = timezone.now().date()
    qs = MaintenanceContract.objects.select_related('client').all()
    status = request.GET.get('status', '')
    search = request.GET.get('search', '')
    if search:
        qs = qs.filter(Q(contract_name__icontains=search) | Q(client__name__icontains=search))
    if status:
        qs = qs.filter(status=status)
    monthly_revenue = MaintenanceContract.objects.filter(status='active').aggregate(total=Sum('monthly_cost'))['total'] or 0
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'maintenance/list.html', {
        'page_title': 'Maintenance Contracts', 'contracts': page_obj, 'total_count': qs.count(),
        'monthly_revenue': monthly_revenue, 'status': status, 'search': search,
        'status_choices': MaintenanceContract.STATUS_CHOICES,
    })

@login_required
def contract_create(request):
    if request.method == 'POST':
        form = MaintenanceContractForm(request.POST)
        if form.is_valid():
            contract = form.save(commit=False)
            contract.created_by = request.user
            contract.save()
            messages.success(request, f'Contract "{contract.contract_name}" created!')
            return redirect('maintenance:detail', pk=contract.pk)
    else:
        form = MaintenanceContractForm()
    return render(request, 'maintenance/form.html', {'form': form, 'page_title': 'Add Contract'})

@login_required
def contract_detail(request, pk):
    contract = get_object_or_404(MaintenanceContract, pk=pk)
    return render(request, 'maintenance/detail.html', {'contract': contract, 'page_title': contract.contract_name})

@login_required
def contract_edit(request, pk):
    contract = get_object_or_404(MaintenanceContract, pk=pk)
    if request.method == 'POST':
        form = MaintenanceContractForm(request.POST, instance=contract)
        if form.is_valid():
            form.save()
            messages.success(request, 'Contract updated!')
            return redirect('maintenance:detail', pk=contract.pk)
    else:
        form = MaintenanceContractForm(instance=contract)
    return render(request, 'maintenance/form.html', {'form': form, 'contract': contract, 'page_title': 'Edit Contract'})

@login_required
def contract_delete(request, pk):
    contract = get_object_or_404(MaintenanceContract, pk=pk)
    if request.method == 'POST':
        contract.delete()
        messages.success(request, 'Contract deleted!')
        return redirect('maintenance:list')
    return render(request, 'maintenance/confirm_delete.html', {'contract': contract})
