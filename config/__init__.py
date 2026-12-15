try:
    from .celery import app as celery_app
    __all__ = ('celery_app',)
except ImportError:  # Celery not installed: app still runs, background jobs via `manage.py run_checks`
    pass
