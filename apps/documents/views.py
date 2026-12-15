from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Document
from .forms import DocumentForm

@login_required
def document_list(request):
    qs = Document.objects.select_related('client', 'project').all()
    search = request.GET.get('search', '')
    doc_type = request.GET.get('type', '')
    if search:
        qs = qs.filter(Q(title__icontains=search))
    if doc_type:
        qs = qs.filter(document_type=doc_type)
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'documents/list.html', {
        'page_title': 'Documents', 'documents': page_obj, 'total_count': qs.count(),
        'search': search, 'doc_type': doc_type, 'type_choices': Document.DOC_TYPE_CHOICES,
    })

@login_required
def document_upload(request):
    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.created_by = request.user
            doc.save()
            messages.success(request, f'Document "{doc.title}" uploaded!')
            return redirect('documents:list')
    else:
        form = DocumentForm()
    return render(request, 'documents/form.html', {'form': form, 'page_title': 'Upload Document'})

@login_required
def document_delete(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    if request.method == 'POST':
        doc.delete()
        messages.success(request, 'Document deleted!')
        return redirect('documents:list')
    return render(request, 'documents/confirm_delete.html', {'document': doc})
