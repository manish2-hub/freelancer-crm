from django.urls import path
from . import views
app_name = 'reports'
urlpatterns = [
    path('', views.reports_index, name='index'),
    path('revenue/', views.revenue_report, name='revenue'),
    path('expenses/', views.expense_report, name='expenses'),
    path('clients/', views.client_report, name='clients'),
    path('projects/', views.project_report, name='projects'),
    path('export/excel/', views.export_excel, name='export_excel'),
]