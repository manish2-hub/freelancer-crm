from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

app_name = 'infra'

router = DefaultRouter()
router.register('infra', views.InfraViewSet, basename='api-infra')
router.register('renewals', views.RenewalViewSet, basename='api-renewals')

urlpatterns = [
    path('', views.command_center, name='center'),
    path('add/', views.infra_create, name='create'),
    path('<int:pk>/drawer/', views.infra_drawer, name='drawer'),
    path('<int:pk>/edit/', views.infra_edit, name='edit'),
    path('<int:pk>/delete/', views.infra_delete, name='delete'),
    path('<int:pk>/check/', views.check_now, name='check'),
    path('<int:pk>/commands/add/', views.command_add, name='command_add'),
    path('commands/<int:pk>/delete/', views.command_delete, name='command_delete'),

    path('vault/', views.vault_home, name='vault'),
    path('vault/pin/', views.vault_set_pin, name='vault_pin'),
    path('vault/unlock/', views.vault_unlock, name='vault_unlock'),
    path('vault/lock/', views.vault_lock, name='vault_lock'),
    path('vault/status/', views.vault_status, name='vault_status'),
    path('vault/2fa/', views.totp_setup, name='vault_2fa'),
    path('vault/credential/<int:pk>/reveal/', views.vault_reveal, name='reveal'),
    path('vault/credential/<int:pk>/copied/', views.vault_log_copy, name='copied'),
    path('vault/credential/<int:pk>/edit/', views.credential_edit, name='credential_edit'),
    path('vault/credential/<int:pk>/delete/', views.credential_delete, name='credential_delete'),
    path('vault/add/', views.credential_create, name='credential_new'),
    path('vault/add/<int:infra_pk>/', views.credential_create, name='credential_create'),

    path('radar/', views.radar_view, name='radar'),
    path('radar/add/', views.renewal_create, name='renewal_create'),
    path('radar/<int:pk>/edit/', views.renewal_edit, name='renewal_edit'),
    path('radar/<int:pk>/delete/', views.renewal_delete, name='renewal_delete'),
    path('radar/<int:pk>/renewed/', views.renewal_mark_renewed, name='renewal_renewed'),

    path('finance/', views.finance_view, name='finance'),

    path('backup/', views.backup_view, name='backup'),
    path('backup/download/<str:fmt>/', views.backup_download, name='backup_download'),
    path('backup/drive/', views.backup_drive, name='backup_drive'),
    path('backup/print/', views.print_sheet, name='print_sheet'),

    path('palette.json', views.palette_search, name='palette'),

    path('api/v1/radar/', views.api_radar, name='api-radar'),
    path('api/v1/finance/', views.api_finance, name='api-finance'),
    path('api/v1/', include(router.urls)),
]
