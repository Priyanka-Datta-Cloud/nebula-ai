"""Encryption core tests. See core/encryption.py and docs/PRIVACY.md."""

import os

import pytest

from app.core.encryption import EncryptionError, decrypt, encrypt


def test_encrypt_decrypt_round_trip():
    plaintext = "the user's favorite color is teal"
    ciphertext = encrypt(plaintext)

    assert ciphertext != plaintext
    assert ciphertext.startswith("v1:")
    assert decrypt(ciphertext) == plaintext


def test_ciphertext_does_not_contain_plaintext_substring():
    plaintext = "super secret project codename Nightingale"
    ciphertext = encrypt(plaintext)
    assert "Nightingale" not in ciphertext
    assert "secret" not in ciphertext


def test_decrypt_rejects_missing_version_prefix():
    with pytest.raises(EncryptionError, match="key-version prefix"):
        decrypt("not-actually-encrypted-plaintext")


def test_decrypt_rejects_unknown_version():
    with pytest.raises(EncryptionError, match="Unknown encryption key version"):
        decrypt("v99:some-token")


def test_decrypt_rejects_corrupted_ciphertext():
    ciphertext = encrypt("real data")
    corrupted = ciphertext[:-4] + "xxxx"
    with pytest.raises(EncryptionError, match="Decryption failed"):
        decrypt(corrupted)


def test_none_passes_through_unchanged():
    assert encrypt(None) is None
    assert decrypt(None) is None
