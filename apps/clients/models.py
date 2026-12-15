"""
Client Management Models
"""
from django.db import models
from django.contrib.auth.models import User


class Client(models.Model):
    SOURCE_CHOICES = [
        ('referral', 'Referral'),
        ('social_media', 'Social Media'),
        ('website', 'Website'),
        ('cold_call', 'Cold Call'),
        ('email', 'Email'),
        ('fiverr', 'Fiverr'),
        ('upwork', 'Upwork'),
        ('linkedin', 'LinkedIn'),
        ('facebook', 'Facebook'),
        ('instagram', 'Instagram'),
        ('google', 'Google'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('prospect', 'Prospect'),
        ('lost', 'Lost'),
    ]

    name = models.CharField(max_length=200)
    company_name = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20)
    whatsapp = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default='India')
    pincode = models.CharField(max_length=10, blank=True)
    gst_number = models.CharField(max_length=20, blank=True)
    pan_number = models.CharField(max_length=20, blank=True)
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES, default='other')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    notes = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='clients/', blank=True, null=True)
    website = models.URLField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='clients_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.company_name})" if self.company_name else self.name

    @property
    def total_revenue(self):
        from apps.payments.models import Payment
        return Payment.objects.filter(project__client=self).aggregate(
            total=models.Sum('amount'))['total'] or 0

    @property
    def active_projects_count(self):
        return self.projects.filter(status__in=['planning', 'in_progress', 'testing', 'review']).count()

    @property
    def display_name(self):
        return self.company_name or self.name

    @property
    def initials(self):
        parts = self.name.split()
        if len(parts) >= 2:
            return f"{parts[0][0]}{parts[1][0]}".upper()
        return self.name[:2].upper()

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]
