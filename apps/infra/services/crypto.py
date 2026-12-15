"""
AES-128-CBC + HMAC (Fernet) encryption for vault secrets.

Keys come from the VAULT_KEYS env var (comma separated, newest first) so keys
can be rotated: the first key encrypts, all keys can decrypt.
Generate one with:
    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
"""
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def _keys():
    raw = [k.strip() for k in getattr(settings, 'VAULT_KEYS', []) if k.strip()]
    if raw:
        return raw
    if settings.DEBUG:
        # Dev-only fallback derived from SECRET_KEY. NEVER rely on this in production.
        digest = hashlib.sha256(('vault:' + settings.SECRET_KEY).encode()).digest()
        return [base64.urlsafe_b64encode(digest).decode()]
    raise ImproperlyConfigured('VAULT_KEYS must be set when DEBUG=False.')


def _fernet():
    return MultiFernet([Fernet(k.encode()) for k in _keys()])


def encrypt(plaintext: str) -> str:
    return _fernet().encrypt((plaintext or '').encode()).decode()


def decrypt(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise ValueError('Cannot decrypt: wrong or missing VAULT_KEYS') from exc


def rotate(token: str) -> str:
    """Re-encrypt a token with the newest key."""
    return _fernet().rotate(token.encode()).decode()
