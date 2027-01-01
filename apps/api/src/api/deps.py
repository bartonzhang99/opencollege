from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.db import get_session
from src.integrations.email.log_sender import LogEmailSender
from src.integrations.email.sender import EmailSender
from src.integrations.google_auth.wrapper import GoogleAuthVerifier, GoogleAuthWrapper
from src.integrations.resend.wrapper import ResendEmailWrapper
from src.modules.application_plan.orchestrator import ApplicationPlanOrchestrator
from src.modules.application_plan.repository import ApplicationPlanRepository, ApplicationPlanTaskRepository
from src.modules.application_plan.service import ApplicationPlanService
from src.modules.auth.dtos.user import UserDto
from src.modules.auth.orchestrator import AuthOrchestrator
from src.modules.auth.repository import EmailCodeRepository, RefreshTokenRepository, UserRepository
from src.modules.auth.service import AuthService, EmailCodeService
from src.modules.data_platform.orchestrator import DataPlatformOrchestrator
from src.modules.data_platform.repository import DataPlatformRepository
from src.modules.data_platform.service import DataPlatformService
from src.modules.health.orchestrator import HealthOrchestrator
from src.modules.health.repository import HealthRepository
from src.modules.health.service import HealthService
from src.modules.portfolios.orchestrator import PortfolioOrchestrator
from src.modules.portfolios.repository import (
    PortfolioActivityRepository,
    PortfolioRepository,
    PortfolioSchoolRepository,
    PortfolioStepRepository,
)
from src.modules.portfolios.service import PortfolioService
from src.modules.transfer_tracker.orchestrator import TransferTrackerOrchestrator
from src.modules.transfer_tracker.repository import TransferPlanRepository
from src.modules.transfer_tracker.service import TransferTrackerService
from src.orchestrators.counselor import CounselorOrchestrator
from src.orchestrators.profile import ProfileOrchestrator
from src.orchestrators.roadmap import RoadmapOrchestrator
from src.repositories.anonymous_usage import AnonymousCounselorUsageRepository
from src.repositories.institution import InstitutionRepository
from src.repositories.kb import KnowledgeRepository
from src.repositories.pathway import PathwayRepository
from src.repositories.student_profile import StudentProfileRepository
from src.services.billing import BillingService
from src.services.counselor import CounselorService
from src.services.institution import InstitutionService
from src.services.knowledge_retrieval import KnowledgeRetrievalService
from src.services.profile import ProfileService
from src.services.quota import CounselorQuotaService
from src.services.rate_limit import CounselorRateLimitService
from src.services.roadmap import RoadmapService
from src.services.transfer_eligibility import TransferEligibilityService
from src.shared.history import record_changes_as
from src.shared.rate_limit import SlidingWindow

bearer_scheme = HTTPBearer(auto_error=False)
_counselor_rate_limiter = CounselorRateLimitService()
_email_visitors = SlidingWindow()


def institution_repo(session: AsyncSession = Depends(get_session)) -> InstitutionRepository:
    return InstitutionRepository(session)


def pathway_repo(session: AsyncSession = Depends(get_session)) -> PathwayRepository:
    return PathwayRepository(session)


def kb_repo(session: AsyncSession = Depends(get_session)) -> KnowledgeRepository:
    return KnowledgeRepository(session)


def health_repo(session: AsyncSession = Depends(get_session)) -> HealthRepository:
    return HealthRepository(session)


def user_repo(session: AsyncSession = Depends(get_session)) -> UserRepository:
    return UserRepository(session)


def refresh_token_repo(session: AsyncSession = Depends(get_session)) -> RefreshTokenRepository:
    return RefreshTokenRepository(session)


def email_code_repo(session: AsyncSession = Depends(get_session)) -> EmailCodeRepository:
    return EmailCodeRepository(session)


def student_profile_repo(session: AsyncSession = Depends(get_session)) -> StudentProfileRepository:
    return StudentProfileRepository(session)


def anonymous_usage_repo(
    session: AsyncSession = Depends(get_session),
) -> AnonymousCounselorUsageRepository:
    return AnonymousCounselorUsageRepository(session)


def institution_service(
    institutions: InstitutionRepository = Depends(institution_repo),
    pathways: PathwayRepository = Depends(pathway_repo),
) -> InstitutionService:
    return InstitutionService(institutions, pathways)


def billing_service() -> BillingService:
    return BillingService()


def google_auth_verifier() -> GoogleAuthVerifier:
    return GoogleAuthWrapper(settings.google_client_id)


def auth_service(
    users: UserRepository = Depends(user_repo),
    refresh_tokens: RefreshTokenRepository = Depends(refresh_token_repo),
    google_auth: GoogleAuthVerifier = Depends(google_auth_verifier),
) -> AuthService:
    return AuthService(users, refresh_tokens, google_auth)


def email_sender() -> EmailSender:
    if not settings.resend_api_key.strip() and settings.email_log_without_key:
        return LogEmailSender()
    return ResendEmailWrapper(
        api_key=settings.resend_api_key,
        sender=settings.email_from,
        base_url=settings.resend_base_url,
    )


def email_visitors() -> SlidingWindow:
    return _email_visitors


def email_code_service(
    codes: EmailCodeRepository = Depends(email_code_repo),
    sender: EmailSender = Depends(email_sender),
    visitors: SlidingWindow = Depends(email_visitors),
) -> EmailCodeService:
    return EmailCodeService(codes, sender, visitors)


def profile_service(
    profiles: StudentProfileRepository = Depends(student_profile_repo),
) -> ProfileService:
    return ProfileService(profiles)


def quota_service(
    users: UserRepository = Depends(user_repo),
    anonymous_usage: AnonymousCounselorUsageRepository = Depends(anonymous_usage_repo),
) -> CounselorQuotaService:
    return CounselorQuotaService(users, anonymous_usage)


def counselor_rate_limit_service() -> CounselorRateLimitService:
    return _counselor_rate_limiter


def health_service(repository: HealthRepository = Depends(health_repo)) -> HealthService:
    return HealthService(repository)


def health_orchestrator(health: HealthService = Depends(health_service)) -> HealthOrchestrator:
    return HealthOrchestrator(health)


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
    session: AsyncSession = Depends(get_session),
    institutions: InstitutionRepository = Depends(institution_repo),
    pathways: PathwayRepository = Depends(pathway_repo),
    quota: CounselorQuotaService = Depends(quota_service),
    rate_limit: CounselorRateLimitService = Depends(counselor_rate_limit_service),
) -> CounselorOrchestrator:
    return CounselorOrchestrator(
        KnowledgeRetrievalService(institutions, pathways),
        CounselorService(),
        quota,
        session,
        rate_limit,
    )


def auth_orchestrator(
    session: AsyncSession = Depends(get_session),
    auth: AuthService = Depends(auth_service),
    profiles: ProfileService = Depends(profile_service),
    codes: EmailCodeService = Depends(email_code_service),
) -> AuthOrchestrator:
    return AuthOrchestrator(session, auth, profiles, codes)


def profile_orchestrator(
    session: AsyncSession = Depends(get_session),
    profiles: ProfileService = Depends(profile_service),
) -> ProfileOrchestrator:
    return ProfileOrchestrator(session, profiles)


def transfer_plan_repo(session: AsyncSession = Depends(get_session)) -> TransferPlanRepository:
    return TransferPlanRepository(session)


def transfer_tracker_service(
    plans: TransferPlanRepository = Depends(transfer_plan_repo),
) -> TransferTrackerService:
    return TransferTrackerService(plans)


def transfer_tracker_orchestrator(
    session: AsyncSession = Depends(get_session),
    tracker: TransferTrackerService = Depends(transfer_tracker_service),
    profiles: ProfileService = Depends(profile_service),
) -> TransferTrackerOrchestrator:
    return TransferTrackerOrchestrator(session, tracker, profiles)


def application_plan_repo(session: AsyncSession = Depends(get_session)) -> ApplicationPlanRepository:
    return ApplicationPlanRepository(session)


def application_plan_task_repo(
    session: AsyncSession = Depends(get_session),
) -> ApplicationPlanTaskRepository:
    return ApplicationPlanTaskRepository(session)


def application_plan_service(
    plans: ApplicationPlanRepository = Depends(application_plan_repo),
    tasks: ApplicationPlanTaskRepository = Depends(application_plan_task_repo),
) -> ApplicationPlanService:
    return ApplicationPlanService(plans, tasks)


def data_platform_repo(session: AsyncSession = Depends(get_session)) -> DataPlatformRepository:
    return DataPlatformRepository(session)


def data_platform_service(
    repository: DataPlatformRepository = Depends(data_platform_repo),
) -> DataPlatformService:
    return DataPlatformService(repository)


def data_platform_orchestrator(
    session: AsyncSession = Depends(get_session),
    platform: DataPlatformService = Depends(data_platform_service),
) -> DataPlatformOrchestrator:
    return DataPlatformOrchestrator(session, platform)


def portfolio_orchestrator(
    session: AsyncSession = Depends(get_session),
    plans: ApplicationPlanService = Depends(application_plan_service),
    profiles: ProfileService = Depends(profile_service),
    tracker: TransferTrackerService = Depends(transfer_tracker_service),
) -> PortfolioOrchestrator:
    service = PortfolioService(
        PortfolioRepository(session),
        PortfolioSchoolRepository(session),
        PortfolioStepRepository(session),
        PortfolioActivityRepository(session),
        plans,
    )
    return PortfolioOrchestrator(session, service, profiles, plans, tracker)


def application_plan_orchestrator(
    session: AsyncSession = Depends(get_session),
    plans: ApplicationPlanService = Depends(application_plan_service),
    profiles: ProfileService = Depends(profile_service),
    tracker: TransferTrackerService = Depends(transfer_tracker_service),
) -> ApplicationPlanOrchestrator:
    return ApplicationPlanOrchestrator(session, plans, profiles, tracker)


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    auth: AuthService = Depends(auth_service),
    session: AsyncSession = Depends(get_session),
) -> UserDto | None:
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    # A rejected bearer token is an error, not a signed-out visitor. The web app renews the session
    # on 401. Other schemes are not ours (a proxy may add one), so they count as signed out above.
    return await get_current_user(credentials, auth, session)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    auth: AuthService = Depends(auth_service),
    session: AsyncSession = Depends(get_session),
) -> UserDto:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required")
    user = await auth.authenticate_access_token(credentials.credentials)
    record_changes_as(session, user.id)
    return user


def anonymous_counselor_key(request: Request) -> str:
    header = request.headers.get("x-anonymous-id", "").strip()
    if header:
        return f"anon:{header[:128]}"
    host = request.client.host if request.client is not None else "unknown"
    return f"ip:{host}"
