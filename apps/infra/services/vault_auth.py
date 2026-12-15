"""Master PIN + TOTP gate for revealing secrets. Unlock lasts a short time per session."""
import time

import pyotp
from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone

from ..models import VaultProfile
from . import crypto

SESSION_KEY = 'vault_unlocked_until'
UNLOCK_SECONDS = 5 * 60
MAX_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def get_profile(user):
    profile, _ = VaultProfile.objects.get_or_create(user=user)
    return profile


def has_pin(user):
    return bool(get_profile(user).pin_hash)


def set_pin(user, pin):
    p = get_profile(user)
    p.pin_hash = make_password(pin)
    p.failed_attempts = 0
    p.locked_until = None
    p.save()


def is_unlocked(request):
    return request.session.get(SESSION_KEY, 0) > time.time()


def lock(request):
    request.session.pop(SESSION_KEY, None)


def unlock_seconds_left(request):
    return max(0, int(request.session.get(SESSION_KEY, 0) - time.time()))


def start_totp_setup(user):
    """Create a (not yet enabled) secret and return provisioning URI."""
    p = get_profile(user)
    secret = pyotp.random_base32()
    p.totp_secret_encrypted = crypto.encrypt(secret)
    p.totp_enabled = False
    p.save()
    uri = pyotp.TOTP(secret).provisioning_uri(name=user.username, issuer_name='FreelancerCRM Vault')
    return secret, uri


def confirm_totp(user, code):
    p = get_profile(user)
    if not p.totp_secret_encrypted:
        return False
    secret = crypto.decrypt(p.totp_secret_encrypted)
    if pyotp.TOTP(secret).verify(code, valid_window=1):
        p.totp_enabled = True
        p.save()
        return True
    return False


def attempt_unlock(request, pin, totp_code=''):
    """Returns (ok, message)."""
    p = get_profile(request.user)
    if not p.pin_hash:
        return False, 'Set a Master PIN first.'
    if p.is_locked_out:
        mins = max(1, int((p.locked_until - timezone.now()).total_seconds() // 60) + 1)
        return False, f'Too many attempts. Try again in {mins} min.'

    ok = check_password(pin or '', p.pin_hash)
    if ok and p.totp_enabled:
        secret = crypto.decrypt(p.totp_secret_encrypted)
        ok = pyotp.TOTP(secret).verify((totp_code or '').strip(), valid_window=1)

    if not ok:
        p.failed_attempts += 1
        if p.failed_attempts >= MAX_ATTEMPTS:
            p.locked_until = timezone.now() + timezone.timedelta(minutes=LOCKOUT_MINUTES)
            p.failed_attempts = 0
        p.save()
        return False, 'Invalid PIN or code.'

    p.failed_attempts = 0
    p.locked_until = None
    p.save()
    request.session[SESSION_KEY] = time.time() + UNLOCK_SECONDS
    return True, 'Vault unlocked.'
