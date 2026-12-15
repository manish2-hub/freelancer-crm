from django.contrib import admin
from .models import MaintenanceContract

@admin.register(MaintenanceContract)
class MaintenanceContractAdmin(admin.ModelAdmin):
    list_display = ['contract_name', 'client', 'monthly_cost', 'status', 'renewal_date']
    list_filter = ['status', 'billing_cycle']
    search_fields = ['contract_name', 'client__name']
