"""Application-level encryption at rest for sensitive columns (memory content, preference
values). Symmetric, Fernet-based (AES-128-CBC + HMAC, from the `cryptography` library — not a
hand-rolled cipher). See docs/PRIVACY.md for the full design and threat model.

Key management: `ENCRYPTION_KEY` in settings is the active key. Ciphertext is stored with a
key-version prefix (`v1:<fernet-token>`) so rotation is possible without a flag-day: register
a new key as v2 (encrypt with it going forward), keep v1 available for decrypting old rows
until a background job re-encrypts everything, then retire v1. This module implements the
versioned envelope and single-key encrypt/decrypt now; the *rotation job itself* (walking
every encrypted row and re-encrypting under the new key) isn't built in this pass — see
docs/PRIVACY.md "What's not built yet" for why that's a deliberate, separately-scoped op
task, not something to fake here.

Honest limitation: this protects data at rest in the database file/backups. It does NOT
protect data from the running application process itself (which holds the key and must
decrypt to serve requests) — that's what "encryption at rest" means and is not the same
claim as "the AI provider never sees plaintext" (it does — see docs/PRIVACY.md "What
encryption does and doesn't protect against").
"""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings

_KEY_VERSION = "v1"


class EncryptionError(Exception):
    pass


def _derive_fernet_key(raw_key: str) -> bytes:
    """Fernet requires a 32-byte urlsafe-base64 key. Rather than requiring the operator to
    generate one in that exact format, derive it deterministically from whatever secret
    string is configured — same approach as deriving a key from a passphrase, minus a KDF
    with a salt (acceptable here because ENCRYPTION_KEY is expected to already be
    high-entropy, generated via `Fernet.generate_key()` or equivalent — see .env.example)."""
    digest = hashlib.sha256(raw_key.encode()).digest()
    return base64.urlsafe_b64encode(digest)


def _get_fernet() -> Fernet:
    settings = get_settings()
    if not settings.encryption_key:
        raise EncryptionError(
            "ENCRYPTION_KEY is not set. Generate one with: "
            "python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\" "
            "and add it to backend/.env (see .env.example)."
        )
    return Fernet(_derive_fernet_key(settings.encryption_key))


def encrypt(plaintext: str) -> str:
    if plaintext is None:
        return plaintext
    fernet = _get_fernet()
    token = fernet.encrypt(plaintext.encode()).decode()
    return f"{_KEY_VERSION}:{token}"


def decrypt(ciphertext: str) -> str:
    if ciphertext is None:
        return ciphertext
    if ":" not in ciphertext:
        # Data written before encryption was added, or a raw value that was never
        # encrypted — see docs/PRIVACY.md "Migrating existing plaintext data".
        raise EncryptionError(
            "Value has no key-version prefix — it may be legacy plaintext. "
            "Run scripts/encrypt_existing_data.py before enabling encrypted reads on this data."
        )
    version, token = ciphertext.split(":", 1)
    if version != _KEY_VERSION:
        raise EncryptionError(f"Unknown encryption key version '{version}' — key rotation needed.")
    fernet = _get_fernet()
    try:
        return fernet.decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise EncryptionError("Decryption failed — wrong key or corrupted data.") from exc
