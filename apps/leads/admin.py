from django.contrib import admin
from .models import Lead, LeadFollowUp

@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'service_interested', 'status', 'budget', 'created_at']
    list_filter = ['status', 'service_interested', 'source']
    search_fields = ['name', 'company', 'phone', 'email']

@admin.register(LeadFollowUp)
class LeadFollowUpAdmin(admin.ModelAdmin):
    list_display = ['lead', 'follow_up_date', 'status_changed_to', 'created_at']
