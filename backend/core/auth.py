"""
Authentication Security Utilities
Description: Password hashing and JWT access-token handling
Version: 2.0
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from config import settings


# Password hashing
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)


# Only allow the configured algorithm.
# This prevents accidentally accepting an unexpected algorithm.
ALLOWED_JWT_ALGORITHMS = {"HS256"}


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.
    """
    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """
    Verify a plain-text password against its bcrypt hash.
    """
    return pwd_context.verify(
        plain_password,
        hashed_password,
    )


def create_access_token(data: dict) -> str:
    """
    Create a signed JWT access token.

    Required:
    - sub: user ID

    Added claims:
    - exp: expiration time
    - iat: issued-at time
    - type: access token
    """

    if settings.ALGORITHM not in ALLOWED_JWT_ALGORITHMS:
        raise RuntimeError(
            "Unsupported JWT algorithm configured."
        )

    if not settings.SECRET_KEY:
        raise RuntimeError(
            "SECRET_KEY is not configured."
        )

    if settings.SECRET_KEY == "change-this-in-production":
        raise RuntimeError(
            "Default SECRET_KEY cannot be used."
        )

    user_id = data.get("sub")

    if not user_id:
        raise ValueError(
            "JWT payload must contain a 'sub' claim."
        )

    now = datetime.now(timezone.utc)

    expire = now + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode = data.copy()

    to_encode.update(
        {
            "sub": str(user_id),
            "iat": now,
            "exp": expire,
            "type": "access",
        }
    )

    return jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def decode_token(token: str) -> Optional[dict]:
    """
    Decode and validate a JWT access token.

    Returns:
        Payload dictionary if valid.
        None if invalid, expired, or malformed.
    """

    if settings.ALGORITHM not in ALLOWED_JWT_ALGORITHMS:
        return None

    if not settings.SECRET_KEY:
        return None

    if settings.SECRET_KEY == "change-this-in-production":
        return None

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )

        user_id = payload.get("sub")
        token_type = payload.get("type")

        if not user_id:
            return None

        if token_type != "access":
            return None

        return payload

    except JWTError:
        return None