from django import forms
from .models import MaintenanceContract

class MaintenanceContractForm(forms.ModelForm):
    class Meta:
        model = MaintenanceContract
        exclude = ['created_by', 'created_at', 'updated_at']
        widgets = {
            'contract_name': forms.TextInput(attrs={'class': 'form-control'}),
            'client': forms.Select(attrs={'class': 'form-select'}),
            'project': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'billing_cycle': forms.Select(attrs={'class': 'form-select'}),
            'monthly_cost': forms.NumberInput(attrs={'class': 'form-control', 'id': 'monthly_cost_input'}),
            'yearly_cost': forms.NumberInput(attrs={'class': 'form-control', 'id': 'yearly_cost_input'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'renewal_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'services_included': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'auto_renew': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
