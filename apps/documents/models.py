"""
Document Management Models
"""
from django.db import models
from django.contrib.auth.models import User
import os


class Document(models.Model):
    DOC_TYPE_CHOICES = [
        ('proposal', 'Proposal'),
        ('quotation', 'Quotation'),
        ('agreement', 'Agreement / Contract'),
        ('invoice', 'Invoice'),
        ('requirement', 'Requirement Document'),
        ('nda', 'NDA'),
        ('design', 'Design File'),
        ('report', 'Report'),
        ('other', 'Other'),
    ]

    title = models.CharField(max_length=300)
    document_type = models.CharField(max_length=30, choices=DOC_TYPE_CHOICES)
    file = models.FileField(upload_to='documents/%Y/%m/')
    file_size = models.PositiveBigIntegerField(null=True, blank=True)
    description = models.TextField(blank=True)
    client = models.ForeignKey('clients.Client', on_delete=models.SET_NULL, null=True, blank=True, related_name='documents')
    project = models.ForeignKey('projects.Project', on_delete=models.SET_NULL, null=True, blank=True, related_name='documents')
    is_shared_with_client = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    @property
    def file_extension(self):
        return os.path.splitext(self.file.name)[1].lower() if self.file else ''

    @property
    def file_size_display(self):
        if self.file_size:
            if self.file_size > 1024*1024:
                return f"{self.file_size / (1024*1024):.1f} MB"
            elif self.file_size > 1024:
                return f"{self.file_size / 1024:.1f} KB"
            return f"{self.file_size} B"
        return "Unknown"

    def save(self, *args, **kwargs):
        if self.file:
            try:
                self.file_size = self.file.size
            except Exception:
                pass
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['-created_at']
