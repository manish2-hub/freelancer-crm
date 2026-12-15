"""
Expense Management Models
"""
from django.db import models
from django.contrib.auth.models import User


class Expense(models.Model):
    CATEGORY_CHOICES = [
        ('vps_hosting', 'VPS / Hosting'),
        ('domain', 'Domain'),
        ('software_tools', 'Software Tools'),
        ('marketing', 'Marketing'),
        ('salary', 'Salary'),
        ('internet', 'Internet'),
        ('equipment', 'Equipment'),
        ('office', 'Office'),
        ('travel', 'Travel'),
        ('miscellaneous', 'Miscellaneous'),
    ]
    PAYMENT_MODE_CHOICES = [
        ('cash', 'Cash'), ('bank_transfer', 'Bank Transfer'), ('upi', 'UPI'),
        ('credit_card', 'Credit Card'), ('debit_card', 'Debit Card'), ('other', 'Other'),
    ]

    title = models.CharField(max_length=300)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    expense_date = models.DateField()
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_MODE_CHOICES, default='bank_transfer')
    vendor = models.CharField(max_length=200, blank=True)
    invoice_number = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    receipt = models.FileField(upload_to='expense_receipts/', blank=True, null=True)
    is_recurring = models.BooleanField(default=False)
    recurring_frequency = models.CharField(max_length=20, blank=True)
    project = models.ForeignKey('projects.Project', on_delete=models.SET_NULL, null=True, blank=True, related_name='expenses')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - ₹{self.amount}"

    class Meta:
        ordering = ['-expense_date']
        indexes = [models.Index(fields=['category']), models.Index(fields=['expense_date'])]
