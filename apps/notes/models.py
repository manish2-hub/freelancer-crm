from django.db import models
from django.contrib.auth.models import User


class Note(models.Model):
    RELATED_TO_CHOICES = [
        ('client', 'Client'), ('project', 'Project'), ('lead', 'Lead'),
        ('payment', 'Payment'), ('general', 'General'),
    ]

    title      = models.CharField(max_length=300)
    content    = models.TextField()
    related_to = models.CharField(max_length=20, choices=RELATED_TO_CHOICES, default='general')

    client  = models.ForeignKey(
        'clients.Client',  on_delete=models.SET_NULL,
        null=True, blank=True, related_name='crm_notes'
    )
    project = models.ForeignKey(
        'projects.Project', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='crm_notes'
    )
    lead    = models.ForeignKey(
        'leads.Lead',      on_delete=models.SET_NULL,
        null=True, blank=True, related_name='crm_notes'
    )

    is_pinned  = models.BooleanField(default=False)
    color      = models.CharField(max_length=20, default='yellow')
    tags       = models.CharField(max_length=500, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-is_pinned', '-created_at']
