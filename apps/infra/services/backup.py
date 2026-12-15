"""
Master backup: NON-SENSITIVE records -> Markdown + PDF (+ ZIP), optional Google Drive upload.
Credentials are never included (not even encrypted).
"""
import io
import zipfile
from datetime import datetime

from django.conf import settings
from django.utils import timezone

from apps.clients.models import Client
from apps.maintenance.models import MaintenanceContract

from ..models import ProjectInfra, Renewal
from . import radar


def collect():
    return {
        'generated': timezone.localtime().strftime('%d %b %Y, %H:%M'),
        'clients': Client.objects.prefetch_related('projects').all(),
        'infra': ProjectInfra.objects.select_related('client', 'project').prefetch_related('commands').all(),
        'renewals': Renewal.objects.filter(is_active=True).select_related('client'),
        'contracts': MaintenanceContract.objects.select_related('client').all(),
        'radar': radar.build_radar()[0],
    }


def build_markdown(data=None):
    d = data or collect()
    L = [f'# Master Backup — {settings.BUSINESS_NAME}', f'_Generated {d["generated"]}_', '',
         '> Passwords and secrets are NOT included. They live only in the encrypted vault.', '']
    L += ['## Expiry radar', '', '| Item | Client | Type | Date | Days left |', '|---|---|---|---|---|']
    for i in d['radar']:
        L.append(f'| {i["title"]} | {i["client"]} | {i["kind_label"]} | {i["date"]} | {i["days"]} |')
    L += ['', '## Infrastructure', '']
    for x in d['infra']:
        L += [f'### {x.name} — {x.client.display_name}',
              f'- Site: {x.site_url or "-"}', f'- Server: {x.server_ip or "-"} (ssh {x.ssh_user}@:{x.ssh_port}, {x.provider or "-"})',
              f'- Server path: `{x.server_path or "-"}`', f'- Local path: `{x.local_path or "-"}`',
              f'- GitHub: {x.github_url or "-"}',
              f'- DB: {x.db_engine or "-"} / {x.db_name or "-"} / user {x.db_user or "-"} @ {x.db_host or "-"}']
        if x.notes:
            L.append(f'- Notes: {x.notes}')
        for c in x.commands.all():
            L += ['', f'**{c.label}**', '```bash', c.command, '```']
        L.append('')
    L += ['## Clients & projects', '']
    for c in d['clients']:
        L.append(f'### {c.display_name} ({c.status})')
        L.append(f'- {c.name} · {c.phone} · {c.email or "-"}')
        for p in c.projects.all():
            L.append(f'  - {p.project_name} — {p.get_status_display()} — ₹{p.project_cost} (pending ₹{p.remaining_amount})')
        L.append('')
    L += ['## AMC contracts', '']
    for c in d['contracts']:
        L.append(f'- {c.client.display_name}: {c.contract_name} — ₹{c.yearly_cost}/yr — renews {c.renewal_date} ({c.get_status_display()})')
    return '\n'.join(L) + '\n'


def build_pdf(data=None):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    d = data or collect()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm, title='Master Backup')
    st = getSampleStyleSheet()
    esc = lambda s: str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    story = [Paragraph(f'Master Backup — {esc(settings.BUSINESS_NAME)}', st['Title']),
             Paragraph(f'Generated {d["generated"]}. Secrets are not included.', st['Normal']), Spacer(1, 8)]

    def table(head, rows, widths=None):
        t = Table([head] + rows, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0B0F19')),
                               ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                               ('FONTSIZE', (0, 0), (-1, -1), 8),
                               ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#cbd5e1')),
                               ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                               ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f1f5f9')])]))
        return t

    P = lambda s: Paragraph(esc(s), st['BodyText'])
    story.append(Paragraph('Expiry radar', st['Heading2']))
    story.append(table(['Item', 'Client', 'Type', 'Date', 'Days'],
                       [[P(i['title']), P(i['client']), P(i['kind_label']), str(i['date']), str(i['days'])]
                        for i in d['radar']] or [['-'] * 5]))
    story.append(Paragraph('Infrastructure', st['Heading2']))
    story.append(table(['Project', 'Site / Server', 'Paths', 'GitHub / DB'],
                       [[P(f'{x.name} ({x.client.display_name})'),
                         P(f'{x.site_url}  {x.server_ip or ""}'),
                         P(f'srv: {x.server_path}  pc: {x.local_path}'),
                         P(f'{x.github_url}  {x.db_engine} {x.db_name}')] for x in d['infra']] or [['-'] * 4],
                       [40 * mm, 45 * mm, 50 * mm, 45 * mm]))
    story.append(Paragraph('Clients', st['Heading2']))
    story.append(table(['Client', 'Contact', 'Status', 'Projects'],
                       [[P(c.display_name), P(f'{c.phone} {c.email}'), c.status,
                         P(', '.join(p.project_name for p in c.projects.all()))] for c in d['clients']] or [['-'] * 4],
                       [45 * mm, 50 * mm, 20 * mm, 65 * mm]))
    doc.build(story)
    return buf.getvalue()


def build_zip():
    d = collect()
    stamp = datetime.now().strftime('%Y%m%d_%H%M')
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(f'master_backup_{stamp}.md', build_markdown(d))
        z.writestr(f'master_backup_{stamp}.pdf', build_pdf(d))
    return f'master_backup_{stamp}.zip', mem.getvalue()


def drive_configured():
    return bool(getattr(settings, 'GDRIVE_SERVICE_ACCOUNT_FILE', '') and getattr(settings, 'GDRIVE_FOLDER_ID', ''))


def upload_to_drive(filename, content, mimetype='application/zip'):
    """Upload via a Google service account. Share the target Drive folder with the service account's email."""
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseUpload

    creds = service_account.Credentials.from_service_account_file(
        settings.GDRIVE_SERVICE_ACCOUNT_FILE, scopes=['https://www.googleapis.com/auth/drive.file'])
    svc = build('drive', 'v3', credentials=creds, cache_discovery=False)
    media = MediaIoBaseUpload(io.BytesIO(content), mimetype=mimetype, resumable=False)
    f = svc.files().create(body={'name': filename, 'parents': [settings.GDRIVE_FOLDER_ID]},
                           media_body=media, fields='id,webViewLink', supportsAllDrives=True).execute()
    return f.get('webViewLink') or f.get('id')
