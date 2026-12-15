"""
Global context processor for all templates
"""
from django.utils import timezone
from apps.tasks.models import Task
from apps.maintenance.models import MaintenanceContract


def global_context(request):
    if not request.user.is_authenticated:
        return {}
    
    today = timezone.now().date()
    
    # Overdue tasks count
    overdue_tasks = Task.objects.filter(
        status__in=['pending', 'in_progress'],
        due_date__lt=timezone.now()
    ).count()
    
    # Expiring maintenance contracts (next 30 days)
    expiring_contracts = MaintenanceContract.objects.filter(
        status__in=['active', 'expiring_soon'],
        renewal_date__lte=today + timezone.timedelta(days=30),
        renewal_date__gte=today
    ).count()
    
    # Get user profile
    profile = None
    if hasattr(request.user, 'profile'):
        profile = request.user.profile
    
    return {
        'overdue_tasks_count': overdue_tasks,
        'expiring_contracts_count': expiring_contracts,
        'user_profile': profile,
        'current_year': today.year,
        'today': today,
    }
