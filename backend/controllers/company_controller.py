"""Company workspace controller."""
from fastapi import HTTPException

from models import company_model
from schemas.schemas import CompanyCreate
from utils.serializers import company_view


async def create_company(user: dict, payload: CompanyCreate) -> dict:
    if user.get("company_id"):
        raise HTTPException(status_code=409, detail="You already have a company workspace")
    company = await company_model.create_company(user["clerk_id"], payload.name)
    return company_view(company)
