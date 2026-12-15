from django.contrib import admin
from .models import Note

@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ['title', 'related_to', 'client', 'project', 'is_pinned', 'created_at']
    list_filter = ['related_to', 'is_pinned']
    search_fields = ['title', 'content']
