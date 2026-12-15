from django.contrib import admin
from .models import Payment

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['project', 'amount', 'payment_type', 'payment_mode', 'status', 'payment_date']
    list_filter = ['status', 'payment_type', 'payment_mode']
    search_fields = ['project__project_name', 'project__client__name']
