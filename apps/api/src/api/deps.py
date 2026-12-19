from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.db import get_session
from src.orchestrators.counselor import CounselorOrchestrator
from src.orchestrators.roadmap import RoadmapOrchestrator
from src.repositories.institution import InstitutionRepository
from src.repositories.kb import KnowledgeRepository
from src.repositories.pathway import PathwayRepository
from src.services.billing import BillingService
from src.services.counselor import CounselorService
from src.services.institution import InstitutionService
from src.services.knowledge_retrieval import KnowledgeRetrievalService
from src.services.roadmap import RoadmapService
from src.services.transfer_eligibility import TransferEligibilityService


def institution_repo(session: AsyncSession = Depends(get_session)) -> InstitutionRepository:
    return InstitutionRepository(session)


def pathway_repo(session: AsyncSession = Depends(get_session)) -> PathwayRepository:
    return PathwayRepository(session)


def kb_repo(session: AsyncSession = Depends(get_session)) -> KnowledgeRepository:
    return KnowledgeRepository(session)


def institution_service(
    institutions: InstitutionRepository = Depends(institution_repo),
    pathways: PathwayRepository = Depends(pathway_repo),
) -> InstitutionService:
    return InstitutionService(institutions, pathways)


def billing_service() -> BillingService:
    return BillingService()


def roadmap_orchestrator(
    institutions: InstitutionRepository = Depends(institution_repo),
    pathways: PathwayRepository = Depends(pathway_repo),
) -> RoadmapOrchestrator:
    return RoadmapOrchestrator(
        institutions,
        pathways,
        RoadmapService(TransferEligibilityService()),
    )


def counselor_orchestrator(
    institutions: InstitutionRepository = Depends(institution_repo),
    pathways: PathwayRepository = Depends(pathway_repo),
) -> CounselorOrchestrator:
    return CounselorOrchestrator(
        KnowledgeRetrievalService(institutions, pathways),
        CounselorService(),
    )
