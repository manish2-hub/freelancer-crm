from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from .models import Payment
from .forms import PaymentForm

@login_required
def payment_list(request):
    qs = Payment.objects.select_related('project', 'project__client').all()
    search = request.GET.get('search', '')
    status = request.GET.get('status', '')
    ptype = request.GET.get('type', '')
    if search:
        qs = qs.filter(Q(project__project_name__icontains=search) | Q(project__client__name__icontains=search))
    if status:
        qs = qs.filter(status=status)
    if ptype:
        qs = qs.filter(payment_type=ptype)
    total_amount = qs.filter(status='completed').aggregate(total=Sum('amount'))['total'] or 0
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'payments/list.html', {
        'page_title': 'Payments', 'payments': page_obj, 'total_count': qs.count(),
        'total_amount': total_amount, 'search': search, 'status': status,
        'status_choices': Payment.STATUS_CHOICES, 'type_choices': Payment.PAYMENT_TYPE_CHOICES,
    })

@login_required
def payment_create(request):
    if request.method == 'POST':
        form = PaymentForm(request.POST, request.FILES)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.created_by = request.user
            payment.save()
            messages.success(request, f'Payment of ₹{payment.amount} recorded!')
            return redirect('payments:list')
    else:
        form = PaymentForm()
        project_id = request.GET.get('project')
        if project_id:
            form.fields['project'].initial = project_id
    return render(request, 'payments/form.html', {'form': form, 'page_title': 'Record Payment'})

@login_required
def payment_detail(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    return render(request, 'payments/detail.html', {'payment': payment, 'page_title': f'Payment #{payment.pk}'})

@login_required
def payment_edit(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    if request.method == 'POST':
        form = PaymentForm(request.POST, request.FILES, instance=payment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Payment updated!')
            return redirect('payments:list')
    else:
        form = PaymentForm(instance=payment)
    return render(request, 'payments/form.html', {'form': form, 'payment': payment, 'page_title': 'Edit Payment'})

@login_required
def payment_delete(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    if request.method == 'POST':
        payment.delete()
        messages.success(request, 'Payment deleted!')
        return redirect('payments:list')
    return render(request, 'payments/confirm_delete.html', {'payment': payment})
