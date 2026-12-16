import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from rest_framework import viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.clients.models import Client

from .forms import CommandForm, CredentialForm, PinForm, ProjectInfraForm, RenewalForm
from .models import Command, Credential, ProjectInfra, Renewal, VaultAccessLog
from .serializers import ProjectInfraSerializer, RenewalSerializer
from .services import backup, finance, monitor, radar, vault_auth


def _ip(request):
    """Real client IP behind nginx/Cloudflare (falls back to REMOTE_ADDR)."""
    m = request.META
    for key in ('HTTP_CF_CONNECTING_IP', 'HTTP_X_REAL_IP'):
        if m.get(key):
            return m[key].strip()
    fwd = m.get('HTTP_X_FORWARDED_FOR', '')
    if fwd:
        return fwd.split(',')[0].strip()
    return m.get('REMOTE_ADDR') or None


def _log(request, action, cred=None, label=''):
    VaultAccessLog.objects.create(user=request.user, credential=cred, action=action,
                                  credential_label=label or (cred.label if cred else ''),
                                  ip_address=_ip(request))


def _json_body(request):
    try:
        return json.loads(request.body or '{}')
    except ValueError:
        return {}


# ───────────────────────── Command Center ─────────────────────────
@login_required
def command_center(request):
    qs = ProjectInfra.objects.select_related('client').prefetch_related('commands')
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(client__name__icontains=q) | Q(site_url__icontains=q) |
                       Q(server_ip__icontains=q))
    items = list(qs)
    counts = {'up': 0, 'down': 0, 'warn': 0, 'unknown': 0}
    for i in items:
        counts[i.health] += 1
    return render(request, 'infra/command_center.html', {
        'page_title': 'Command Center', 'items': items, 'counts': counts, 'q': q,
        'radar_summary': radar.build_radar()[1],
    })


@login_required
def infra_drawer(request, pk):
    """HTML fragment loaded into the slide-over drawer."""
    obj = get_object_or_404(ProjectInfra.objects.select_related('client', 'project')
                            .prefetch_related('commands', 'credentials', 'renewals'), pk=pk)
    checks = list(obj.checks.all()[:30])
    return render(request, 'infra/_drawer.html', {
        'o': obj, 'checks': checks, 'uptime7': monitor.uptime_percent(obj, 7),
        'command_form': CommandForm(), 'unlocked': vault_auth.is_unlocked(request),
    })


@login_required
def infra_create(request):
    form = ProjectInfraForm(request.POST or None, initial={'client': request.GET.get('client')})
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, f'{obj.name} added.')
        return redirect('infra:center')
    return render(request, 'infra/form.html', {'form': form, 'page_title': 'Add project infrastructure'})


@login_required
def infra_edit(request, pk):
    obj = get_object_or_404(ProjectInfra, pk=pk)
    form = ProjectInfraForm(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Saved.')
        return redirect('infra:center')
    return render(request, 'infra/form.html', {'form': form, 'obj': obj, 'page_title': f'Edit {obj.name}'})


@login_required
@require_POST
def infra_delete(request, pk):
    obj = get_object_or_404(ProjectInfra, pk=pk)
    obj.delete()
    messages.success(request, 'Deleted.')
    return redirect('infra:center')


@login_required
@require_POST
def command_add(request, pk):
    obj = get_object_or_404(ProjectInfra, pk=pk)
    form = CommandForm(request.POST)
    if form.is_valid():
        c = form.save(commit=False)
        c.infra = obj
        c.save()
    return redirect(f"{reverse('infra:drawer', args=[pk])}")


@login_required
@require_POST
def command_delete(request, pk):
    c = get_object_or_404(Command, pk=pk)
    infra_id = c.infra_id
    c.delete()
    return redirect(reverse('infra:drawer', args=[infra_id]))


@login_required
@require_POST
def check_now(request, pk):
    obj = get_object_or_404(ProjectInfra, pk=pk)
    if not obj.site_url:
        return JsonResponse({'ok': False, 'error': 'No site URL set'}, status=400)
    res = monitor.check_site(obj)
    obj.refresh_from_db()
    return JsonResponse({'ok': True, 'status': obj.last_status, 'ms': obj.last_response_ms,
                         'ssl_days': obj.ssl_days_left, 'error': res['error']})


# ───────────────────────── Vault ─────────────────────────
@login_required
def vault_home(request):
    profile = vault_auth.get_profile(request.user)
    creds = Credential.objects.select_related('infra__client')
    logs = VaultAccessLog.objects.select_related('user')[:15]
    return render(request, 'infra/vault.html', {
        'page_title': 'Credential Vault', 'profile': profile, 'has_pin': bool(profile.pin_hash),
        'unlocked': vault_auth.is_unlocked(request), 'seconds_left': vault_auth.unlock_seconds_left(request),
        'creds': creds, 'logs': logs, 'pin_form': PinForm(),
        'infra_list': ProjectInfra.objects.select_related('client'),
    })


@login_required
@require_POST
def vault_set_pin(request):
    profile = vault_auth.get_profile(request.user)
    form = PinForm(request.POST)
    if profile.pin_hash and not vault_auth.is_unlocked(request):
        messages.error(request, 'Unlock the vault before changing the PIN.')
    elif form.is_valid():
        vault_auth.set_pin(request.user, form.cleaned_data['pin'])
        messages.success(request, 'Master PIN saved.')
    else:
        messages.error(request, ' '.join(e for errs in form.errors.values() for e in errs))
    return redirect('infra:vault')


@login_required
@require_POST
def vault_unlock(request):
    data = _json_body(request) if request.content_type == 'application/json' else request.POST
    ok, msg = vault_auth.attempt_unlock(request, data.get('pin', ''), data.get('totp', ''))
    _log(request, 'unlock' if ok else 'unlock_failed', label='vault')
    status = 200 if ok else 403
    return JsonResponse({'ok': ok, 'message': msg, 'seconds': vault_auth.unlock_seconds_left(request),
                         'totp_required': vault_auth.get_profile(request.user).totp_enabled}, status=status)


@login_required
@require_POST
def vault_lock(request):
    vault_auth.lock(request)
    return JsonResponse({'ok': True})


@login_required
def vault_status(request):
    p = vault_auth.get_profile(request.user)
    return JsonResponse({'has_pin': bool(p.pin_hash), 'unlocked': vault_auth.is_unlocked(request),
                         'seconds': vault_auth.unlock_seconds_left(request), 'totp_required': p.totp_enabled})


@login_required
@require_POST
def vault_reveal(request, pk):
    if not vault_auth.is_unlocked(request):
        return JsonResponse({'ok': False, 'locked': True, 'message': 'Vault locked'}, status=403)
    cred = get_object_or_404(Credential, pk=pk)
    try:
        value = cred.get_secret()
    except ValueError as e:
        return JsonResponse({'ok': False, 'message': str(e)}, status=500)
    cred.last_revealed_at = timezone.now()
    cred.save(update_fields=['last_revealed_at'])
    _log(request, 'reveal', cred)
    resp = JsonResponse({'ok': True, 'value': value, 'username': cred.username})
    resp['Cache-Control'] = 'no-store'
    return resp


@login_required
@require_POST
def vault_log_copy(request, pk):
    cred = get_object_or_404(Credential, pk=pk)
    _log(request, 'copy', cred)
    return JsonResponse({'ok': True})


@login_required
def credential_create(request, infra_pk=None):
    if not vault_auth.is_unlocked(request):
        messages.warning(request, 'Unlock the vault first, then add the secret.')
        return redirect('infra:vault')
    infra = get_object_or_404(ProjectInfra, pk=infra_pk) if infra_pk else None
    if not infra and not ProjectInfra.objects.exists():
        messages.info(request, 'Pehle Command Center mein ek project/server add karo, phir uska password yahan save hoga.')
        return redirect('infra:create')
    initial = {'infra': request.GET.get('infra')} if not infra else {}
    form = CredentialForm(request.POST or None, hide_infra=bool(infra), initial=initial)
    if request.method == 'POST' and form.is_valid():
        c = form.save(commit=False)
        c.infra = infra or form.cleaned_data['infra']
        c.set_secret(form.cleaned_data['secret'])
        c.save()
        _log(request, 'create', c)
        messages.success(request, 'Credential stored (encrypted).')
        return redirect('infra:vault')
    return render(request, 'infra/credential_form.html', {'form': form, 'infra': infra, 'page_title': 'Add credential'})


@login_required
def credential_edit(request, pk):
    if not vault_auth.is_unlocked(request):
        messages.warning(request, 'Unlock the vault first.')
        return redirect('infra:vault')
    cred = get_object_or_404(Credential, pk=pk)
    form = CredentialForm(request.POST or None, instance=cred, hide_infra=True)
    if request.method == 'POST' and form.is_valid():
        c = form.save(commit=False)
        if form.cleaned_data['secret']:
            c.set_secret(form.cleaned_data['secret'])
        c.save()
        _log(request, 'update', c)
        messages.success(request, 'Credential updated.')
        return redirect('infra:vault')
    return render(request, 'infra/credential_form.html', {'form': form, 'infra': cred.infra, 'obj': cred,
                                                          'page_title': 'Edit credential'})


@login_required
@require_POST
def credential_delete(request, pk):
    if not vault_auth.is_unlocked(request):
        messages.warning(request, 'Unlock the vault first.')
        return redirect('infra:vault')
    cred = get_object_or_404(Credential, pk=pk)
    _log(request, 'delete', label=cred.label)
    cred.delete()
    messages.success(request, 'Credential deleted.')
    return redirect('infra:vault')


@login_required
def totp_setup(request):
    if not vault_auth.is_unlocked(request):
        messages.warning(request, 'Unlock the vault first.')
        return redirect('infra:vault')
    if request.method == 'POST':
        if vault_auth.confirm_totp(request.user, request.POST.get('code', '').strip()):
            messages.success(request, '2FA enabled. You will need your authenticator code to unlock.')
            return redirect('infra:vault')
        messages.error(request, 'Wrong code, try again.')
        secret = vault_auth.crypto.decrypt(vault_auth.get_profile(request.user).totp_secret_encrypted)
        uri = f'otpauth://totp/FreelancerCRM%20Vault:{request.user.username}?secret={secret}&issuer=FreelancerCRM%20Vault'
    else:
        secret, uri = vault_auth.start_totp_setup(request.user)
    return render(request, 'infra/totp_setup.html', {'secret': secret, 'qr': _qr_data_uri(uri), 'page_title': 'Enable 2FA'})


def _qr_data_uri(text):
    """Inline SVG QR (needs `qrcode`; falls back to manual key entry if missing)."""
    try:
        import base64
        import io
        import qrcode
        import qrcode.image.svg
        img = qrcode.make(text, image_factory=qrcode.image.svg.SvgPathImage)
        buf = io.BytesIO()
        img.save(buf)
        return 'data:image/svg+xml;base64,' + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return ''


# ───────────────────────── Expiry radar ─────────────────────────
@login_required
def radar_view(request):
    items, summary = radar.build_radar()
    return render(request, 'infra/radar.html', {'page_title': 'Expiry & AMC Radar', 'items': items,
                                                'summary': summary, 'renewals': Renewal.objects.select_related('client')})


@login_required
def renewal_create(request):
    form = RenewalForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Renewal added.')
        return redirect('infra:radar')
    return render(request, 'infra/renewal_form.html', {'form': form, 'page_title': 'Add renewal'})


@login_required
def renewal_edit(request, pk):
    obj = get_object_or_404(Renewal, pk=pk)
    form = RenewalForm(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Renewal updated.')
        return redirect('infra:radar')
    return render(request, 'infra/renewal_form.html', {'form': form, 'obj': obj, 'page_title': 'Edit renewal'})


@login_required
@require_POST
def renewal_delete(request, pk):
    get_object_or_404(Renewal, pk=pk).delete()
    messages.success(request, 'Deleted.')
    return redirect('infra:radar')


@login_required
@require_POST
def renewal_mark_renewed(request, pk):
    """Push expiry forward by one billing cycle and reset alert level."""
    from dateutil.relativedelta import relativedelta
    r = get_object_or_404(Renewal, pk=pk)
    r.expiry_date = r.expiry_date + relativedelta(months=r.cycle_months)
    r.last_alert_level = ''
    r.save()
    messages.success(request, f'{r.title} renewed until {r.expiry_date}.')
    return redirect('infra:radar')


# ───────────────────────── Finance ─────────────────────────
@login_required
def finance_view(request):
    try:
        year = int(request.GET.get('year', timezone.now().year))
    except ValueError:
        year = timezone.now().year
    summary = finance.finance_summary(year)
    series = finance.monthly_series(12)
    return render(request, 'infra/finance.html', {
        'page_title': 'Finance & Net Profit', 's': summary, 'series_json': json.dumps(series),
        'years': range(timezone.now().year, timezone.now().year - 5, -1),
        'top_json': json.dumps({'labels': [r['client'].display_name for r in summary['clients'][:8]],
                                'net': [float(r['net']) for r in summary['clients'][:8]]}),
    })


# ───────────────────────── Backup ─────────────────────────
@login_required
def backup_view(request):
    return render(request, 'infra/backup.html', {'page_title': 'Backup & Drive Sync',
                                                 'drive_ok': backup.drive_configured()})


@login_required
def backup_download(request, fmt):
    if fmt == 'zip':
        name, content = backup.build_zip()
        ctype = 'application/zip'
    elif fmt == 'md':
        name, content, ctype = 'master_backup.md', backup.build_markdown().encode(), 'text/markdown; charset=utf-8'
    elif fmt == 'pdf':
        name, content, ctype = 'master_backup.pdf', backup.build_pdf(), 'application/pdf'
    else:
        return HttpResponse(status=404)
    resp = HttpResponse(content, content_type=ctype)
    resp['Content-Disposition'] = f'attachment; filename="{name}"'
    return resp


@login_required
@require_POST
def backup_drive(request):
    if not backup.drive_configured():
        messages.error(request, 'Google Drive is not configured (see README_PREMIUM.md).')
        return redirect('infra:backup')
    try:
        name, content = backup.build_zip()
        link = backup.upload_to_drive(name, content)
        messages.success(request, f'Uploaded to Google Drive: {link}')
    except Exception as e:
        messages.error(request, f'Drive upload failed: {str(e)[:200]}')
    return redirect('infra:backup')


@login_required
def print_sheet(request):
    d = backup.collect()
    return render(request, 'infra/print_sheet.html', {'d': d, 'business': request.user})


# ───────────────────────── Command palette search ─────────────────────────
@login_required
def palette_search(request):
    """Static index for Ctrl+K. Never includes secrets."""
    items = []
    pages = [('Dashboard', 'dashboard:index'), ('Clients', 'clients:list'), ('Projects', 'projects:list'),
             ('Payments', 'payments:list'), ('Expenses', 'expenses:list'), ('Tasks', 'tasks:list'),
             ('Command Center', 'infra:center'), ('Credential Vault', 'infra:vault'),
             ('Expiry Radar', 'infra:radar'), ('Finance & Profit', 'infra:finance'),
             ('Backup & Drive', 'infra:backup')]
    for label, name in pages:
        items.append({'type': 'page', 'label': label, 'sub': 'Go to page', 'url': reverse(name)})
    for c in Client.objects.all()[:200]:
        items.append({'type': 'client', 'label': c.display_name, 'sub': f'Client · {c.phone}',
                      'url': reverse('clients:detail', args=[c.pk])})
    for i in ProjectInfra.objects.select_related('client').prefetch_related('commands'):
        base = {'sub': i.client.display_name}
        items.append({**base, 'type': 'infra', 'label': i.name, 'url': f"{reverse('infra:center')}?open={i.pk}"})
        if i.server_ip:
            items.append({**base, 'type': 'copy', 'label': f'Copy IP · {i.name}', 'sub': i.server_ip, 'copy': i.server_ip})
            if i.ssh_user:
                items.append({**base, 'type': 'copy', 'label': f'Copy SSH · {i.name}',
                              'sub': f'ssh {i.ssh_user}@{i.server_ip} -p {i.ssh_port}',
                              'copy': f'ssh {i.ssh_user}@{i.server_ip} -p {i.ssh_port}'})
        if i.github_url:
            items.append({**base, 'type': 'link', 'label': f'GitHub · {i.name}', 'sub': i.github_url, 'url': i.github_url})
        if i.site_url:
            items.append({**base, 'type': 'link', 'label': f'Open site · {i.name}', 'sub': i.site_url, 'url': i.site_url})
        for c in i.commands.all():
            items.append({**base, 'type': 'copy', 'label': f'{c.label} · {i.name}', 'sub': c.command[:80], 'copy': c.command})
    return JsonResponse({'items': items})


# ───────────────────────── REST API (for Next.js / Flutter later) ─────────────────────────
class InfraViewSet(viewsets.ModelViewSet):
    queryset = ProjectInfra.objects.select_related('client').prefetch_related('commands')
    serializer_class = ProjectInfraSerializer


class RenewalViewSet(viewsets.ModelViewSet):
    queryset = Renewal.objects.all()
    serializer_class = RenewalSerializer


@api_view(['GET'])
def api_radar(request):
    items, summary = radar.build_radar()
    for i in items:
        i['date'] = i['date'].isoformat()
        i['cost'] = float(i['cost'])
    return Response({'summary': summary, 'items': items})


@api_view(['GET'])
def api_finance(request):
    s = finance.finance_summary(int(request.GET.get('year', timezone.now().year)))
    clients = [{'client': r['client'].display_name, 'revenue': float(r['revenue']), 'expense': float(r['expense']),
                'infra_cost': float(r['infra_cost']), 'pending': float(r['pending']), 'net': float(r['net'])}
               for r in s['clients']]
    return Response({'year': s['year'], 'revenue': float(s['revenue']), 'expenses': float(s['expenses']),
                     'net_profit': float(s['net_profit']), 'pending': float(s['pending']), 'clients': clients,
                     'series': finance.monthly_series(12)})
