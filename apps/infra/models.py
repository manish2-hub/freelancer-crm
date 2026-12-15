"""
Infrastructure, Vault, Monitoring and Renewal models.
Secrets are ONLY stored encrypted (see services/crypto.py).
"""
from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

from .services import crypto


class ProjectInfra(models.Model):
    """Everything needed to operate one deployed client site/app."""
    client = models.ForeignKey('clients.Client', on_delete=models.CASCADE, related_name='infra')
    project = models.ForeignKey('projects.Project', on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='infra')
    name = models.CharField(max_length=200)
    site_url = models.URLField(blank=True, help_text='e.g. https://hr.example.in')
    server_ip = models.GenericIPAddressField(null=True, blank=True)
    ssh_user = models.CharField(max_length=100, blank=True, default='root')
    ssh_port = models.PositiveIntegerField(default=22)
    provider = models.CharField(max_length=100, blank=True, help_text='Hostinger, AWS, DigitalOcean...')
    server_path = models.CharField(max_length=300, blank=True, help_text='Project path on server')
    local_path = models.CharField(max_length=300, blank=True, help_text='Project path on your PC')
    github_url = models.URLField(blank=True)
    db_engine = models.CharField(max_length=50, blank=True)
    db_name = models.CharField(max_length=100, blank=True)
    db_user = models.CharField(max_length=100, blank=True)
    db_host = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    monitor_enabled = models.BooleanField(default=True)

    # Monitor snapshot (updated by Celery)
    last_status = models.CharField(max_length=10, blank=True, choices=[('up', 'Up'), ('down', 'Down')])
    last_checked_at = models.DateTimeField(null=True, blank=True)
    last_response_ms = models.PositiveIntegerField(null=True, blank=True)
    ssl_expires_at = models.DateField(null=True, blank=True)
    consecutive_failures = models.PositiveIntegerField(default=0)
    last_alert_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['client__name', 'name']
        verbose_name = 'Project infrastructure'
        verbose_name_plural = 'Project infrastructure'

    def __str__(self):
        return f'{self.name} ({self.client.display_name})'

    @property
    def ssl_days_left(self):
        if not self.ssl_expires_at:
            return None
        return (self.ssl_expires_at - timezone.now().date()).days

    @property
    def health(self):
        """up / warn (ssl) / down / unknown"""
        if self.last_status == 'down':
            return 'down'
        if self.last_status == 'up':
            d = self.ssl_days_left
            if d is not None and d < 15:
                return 'warn'
            return 'up'
        return 'unknown'


class Command(models.Model):
    """Restart / deploy / maintenance commands (non-secret)."""
    infra = models.ForeignKey(ProjectInfra, on_delete=models.CASCADE, related_name='commands')
    label = models.CharField(max_length=100, help_text='e.g. Restart gunicorn')
    command = models.TextField()
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.label


class Credential(models.Model):
    KIND_CHOICES = [
        ('root_password', 'Server root password'),
        ('ssh_key', 'SSH private key / passphrase'),
        ('db_password', 'Database password'),
        ('env_secret', '.env secret'),
        ('keystore_password', '.jks keystore password'),
        ('api_key', 'API key / token'),
        ('panel_login', 'Hosting / panel login'),
        ('other', 'Other'),
    ]
    infra = models.ForeignKey(ProjectInfra, on_delete=models.CASCADE, related_name='credentials')
    kind = models.CharField(max_length=30, choices=KIND_CHOICES, default='other')
    label = models.CharField(max_length=150)
    username = models.CharField(max_length=150, blank=True)
    encrypted_value = models.TextField(editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_revealed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['kind', 'label']

    def __str__(self):
        return f'{self.label} [{self.get_kind_display()}]'

    def set_secret(self, plaintext):
        self.encrypted_value = crypto.encrypt(plaintext)

    def get_secret(self):
        return crypto.decrypt(self.encrypted_value)


class VaultProfile(models.Model):
    """Per-user Master PIN + optional TOTP."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='vault_profile')
    pin_hash = models.CharField(max_length=256, blank=True)
    totp_secret_encrypted = models.TextField(blank=True)
    totp_enabled = models.BooleanField(default=False)
    failed_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Vault profile: {self.user}'

    @property
    def is_locked_out(self):
        return bool(self.locked_until and self.locked_until > timezone.now())


class VaultAccessLog(models.Model):
    ACTIONS = [('unlock', 'Unlocked'), ('unlock_failed', 'Unlock failed'), ('reveal', 'Revealed'),
               ('copy', 'Copied'), ('create', 'Created'), ('update', 'Updated'), ('delete', 'Deleted')]
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    credential = models.ForeignKey(Credential, on_delete=models.SET_NULL, null=True, blank=True)
    credential_label = models.CharField(max_length=200, blank=True)
    action = models.CharField(max_length=20, choices=ACTIONS)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class Renewal(models.Model):
    KIND_CHOICES = [
        ('domain', 'Domain'), ('vps', 'VPS / Hosting'), ('ssl', 'SSL certificate'),
        ('amc', 'AMC contract'), ('email', 'Email / Workspace'), ('license', 'Software license'),
        ('other', 'Other'),
    ]
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    title = models.CharField(max_length=200, help_text='e.g. vthreesynergy.cloud domain')
    client = models.ForeignKey('clients.Client', on_delete=models.CASCADE, null=True, blank=True,
                               related_name='renewals')
    infra = models.ForeignKey(ProjectInfra, on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='renewals')
    expiry_date = models.DateField()
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                               help_text='What YOU pay per cycle')
    billed_to_client = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                           help_text='What you charge the client per cycle')
    cycle_months = models.PositiveSmallIntegerField(default=12)
    auto_renew = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    last_alert_level = models.CharField(max_length=10, blank=True)  # '30','15','7','0'
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['expiry_date']

    def __str__(self):
        return f'{self.title} ({self.expiry_date})'

    @property
    def days_left(self):
        return (self.expiry_date - timezone.now().date()).days

    @property
    def annual_cost(self):
        return (self.cost * 12) / max(self.cycle_months, 1)

    @property
    def annual_billed(self):
        return (self.billed_to_client * 12) / max(self.cycle_months, 1)


class MonitorCheck(models.Model):
    infra = models.ForeignKey(ProjectInfra, on_delete=models.CASCADE, related_name='checks')
    checked_at = models.DateTimeField(default=timezone.now)
    is_up = models.BooleanField()
    status_code = models.PositiveIntegerField(null=True, blank=True)
    response_ms = models.PositiveIntegerField(null=True, blank=True)
    error = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ['-checked_at']
        indexes = [models.Index(fields=['infra', '-checked_at'])]


class AlertLog(models.Model):
    CHANNELS = [('email', 'Email'), ('whatsapp', 'WhatsApp')]
    channel = models.CharField(max_length=10, choices=CHANNELS)
    subject = models.CharField(max_length=200)
    body = models.TextField()
    success = models.BooleanField(default=False)
    detail = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
