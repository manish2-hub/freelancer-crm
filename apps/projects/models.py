"""
Project Management Models
"""
from django.db import models
from django.contrib.auth.models import User


class Project(models.Model):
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
        ('planning', 'Planning'),
        ('in_progress', 'In Progress'),
        ('testing', 'Testing'),
        ('review', 'Review'),
        ('completed', 'Completed'),
        ('on_hold', 'On Hold'),
        ('cancelled', 'Cancelled'),
    ]
    PRIORITY_CHOICES = [('low', 'Low'), ('medium', 'Medium'), ('high', 'High'), ('urgent', 'Urgent')]

    project_name = models.CharField(max_length=300)
    client = models.ForeignKey('clients.Client', on_delete=models.CASCADE, related_name='projects')
    service_type = models.CharField(max_length=50, choices=SERVICE_CHOICES)
    description = models.TextField(blank=True)
    start_date = models.DateField()
    deadline = models.DateField(null=True, blank=True)
    actual_completion_date = models.DateField(null=True, blank=True)
    project_cost = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    progress_percentage = models.IntegerField(default=0)
    technologies = models.CharField(max_length=500, blank=True, help_text='Comma separated technologies')
    project_url = models.URLField(blank=True)
    repository_url = models.URLField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.project_name} - {self.client.name}"

    @property
    def total_received(self):
        return self.payments.filter(status='completed').aggregate(
            total=models.Sum('amount'))['total'] or 0

    @property
    def remaining_amount(self):
        return self.project_cost - self.total_received

    @property
    def payment_percentage(self):
        if self.project_cost > 0:
            return round((self.total_received / self.project_cost) * 100, 1)
        return 0

    @property
    def is_overdue(self):
        from django.utils import timezone
        if self.deadline and self.status not in ['completed', 'cancelled']:
            return self.deadline < timezone.now().date()
        return False

    @property
    def payment_status(self):
        pct = self.payment_percentage
        if pct >= 100:
            return 'paid'
        elif pct > 0:
            return 'partially_paid'
        else:
            return 'pending'

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status']), models.Index(fields=['client'])]


class ProjectNote(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='project_notes')
    note = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Note for {self.project.project_name}"

    class Meta:
        ordering = ['-created_at']
