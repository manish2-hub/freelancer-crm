from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from django.utils import timezone
from .models import Lead, LeadFollowUp
from .forms import LeadForm
from apps.clients.models import Client


@login_required
def lead_list(request):
    qs = Lead.objects.all()
    search = request.GET.get('search', '')
    status = request.GET.get('status', '')
    service = request.GET.get('service', '')
    if search:
        qs = qs.filter(Q(name__icontains=search) | Q(company__icontains=search) | Q(phone__icontains=search))
    if status:
        qs = qs.filter(status=status)
    if service:
        qs = qs.filter(service_interested=service)
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    context = {
        'page_title': 'Leads',
        'leads': page_obj,
        'total_count': qs.count(),
        'search': search, 'status': status, 'service': service,
        'status_choices': Lead.STATUS_CHOICES,
        'service_choices': Lead.SERVICE_CHOICES,
    }
    return render(request, 'leads/list.html', context)


@login_required
def lead_create(request):
    if request.method == 'POST':
        form = LeadForm(request.POST)
        if form.is_valid():
            lead = form.save(commit=False)
            lead.created_by = request.user
            lead.save()
            messages.success(request, f'Lead "{lead.name}" created!')
            return redirect('leads:detail', pk=lead.pk)
    else:
        form = LeadForm()
    return render(request, 'leads/form.html', {'form': form, 'page_title': 'Add Lead'})


@login_required
def lead_detail(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    followups = lead.followups.all().order_by('-created_at')
    notes = lead.crm_notes.all().order_by('-created_at')
    return render(request, 'leads/detail.html', {
        'lead': lead, 'followups': followups, 'notes': notes, 'page_title': lead.name
    })


@login_required
def lead_edit(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    if request.method == 'POST':
        form = LeadForm(request.POST, instance=lead)
        if form.is_valid():
            form.save()
            messages.success(request, 'Lead updated!')
            return redirect('leads:detail', pk=lead.pk)
    else:
        form = LeadForm(instance=lead)
    return render(request, 'leads/form.html', {'form': form, 'lead': lead, 'page_title': f'Edit {lead.name}'})


@login_required
def lead_delete(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    if request.method == 'POST':
        name = lead.name
        lead.delete()
        messages.success(request, f'Lead "{name}" deleted!')
        return redirect('leads:list')
    return render(request, 'leads/confirm_delete.html', {'lead': lead})


@login_required
def lead_convert(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    if request.method == 'POST':
        client = Client.objects.create(
            name=lead.name, company_name=lead.company or '',
            phone=lead.phone, whatsapp=lead.whatsapp or '',
            email=lead.email or '', source=lead.source,
            created_by=request.user,
        )
        lead.status = 'won'
        lead.converted_to_client = client
        lead.converted_at = timezone.now()
        lead.save()
        messages.success(request, f'Lead converted to client "{client.name}"!')
        return redirect('clients:detail', pk=client.pk)
    return render(request, 'leads/convert.html', {'lead': lead})


@login_required
def add_followup(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    if request.method == 'POST':
        note = request.POST.get('note', '')
        follow_up_date = request.POST.get('follow_up_date')
        new_status = request.POST.get('status', lead.status)
        if note:
            LeadFollowUp.objects.create(
                lead=lead, note=note, follow_up_date=follow_up_date or timezone.now(),
                status_changed_to=new_status, created_by=request.user
            )
            if new_status:
                lead.status = new_status
                lead.next_follow_up = follow_up_date or None
                lead.save()
            messages.success(request, 'Follow-up added!')
    return redirect('leads:detail', pk=lead.pk)
