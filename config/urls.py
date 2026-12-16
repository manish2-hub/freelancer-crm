"""
FreelancerCRM URL Configuration
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView, TemplateView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path('favicon.ico', RedirectView.as_view(url=settings.STATIC_URL + 'favicon.ico', permanent=True)),
    path('django-admin/', admin.site.urls),
    path('', RedirectView.as_view(url='/dashboard/', permanent=False), name='home'),
    path('auth/', include('apps.authentication.urls', namespace='auth')),
    path('dashboard/', include('apps.dashboard.urls', namespace='dashboard')),
    path('clients/', include('apps.clients.urls', namespace='clients')),
    path('leads/', include('apps.leads.urls', namespace='leads')),
    path('projects/', include('apps.projects.urls', namespace='projects')),
    path('payments/', include('apps.payments.urls', namespace='payments')),
    path('maintenance/', include('apps.maintenance.urls', namespace='maintenance')),
    path('expenses/', include('apps.expenses.urls', namespace='expenses')),
    path('tasks/', include('apps.tasks.urls', namespace='tasks')),
    path('documents/', include('apps.documents.urls', namespace='documents')),
    path('notes/', include('apps.notes.urls', namespace='notes')),
    path('reports/', include('apps.reports.urls', namespace='reports')),
    path('infra/', include('apps.infra.urls', namespace='infra')),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('manifest.webmanifest', TemplateView.as_view(template_name='pwa/manifest.webmanifest',
                                                     content_type='application/manifest+json'), name='pwa_manifest'),
    path('sw.js', TemplateView.as_view(template_name='pwa/sw.js', content_type='application/javascript'), name='pwa_sw'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

handler404 = 'apps.dashboard.views.error_404'
handler500 = 'apps.dashboard.views.error_500'
