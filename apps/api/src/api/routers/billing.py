from fastapi import APIRouter, Depends

from src.api.deps import billing_service
from src.schemas.api import PricingResponse
from src.services.billing import BillingService

router = APIRouter()


@router.get("/api/pricing", response_model=PricingResponse, response_model_by_alias=True)
async def pricing(service: BillingService = Depends(billing_service)) -> PricingResponse:
    return PricingResponse(plans=service.list_plans())
