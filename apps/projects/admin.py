from django.contrib import admin
from .models import Project, ProjectNote

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ['project_name', 'client', 'service_type', 'status', 'project_cost', 'deadline']
    list_filter = ['status', 'service_type', 'priority']
    search_fields = ['project_name', 'client__name']
    readonly_fields = ['created_at', 'updated_at']
