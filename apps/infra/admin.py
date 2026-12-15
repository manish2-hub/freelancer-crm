from django.contrib import admin

from .models import AlertLog, Command, Credential, MonitorCheck, ProjectInfra, Renewal, VaultAccessLog


class CommandInline(admin.TabularInline):
    model = Command
    extra = 0


@admin.register(ProjectInfra)
class ProjectInfraAdmin(admin.ModelAdmin):
    list_display = ('name', 'client', 'site_url', 'server_ip', 'last_status', 'ssl_expires_at')
    inlines = [CommandInline]


@admin.register(Credential)
class CredentialAdmin(admin.ModelAdmin):
    list_display = ('label', 'kind', 'infra', 'updated_at')
    exclude = ('encrypted_value',)          # never show ciphertext in admin
    readonly_fields = ('last_revealed_at',)


admin.site.register(Renewal)
admin.site.register(AlertLog)
admin.site.register(MonitorCheck)
admin.site.register(VaultAccessLog)
