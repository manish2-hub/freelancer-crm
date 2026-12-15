"""
Maintenance / AMC Management Models
"""
from django.db import models
from django.contrib.auth.models import User


class MaintenanceContract(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('expiring_soon', 'Expiring Soon'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
        ('renewed', 'Renewed'),
    ]
    BILLING_CYCLE_CHOICES = [
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('half_yearly', 'Half Yearly'),
        ('yearly', 'Yearly'),
    ]

    client = models.ForeignKey('clients.Client', on_delete=models.CASCADE, related_name='maintenance_contracts')
    project = models.ForeignKey('projects.Project', on_delete=models.SET_NULL, null=True, blank=True, related_name='maintenance_contracts')
    contract_name = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    billing_cycle = models.CharField(max_length=20, choices=BILLING_CYCLE_CHOICES, default='monthly')
    monthly_cost = models.DecimalField(max_digits=10, decimal_places=2)
    yearly_cost = models.DecimalField(max_digits=10, decimal_places=2)
    start_date = models.DateField()
    renewal_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    services_included = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    auto_renew = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.contract_name} - {self.client.name}"

    @property
    def days_until_renewal(self):
        from django.utils import timezone
        today = timezone.now().date()
        delta = self.renewal_date - today
        return delta.days

    @property
    def is_expiring_soon(self):
        return 0 <= self.days_until_renewal <= 30

    def save(self, *args, **kwargs):
        if self.is_expiring_soon and self.status == 'active':
            self.status = 'expiring_soon'
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['renewal_date']
        indexes = [models.Index(fields=['status']), models.Index(fields=['renewal_date'])]
