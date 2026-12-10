"""Local authentication and password verification."""

import hashlib
import hmac
import secrets

from hr_assistant import config


def generate_salt() -> str:
    """Generate a cryptographically secure random salt."""

    return secrets.token_hex(32)


def hash_password(password: str, salt: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256."""

    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        config.AUTH_HASH_ITERATIONS,
    ).hex()


def is_auth_configured() -> bool:
    """Check whether valid authentication credentials exist."""

    try:
        salt = bytes.fromhex(config.AUTH_PASSWORD_SALT)
        password_hash = bytes.fromhex(config.AUTH_PASSWORD_HASH)

        return (
            bool(config.AUTH_USERNAME.strip())
            and len(salt) == 32
            and len(password_hash) == 32
        )

    except (ValueError, TypeError):
        return False


def verify_credentials(username: str, password: str) -> bool:
    """Verify username and password securely."""

    if not is_auth_configured():
        return False

    if not isinstance(username, str):
        return False

    if not isinstance(password, str):
        return False

    if not username or not password:
        return False

    calculated_hash = hash_password(
        password,
        config.AUTH_PASSWORD_SALT,
    )

    username_valid = hmac.compare_digest(
        username.encode("utf-8"),
        config.AUTH_USERNAME.encode("utf-8"),
    )

    password_valid = hmac.compare_digest(
        calculated_hash,
        config.AUTH_PASSWORD_HASH,
    )

    return username_valid and password_valid