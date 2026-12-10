"""Auth dependencies used by routes.

- `require_user`: any signed-in Clerk user. Verifies the token, loads
  verified emails, upserts our user record.
- `require_company_user`: signed-in user who owns a company workspace.
  Every recruiter route uses this, which enforces company isolation.
"""
from fastapi import Depends, Header, HTTPException

from models import user_model
from services import clerk_service


async def require_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.removeprefix("Bearer ").strip()
    claims = await clerk_service.verify_session_token(token)
    clerk_id = claims["sub"]
    emails = await clerk_service.get_verified_emails(clerk_id)
    user = await user_model.upsert_user(clerk_id, emails)
    user["verified_emails"] = emails
    return user


async def require_company_user(user: dict = Depends(require_user)) -> dict:
    if not user.get("company_id"):
        raise HTTPException(status_code=403, detail="Create a company workspace first")
    return user
