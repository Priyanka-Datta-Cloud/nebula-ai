"""SQLAlchemy TypeDecorator: makes a column transparently encrypted. Application code reads
and writes plaintext Python strings as normal; the ORM handles encrypt-on-write,
decrypt-on-read. See core/encryption.py for the underlying crypto."""

from sqlalchemy import Text, TypeDecorator

from app.core.encryption import decrypt, encrypt


class EncryptedString(TypeDecorator):
    """Use in place of `Text`/`String` for any column holding sensitive plaintext. The
    underlying DB column stores ciphertext (which is why this doesn't require an Alembic
    schema migration to adopt — the column type is still a string at the DB level; only the
    Python-side representation changes). Existing plaintext rows must be migrated with
    scripts/encrypt_existing_data.py before this is applied, or reads will raise
    EncryptionError — see core/encryption.py."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect) -> str | None:
        if value is None:
            return None
        return encrypt(value)

    def process_result_value(self, value: str | None, dialect) -> str | None:
        if value is None:
            return None
        return decrypt(value)
