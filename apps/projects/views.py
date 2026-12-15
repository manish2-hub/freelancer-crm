from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Project
from .forms import ProjectForm

@login_required
def project_list(request):
    qs = Project.objects.select_related('client').all()
    search = request.GET.get('search', '')
    status = request.GET.get('status', '')
    service = request.GET.get('service', '')
    if search:
        qs = qs.filter(Q(project_name__icontains=search) | Q(client__name__icontains=search))
    if status:
        qs = qs.filter(status=status)
    if service:
        qs = qs.filter(service_type=service)
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'projects/list.html', {
        'page_title': 'Projects', 'projects': page_obj,
        'total_count': qs.count(), 'search': search, 'status': status, 'service': service,
        'status_choices': Project.STATUS_CHOICES, 'service_choices': Project.SERVICE_CHOICES,
    })

@login_required
def project_create(request):
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.created_by = request.user
            project.save()
            messages.success(request, f'Project "{project.project_name}" created!')
            return redirect('projects:detail', pk=project.pk)
    else:
        form = ProjectForm()
        client_id = request.GET.get('client')
        if client_id:
            form.fields['client'].initial = client_id
    return render(request, 'projects/form.html', {'form': form, 'page_title': 'Add Project'})

@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project, pk=pk)
    payments = project.payments.all().order_by('-payment_date')
    documents = project.documents.all().order_by('-created_at')
    notes = project.crm_notes.all().order_by('-created_at')
    tasks = project.tasks.all().order_by('-created_at')
    return render(request, 'projects/detail.html', {
        'project': project, 'payments': payments, 'documents': documents,
        'notes': notes, 'tasks': tasks, 'page_title': project.project_name,
    })

@login_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, 'Project updated!')
            return redirect('projects:detail', pk=project.pk)
    else:
        form = ProjectForm(instance=project)
    return render(request, 'projects/form.html', {'form': form, 'project': project, 'page_title': f'Edit {project.project_name}'})

@login_required
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.method == 'POST':
        name = project.project_name
        project.delete()
        messages.success(request, f'Project "{name}" deleted!')
        return redirect('projects:list')
    return render(request, 'projects/confirm_delete.html', {'project': project})
