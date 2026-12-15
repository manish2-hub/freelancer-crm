"""
Management command to create initial superuser and sample data
Usage: python manage.py setup_crm
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User


class Command(BaseCommand):
    help = 'Setup FreelancerCRM with initial admin user'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='admin', help='Admin username')
        parser.add_argument('--password', default='admin123', help='Admin password')
        parser.add_argument('--email', default='admin@example.com', help='Admin email')
        parser.add_argument('--sample-data', action='store_true', help='Create sample data')

    def handle(self, *args, **options):
        username = options['username']
        password = options['password']
        email = options['email']

        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.WARNING(f'User "{username}" already exists'))
        else:
            user = User.objects.create_superuser(username=username, password=password, email=email)
            user.first_name = 'Admin'
            user.last_name = 'User'
            user.save()
            self.stdout.write(self.style.SUCCESS(f'Superuser "{username}" created with password "{password}"'))

        if options['sample_data']:
            self._create_sample_data()

    def _create_sample_data(self):
        from apps.clients.models import Client
        from apps.leads.models import Lead
        from apps.projects.models import Project
        from apps.expenses.models import Expense
        from apps.tasks.models import Task
        from apps.maintenance.models import MaintenanceContract
        from apps.payments.models import Payment
        from django.contrib.auth.models import User
        from django.utils import timezone
        import datetime

        user = User.objects.first()
        today = timezone.now().date()

        # Sample Clients
        clients_data = [
            {'name': 'Rajesh Kumar', 'company_name': 'Kumar Technologies', 'phone': '9876543210', 'email': 'rajesh@kumartech.com', 'source': 'referral', 'city': 'Mumbai'},
            {'name': 'Priya Sharma', 'company_name': 'Sharma Enterprises', 'phone': '9765432109', 'email': 'priya@sharma.com', 'source': 'linkedin', 'city': 'Delhi'},
            {'name': 'Amit Singh', 'company_name': 'Singh Solutions', 'phone': '9654321098', 'email': 'amit@singhs.com', 'source': 'website', 'city': 'Bangalore'},
        ]
        clients = []
        for data in clients_data:
            client, created = Client.objects.get_or_create(phone=data['phone'], defaults={**data, 'created_by': user})
            clients.append(client)
            if created:
                self.stdout.write(f'  Client: {client.name}')

        # Sample Leads
        leads_data = [
            {'name': 'Vikram Patel', 'company': 'Patel Corp', 'phone': '9543210987', 'service_interested': 'web_development', 'budget': 50000, 'status': 'new', 'source': 'instagram'},
            {'name': 'Sunita Joshi', 'company': '', 'phone': '9432109876', 'service_interested': 'seo', 'budget': 15000, 'status': 'contacted', 'source': 'google'},
            {'name': 'Rohit Mehta', 'company': 'Mehta Retail', 'phone': '9321098765', 'service_interested': 'digital_marketing', 'budget': 30000, 'status': 'proposal_sent', 'source': 'referral'},
        ]
        for data in leads_data:
            lead, created = Lead.objects.get_or_create(phone=data['phone'], defaults={**data, 'created_by': user})
            if created:
                self.stdout.write(f'  Lead: {lead.name}')

        # Sample Projects
        if clients:
            projects_data = [
                {'project_name': 'E-commerce Website', 'client': clients[0], 'service_type': 'web_development', 'start_date': today - datetime.timedelta(days=30), 'deadline': today + datetime.timedelta(days=30), 'project_cost': 85000, 'status': 'in_progress', 'priority': 'high', 'progress_percentage': 60},
                {'project_name': 'Mobile App Development', 'client': clients[1], 'service_type': 'mobile_app', 'start_date': today - datetime.timedelta(days=60), 'deadline': today - datetime.timedelta(days=5), 'project_cost': 150000, 'status': 'completed', 'priority': 'high', 'progress_percentage': 100},
                {'project_name': 'SEO Campaign Q4', 'client': clients[2], 'service_type': 'seo', 'start_date': today - datetime.timedelta(days=15), 'deadline': today + datetime.timedelta(days=75), 'project_cost': 24000, 'status': 'in_progress', 'priority': 'medium', 'progress_percentage': 25},
            ]
            projects = []
            for data in projects_data:
                project, created = Project.objects.get_or_create(project_name=data['project_name'], client=data['client'], defaults={**data, 'created_by': user})
                projects.append(project)
                if created:
                    self.stdout.write(f'  Project: {project.project_name}')

            # Sample Payments
            if projects:
                payments_data = [
                    {'project': projects[0], 'amount': 42500, 'payment_type': 'advance', 'payment_mode': 'bank_transfer', 'payment_date': today - datetime.timedelta(days=28), 'status': 'completed'},
                    {'project': projects[1], 'amount': 75000, 'payment_type': 'advance', 'payment_mode': 'upi', 'payment_date': today - datetime.timedelta(days=58), 'status': 'completed'},
                    {'project': projects[1], 'amount': 75000, 'payment_type': 'final', 'payment_mode': 'bank_transfer', 'payment_date': today - datetime.timedelta(days=7), 'status': 'completed'},
                    {'project': projects[2], 'amount': 8000, 'payment_type': 'advance', 'payment_mode': 'upi', 'payment_date': today - datetime.timedelta(days=14), 'status': 'completed'},
                ]
                for data in payments_data:
                    Payment.objects.get_or_create(project=data['project'], amount=data['amount'], payment_type=data['payment_type'], defaults={**data, 'created_by': user})

                # Maintenance Contract
                MaintenanceContract.objects.get_or_create(
                    contract_name='E-commerce Annual Maintenance',
                    defaults={'client': clients[0], 'project': projects[1], 'billing_cycle': 'monthly', 'monthly_cost': 5000, 'yearly_cost': 60000, 'start_date': today, 'renewal_date': today + datetime.timedelta(days=365), 'status': 'active', 'created_by': user}
                )

        # Sample Expenses
        expenses_data = [
            {'title': 'AWS VPS Server', 'category': 'vps_hosting', 'amount': 3500, 'expense_date': today - datetime.timedelta(days=5), 'payment_mode': 'credit_card', 'vendor': 'Amazon AWS'},
            {'title': 'Domain Renewals', 'category': 'domain', 'amount': 1200, 'expense_date': today - datetime.timedelta(days=10), 'payment_mode': 'credit_card', 'vendor': 'GoDaddy'},
            {'title': 'Adobe Creative Cloud', 'category': 'software_tools', 'amount': 4200, 'expense_date': today - datetime.timedelta(days=3), 'payment_mode': 'credit_card', 'vendor': 'Adobe'},
            {'title': 'Facebook Ads', 'category': 'marketing', 'amount': 8000, 'expense_date': today - datetime.timedelta(days=15), 'payment_mode': 'credit_card', 'vendor': 'Meta'},
        ]
        for data in expenses_data:
            Expense.objects.get_or_create(title=data['title'], expense_date=data['expense_date'], defaults={**data, 'created_by': user})

        # Sample Tasks
        tasks_data = [
            {'title': 'Send proposal to new client', 'status': 'pending', 'priority': 'high', 'due_date': timezone.now() + datetime.timedelta(days=2)},
            {'title': 'Update project documentation', 'status': 'in_progress', 'priority': 'medium', 'due_date': timezone.now() + datetime.timedelta(days=5)},
            {'title': 'Follow up with Vikram Patel lead', 'status': 'pending', 'priority': 'high', 'due_date': timezone.now() + datetime.timedelta(days=1)},
            {'title': 'Renew SSL certificate', 'status': 'pending', 'priority': 'urgent', 'due_date': timezone.now() - datetime.timedelta(hours=2)},
        ]
        for data in tasks_data:
            Task.objects.get_or_create(title=data['title'], defaults={**data, 'created_by': user})

        self.stdout.write(self.style.SUCCESS('Sample data created successfully!'))
