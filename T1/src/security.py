"""Password hashing (mitigation: salted password hashing)."""
import hashlib
import os
import secrets


from cryptography.exceptions import InvalidKey
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt


def _scrypt(salt: bytes) -> Scrypt:
    # n, r and p control how slow and memory-hungry each hash is (about 32 MB).
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=3)


def hash_password(password: str) -> str:
    """Return "salt$hash" in hex. A new random salt is used every time."""
    salt = os.urandom(16)
    key = _scrypt(salt).derive(password.encode())
    return f"{salt.hex()}${key.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a value made by hash_password."""
    salt_hex, key_hex = stored.split("$")
    try:
        _scrypt(bytes.fromhex(salt_hex)).verify(password.encode(), bytes.fromhex(key_hex))
        return True
    except InvalidKey:
        return False

        
# Checked when a username does not exist, so both failures take about as long.
DUMMY_HASH = hash_password(secrets.token_hex(16))


def new_token() -> str:
    """A random token that cannot be guessed."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Tokens are long and random, so a fast hash is enough (unlike passwords)."""
    return hashlib.sha256(token.encode()).hexdigest()