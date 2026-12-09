import hashlib
import secrets

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ApiError
from app.models import ApiKey

KEY_PREFIX = "dpa_"

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


def generate_key() -> str:
    return KEY_PREFIX + secrets.token_urlsafe(32)


def require_api_key(
    raw_key: str | None = Security(api_key_header),
    session: Session = Depends(get_session),
) -> ApiKey:
    if not raw_key:
        raise ApiError(401, "unauthorized", "Missing API key (header X-API-Key).")
    api_key = session.scalar(select(ApiKey).where(ApiKey.key_hash == hash_key(raw_key)))
    if api_key is None or api_key.revoked_at is not None:
        raise ApiError(401, "unauthorized", "Invalid or revoked API key.")
    return api_key
