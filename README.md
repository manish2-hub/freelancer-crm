# FreelancerCRM - Professional Business Management System

A full-featured Django CRM/ERP system built for freelancers and small agencies.

---

## Tech Stack
- **Backend**: Django 4.2, Python 3.10+
- **Database**: PostgreSQL
- **Frontend**: Bootstrap 5, JavaScript, Chart.js
- **Design**: Mobile-First, Responsive

---

## Features
- **Dashboard** — Real-time stats, revenue/expense charts, recent activity
- **Client Management** — Full profiles, activity timeline, revenue tracking
- **Lead CRM** — Pipeline stages, follow-up tracking, lead conversion
- **Project Management** — Status tracking, progress %, overdue alerts
- **Payment Tracking** — Advance/partial/final payments, auto-calculation
- **Maintenance/AMC** — Recurring contracts, renewal alerts
- **Expense Management** — Category-wise, monthly/yearly reports
- **Task Management** — Priorities, deadlines, project linking
- **Document Manager** — Upload/download, client & project-wise storage
- **Notes System** — Pinnable notes with color coding
- **Reports** — Revenue, expense, client, project reports + Excel export
- **Dark Mode** — Toggle between light and dark themes
- **Authentication** — Secure login, profile management, password change

---

## Quick Start

### 1. Clone & Setup

```bash
git clone <repo-url>
cd freelancer_crm
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements/base.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your database credentials and settings
```

### 3. Setup Database

```bash
# Create PostgreSQL database
psql -U postgres -c "CREATE DATABASE freelancer_crm;"

# Run migrations
python manage.py migrate

# Create admin user + sample data
python manage.py setup_crm --username admin --password admin123 --sample-data
```

### 4. Collect Static Files

```bash
python manage.py collectstatic --noinput
```

### 5. Run Development Server

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000 → redirects to Dashboard
Login: **admin** / **admin123**

---

## Project Structure

```
freelancer_crm/
├── config/                    # Django configuration
│   ├── settings/
│   │   ├── base.py           # Shared settings
│   │   ├── development.py    # Dev settings
│   │   └── production.py     # Prod settings
│   ├── urls.py               # Root URL config
│   ├── wsgi.py
│   └── asgi.py
│
├── apps/
│   ├── authentication/        # Login, profile, password
│   ├── dashboard/             # Main dashboard + analytics
│   ├── clients/               # Client management
│   ├── leads/                 # Lead CRM + pipeline
│   ├── projects/              # Project tracking
│   ├── payments/              # Payment recording
│   ├── maintenance/           # AMC contracts
│   ├── expenses/              # Expense tracking
│   ├── tasks/                 # Task management
│   ├── documents/             # File storage
│   ├── notes/                 # Notes system
│   └── reports/               # Reports + exports
│
├── templates/                 # HTML templates
│   ├── base.html             # Master layout
│   ├── auth/                 # Login, profile
│   ├── dashboard/            # Dashboard
│   ├── clients/              # Client pages
│   ├── leads/                # Lead pages
│   ├── projects/             # Project pages
│   ├── payments/             # Payment pages
│   ├── maintenance/          # Contract pages
│   ├── expenses/             # Expense pages
│   ├── tasks/                # Task pages
│   ├── documents/            # Document pages
│   ├── notes/                # Notes pages
│   ├── reports/              # Report pages
│   ├── partials/             # Reusable components
│   └── errors/               # 404, 500 pages
│
├── static/
│   ├── css/style.css         # Main stylesheet
│   └── js/app.js             # Main JavaScript
│
├── media/                    # User uploaded files (gitignored)
├── requirements/
│   ├── base.txt              # All dependencies
│   └── ...
├── manage.py
├── .env.example
└── .gitignore
```

---

## Production Deployment (Ubuntu + Nginx + Gunicorn)

### 1. Server Setup

```bash
sudo apt update
sudo apt install python3-pip python3-venv postgresql nginx
```

### 2. Create DB

```bash
sudo -u postgres psql
CREATE DATABASE freelancer_crm;
CREATE USER crm_user WITH PASSWORD 'strongpassword';
GRANT ALL PRIVILEGES ON DATABASE freelancer_crm TO crm_user;
```

### 3. Deploy App

```bash
git clone <repo> /var/www/freelancer_crm
cd /var/www/freelancer_crm
python3 -m venv venv
source venv/bin/activate
pip install -r requirements/base.txt
cp .env.example .env
# Edit .env: DEBUG=False, proper DB creds, SECRET_KEY
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py setup_crm --username admin --password YourStrongPassword
```

### 4. Gunicorn Service

Create `/etc/systemd/system/freelancercrm.service`:
```ini
[Unit]
Description=FreelancerCRM Django App
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/freelancer_crm
ExecStart=/var/www/freelancer_crm/venv/bin/gunicorn config.wsgi:application --bind unix:/run/freelancercrm.sock --workers 3
Restart=always
EnvironmentFile=/var/www/freelancer_crm/.env

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable freelancercrm
sudo systemctl start freelancercrm
```

### 5. Nginx Config

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location = /favicon.ico { access_log off; log_not_found off; }

    location /static/ {
        root /var/www/freelancer_crm;
    }

    location /media/ {
        root /var/www/freelancer_crm;
    }

    location / {
        include proxy_params;
        proxy_pass http://unix:/run/freelancercrm.sock;
    }
}
```

```bash
sudo nginx -t
sudo systemctl reload nginx
```

---

## Environment Variables Reference

| Variable | Description | Example |
|----------|-------------|---------|
| SECRET_KEY | Django secret key | random-string-50+ |
| DEBUG | Debug mode | False (production) |
| DB_NAME | PostgreSQL DB name | freelancer_crm |
| DB_USER | DB username | postgres |
| DB_PASSWORD | DB password | yourpassword |
| DB_HOST | DB host | localhost |
| EMAIL_HOST_USER | Gmail address | you@gmail.com |
| EMAIL_HOST_PASSWORD | Gmail app password | xxxx-xxxx |
| BUSINESS_NAME | Your business name | My Agency |

---

## Future Roadmap (SaaS-Ready Architecture)

- [ ] Multi-tenant support
- [ ] Employee & team management
- [ ] Role-based permissions (admin/manager/employee)
- [ ] WhatsApp API integration (Twilio/WATI)
- [ ] Automated invoice generation (PDF)
- [ ] Client portal (read-only access)
- [ ] Email automation & reminders
- [ ] Stripe/Razorpay payment gateway
- [ ] Mobile app (React Native)
- [ ] Advanced analytics & forecasting

---

## Support & Customization

This is a professional-grade system. For customization:
- Add new service types in `leads/models.py` and `projects/models.py`
- Add expense categories in `expenses/models.py`
- Customize dashboard stats in `dashboard/views.py`
- Add new report types in `reports/views.py`

---

Built with Django 4.2, Bootstrap 5, and PostgreSQL.
