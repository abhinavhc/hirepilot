"""Clerk integration: verify session tokens and read verified emails.

How auth works:
1. The frontend signs the user in with Clerk and sends the session JWT as
   `Authorization: Bearer <token>`.
2. We verify the JWT signature against Clerk's public keys (JWKS).
3. We fetch the user's VERIFIED email addresses from Clerk's Backend API.
   Candidate matching uses only verified emails, never client-sent values.
"""
import time

import httpx
import jwt
from fastapi import HTTPException

from config.settings import settings
from utils.helpers import normalize_email

_jwks_cache: dict = {"keys": None, "fetched_at": 0.0}
_JWKS_TTL_SECONDS = 3600


async def _get_jwks() -> dict:
    now = time.time()
    if _jwks_cache["keys"] is None or now - _jwks_cache["fetched_at"] > _JWKS_TTL_SECONDS:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{settings.clerk_issuer_url}/.well-known/jwks.json")
            resp.raise_for_status()
            _jwks_cache["keys"] = resp.json()
            _jwks_cache["fetched_at"] = now
    return _jwks_cache["keys"]


async def verify_session_token(token: str) -> dict:
    """Verify a Clerk session JWT and return its claims."""
    try:
        header = jwt.get_unverified_header(token)
        jwks = await _get_jwks()
        key_data = next((k for k in jwks["keys"] if k["kid"] == header.get("kid")), None)
        if key_data is None:
            raise HTTPException(status_code=401, detail="Invalid session token")
        public_key = jwt.algorithms.RSAAlgorithm.from_jwk(key_data)
        claims = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            issuer=settings.clerk_issuer_url,
            options={"verify_aud": False},
        )
        return claims
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired session token")


async def get_verified_emails(clerk_user_id: str) -> list[str]:
    """Ask Clerk's Backend API for this user's verified email addresses."""
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            f"https://api.clerk.com/v1/users/{clerk_user_id}",
            headers={"Authorization": f"Bearer {settings.clerk_secret_key}"},
        )
        if resp.status_code != 200:
            raise HTTPException(status_code=401, detail="Could not load user profile")
        data = resp.json()
    emails = []
    for entry in data.get("email_addresses", []):
        verification = entry.get("verification") or {}
        if verification.get("status") == "verified":
            emails.append(normalize_email(entry["email_address"]))
    return emails
