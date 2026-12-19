import pytest

from src import db as db_module
from src.orchestrators.counselor import CounselorOrchestrator
from src.orchestrators.roadmap import RoadmapOrchestrator
from src.repositories.institution import InstitutionRepository
from src.repositories.pathway import PathwayRepository
from src.schemas.api import CounselorRequest, UndergradProfile
from src.seed import seed_if_empty
from src.services.counselor import CounselorService
from src.services.knowledge_retrieval import KnowledgeRetrievalService
from src.services.roadmap import RoadmapService
from src.services.transfer_eligibility import TransferEligibilityService


@pytest.mark.asyncio
async def test_roadmap_orchestrator_builds_undergrad_plan(client) -> None:
    async with db_module.SessionLocal() as session:
        await seed_if_empty(session)
        orchestrator = RoadmapOrchestrator(
            InstitutionRepository(session),
            PathwayRepository(session),
            RoadmapService(TransferEligibilityService()),
        )
        profile = UndergradProfile(
            track="undergrad",
            currentGrade=11,
            gpa=3.86,
            intendedMajor="computer-science",
            english={"kind": "toefl", "score": 108},
            annualBudgetUsd=80000,
            targetSchoolIds=["stanford", "uc-berkeley", "umich"],
        )
        roadmap = await orchestrator.build(profile)
        assert roadmap.track == "undergrad"
        assert len(roadmap.semesters) >= 4
        assert {fit.institutionId for fit in roadmap.fits} == {"stanford", "uc-berkeley", "umich"}
        assert roadmap.citations


@pytest.mark.asyncio
async def test_counselor_orchestrator_answers_tag_from_knowledge_base(client) -> None:
    async with db_module.SessionLocal() as session:
        await seed_if_empty(session)
        orchestrator = CounselorOrchestrator(
            KnowledgeRetrievalService(InstitutionRepository(session), PathwayRepository(session)),
            CounselorService(),
        )
        response = await orchestrator.chat(
            CounselorRequest(message="Does UC Berkeley participate in TAG?", locale="en")
        )
        assert response.mode == "grounded"
        assert "do not participate in TAG" in response.answer
        assert response.citations
