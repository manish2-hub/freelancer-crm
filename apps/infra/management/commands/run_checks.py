from django.core.management.base import BaseCommand

from apps.infra import tasks


class Command(BaseCommand):
    help = 'Run uptime/SSL checks and expiry alerts now (use from cron if you are not running Celery).'

    def add_arguments(self, parser):
        parser.add_argument('--expiry', action='store_true', help='Also run expiry alerts')

    def handle(self, *args, **opts):
        self.stdout.write(f'Sites: {tasks.check_all_sites()}')
        if opts['expiry']:
            self.stdout.write(f'Expiry alerts sent for: {tasks.expiry_alerts()} item(s)')
