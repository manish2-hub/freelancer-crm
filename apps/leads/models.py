"""
Lead Management Models
"""
from django.db import models
from django.contrib.auth.models import User


class Lead(models.Model):
    SERVICE_CHOICES = [
        ('web_development', 'Website Development'),
        ('software_development', 'Software Development'),
        ('mobile_app', 'Mobile App Development'),
        ('digital_marketing', 'Digital Marketing'),
        ('social_media', 'Social Media Marketing'),
        ('seo', 'SEO'),
        ('graphic_design', 'Graphic Design'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('follow_up', 'Follow Up'),
        ('proposal_sent', 'Proposal Sent'),
        ('negotiation', 'Negotiation'),
        ('won', 'Won'),
        ('lost', 'Lost'),
    ]
    SOURCE_CHOICES = [
        ('referral', 'Referral'), ('website', 'Website'), ('social_media', 'Social Media'),
        ('cold_call', 'Cold Call'), ('email', 'Email'), ('fiverr', 'Fiverr'),
        ('upwork', 'Upwork'), ('linkedin', 'LinkedIn'), ('facebook', 'Facebook'),
        ('instagram', 'Instagram'), ('google', 'Google'), ('other', 'Other'),
    ]
    PRIORITY_CHOICES = [('low', 'Low'), ('medium', 'Medium'), ('high', 'High'), ('urgent', 'Urgent')]

    name = models.CharField(max_length=200)
    company = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=20)
    whatsapp = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    service_interested = models.CharField(max_length=50, choices=SERVICE_CHOICES)
    budget = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES, default='other')
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='new')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    remarks = models.TextField(blank=True)
    next_follow_up = models.DateTimeField(null=True, blank=True)
    lost_reason = models.TextField(blank=True)
    converted_to_client = models.ForeignKey('clients.Client', on_delete=models.SET_NULL, null=True, blank=True)
    converted_at = models.DateTimeField(null=True, blank=True)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assigned_leads')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_leads')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.get_service_interested_display()}"

    @property
    def is_overdue_followup(self):
        from django.utils import timezone
        if self.next_follow_up and self.status not in ['won', 'lost']:
            return self.next_follow_up < timezone.now()
        return False

    @property
    def initials(self):
        parts = self.name.split()
        if len(parts) >= 2:
            return f"{parts[0][0]}{parts[1][0]}".upper()
        return self.name[:2].upper()

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status']), models.Index(fields=['next_follow_up'])]


class LeadFollowUp(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name='followups')
    note = models.TextField()
    follow_up_date = models.DateTimeField()
    status_changed_to = models.CharField(max_length=30, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Follow up for {self.lead.name} on {self.follow_up_date}"

    class Meta:
        ordering = ['-created_at']
