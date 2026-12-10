"""Route declarations only — no business logic here.
Each route wires a path + method to a controller function and declares
which auth dependency guards it. (Express-style layering.)
"""
from fastapi import APIRouter, Depends

from controllers import (
    attempt_controller,
    candidate_controller,
    company_controller,
    interview_controller,
)
from middleware.auth_middleware import require_company_user, require_user
from models import company_model
from schemas.schemas import CompanyCreate, InterviewCreate, InvitesCreate
from utils.serializers import company_view

router = APIRouter(prefix="/api")


# ---- Identity ----
@router.get("/me")
async def me(user: dict = Depends(require_user)):
    company = None
    if user.get("company_id"):
        doc = await company_model.get_company(user["company_id"])
        company = company_view(doc) if doc else None
    return {"clerk_id": user["clerk_id"], "emails": user["verified_emails"], "company": company}


# ---- Recruiter ----
@router.post("/companies", status_code=201)
async def create_company(payload: CompanyCreate, user: dict = Depends(require_user)):
    return await company_controller.create_company(user, payload)


@router.post("/interviews", status_code=201)
async def create_interview(payload: InterviewCreate, user: dict = Depends(require_company_user)):
    return await interview_controller.create_interview(user, payload)


@router.get("/interviews")
async def list_interviews(user: dict = Depends(require_company_user)):
    return await interview_controller.list_interviews(user)


@router.get("/interviews/{interview_id}")
async def interview_detail(interview_id: str, user: dict = Depends(require_company_user)):
    return await interview_controller.get_interview_detail(user, interview_id)


@router.post("/interviews/{interview_id}/invites", status_code=201)
async def invite(interview_id: str, payload: InvitesCreate, user: dict = Depends(require_company_user)):
    return await interview_controller.invite_candidates(user, interview_id, payload)


@router.delete("/interviews/{interview_id}")
async def delete_interview(interview_id: str, user: dict = Depends(require_company_user)):
    return await interview_controller.delete_interview(user, interview_id)


@router.get("/attempts")
async def list_attempts(user: dict = Depends(require_company_user)):
    return await attempt_controller.list_attempts(user)


@router.get("/attempts/{attempt_id}")
async def attempt_detail(attempt_id: str, user: dict = Depends(require_company_user)):
    return await attempt_controller.get_attempt_detail(user, attempt_id)


@router.post("/attempts/{attempt_id}/rescore")
async def rescore(attempt_id: str, user: dict = Depends(require_company_user)):
    return await attempt_controller.rescore_attempt(user, attempt_id)


@router.post("/attempts/{attempt_id}/reset")
async def reset(attempt_id: str, user: dict = Depends(require_company_user)):
    return await attempt_controller.reset_attempt(user, attempt_id)


@router.delete("/attempts/{attempt_id}")
async def delete_attempt(attempt_id: str, user: dict = Depends(require_company_user)):
    return await attempt_controller.delete_attempt(user, attempt_id)


# ---- Candidate ----
@router.get("/my-attempts")
async def my_attempts(user: dict = Depends(require_user)):
    return await candidate_controller.my_attempts(user)


@router.get("/attempts/{attempt_id}/public-info")
async def public_info(attempt_id: str):
    return await candidate_controller.public_info(attempt_id)


@router.post("/attempts/{attempt_id}/start")
async def start(attempt_id: str, user: dict = Depends(require_user)):
    return await candidate_controller.start_attempt(user, attempt_id)
