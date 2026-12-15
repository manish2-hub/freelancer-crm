from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Note
from .forms import NoteForm


@login_required
def note_list(request):
    qs = Note.objects.all()
    search = request.GET.get('search', '')
    if search:
        qs = qs.filter(Q(title__icontains=search) | Q(content__icontains=search))
    return render(request, 'notes/list.html', {
        'page_title': 'Notes', 'notes': qs, 'search': search,
    })


@login_required
def note_create(request):
    initial = {}
    client_id  = request.GET.get('client')
    project_id = request.GET.get('project')
    if client_id:
        initial['client']  = client_id
        initial['related_to'] = 'client'
    if project_id:
        initial['project'] = project_id
        initial['related_to'] = 'project'

    if request.method == 'POST':
        form = NoteForm(request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.created_by = request.user
            note.save()
            messages.success(request, 'Note saved!')
            # Redirect back to client/project page if came from there
            if client_id:
                return redirect('clients:detail', pk=client_id)
            if project_id:
                return redirect('projects:detail', pk=project_id)
            return redirect('notes:list')
    else:
        form = NoteForm(initial=initial)
    return render(request, 'notes/form.html', {'form': form, 'page_title': 'Add Note'})


@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk)
    if request.method == 'POST':
        form = NoteForm(request.POST, instance=note)
        if form.is_valid():
            form.save()
            messages.success(request, 'Note updated!')
            return redirect('notes:list')
    else:
        form = NoteForm(instance=note)
    return render(request, 'notes/form.html', {
        'form': form, 'note': note, 'page_title': 'Edit Note'
    })


@login_required
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk)
    if request.method == 'POST':
        note.delete()
        messages.success(request, 'Note deleted!')
        return redirect('notes:list')
    return render(request, 'notes/confirm_delete.html', {'note': note})
