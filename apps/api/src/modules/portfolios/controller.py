from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.api.deps import get_optional_user, portfolio_orchestrator
from src.modules.auth.dtos.user import UserDto
from src.modules.portfolios.errors import PortfolioError
from src.modules.portfolios.orchestrator import PortfolioOrchestrator
from src.modules.portfolios.requests.portfolio import (
    AddPortfolioSchoolRequest,
    AddSchoolToPortfolioRequest,
    CreatePortfolioRequest,
    CreatePortfolioStepRequest,
    RenamePortfolioRequest,
    UpdatePortfolioStepRequest,
)
from src.modules.portfolios.responses.portfolio import (
    PortfolioDashboardResponse,
    PortfolioMutationResponse,
    PortfolioWorkspaceResponse,
)
from src.services.profile import ProfileError

router = APIRouter(prefix="/api/portfolios")


def _raise_portfolio(error: PortfolioError | ProfileError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.get("", response_model=PortfolioDashboardResponse)
async def get_portfolio_dashboard(
    profile_id: str | None = Query(default=None, max_length=36),
    bootstrap: bool = Query(default=True),
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioDashboardResponse:
    try:
        return await orchestrator.load_dashboard(user=user, profile_id=profile_id, bootstrap=bootstrap)
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise


@router.post("/add-school", response_model=PortfolioMutationResponse)
async def add_school_to_portfolio(
    request: AddSchoolToPortfolioRequest,
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioMutationResponse:
    try:
        return await orchestrator.add_school_from_explore(user=user, request=request)
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise


@router.post("", response_model=PortfolioMutationResponse, status_code=status.HTTP_201_CREATED)
async def create_portfolio(
    request: CreatePortfolioRequest,
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioMutationResponse:
    try:
        return await orchestrator.create_portfolio(user=user, request=request)
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise


@router.get("/{portfolio_id}", response_model=PortfolioWorkspaceResponse)
async def get_portfolio_workspace(
    portfolio_id: str,
    profile_id: str | None = Query(default=None, max_length=36),
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioWorkspaceResponse:
    try:
        return await orchestrator.load_workspace(user=user, profile_id=profile_id, portfolio_id=portfolio_id)
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise


@router.patch("/{portfolio_id}", response_model=PortfolioMutationResponse)
async def rename_portfolio(
    portfolio_id: str,
    request: RenamePortfolioRequest,
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioMutationResponse:
    try:
        return await orchestrator.rename_portfolio(user=user, portfolio_id=portfolio_id, request=request)
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise


@router.delete("/{portfolio_id}", response_model=PortfolioMutationResponse)
async def delete_portfolio(
    portfolio_id: str,
    profile_id: str | None = Query(default=None, max_length=36),
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioMutationResponse:
    try:
        return await orchestrator.delete_portfolio(user=user, profile_id=profile_id, portfolio_id=portfolio_id)
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise


@router.post("/{portfolio_id}/schools", response_model=PortfolioMutationResponse)
async def add_portfolio_school(
    portfolio_id: str,
    request: AddPortfolioSchoolRequest,
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioMutationResponse:
    try:
        return await orchestrator.add_portfolio_school(user=user, portfolio_id=portfolio_id, request=request)
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise


@router.delete("/{portfolio_id}/schools/{school_id}", response_model=PortfolioMutationResponse)
async def remove_portfolio_school(
    portfolio_id: str,
    school_id: str,
    profile_id: str | None = Query(default=None, max_length=36),
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioMutationResponse:
    try:
        return await orchestrator.remove_portfolio_school(
            user=user,
            profile_id=profile_id,
            portfolio_id=portfolio_id,
            school_id=school_id,
        )
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise


@router.post("/{portfolio_id}/steps", response_model=PortfolioMutationResponse, status_code=status.HTTP_201_CREATED)
async def create_portfolio_step(
    portfolio_id: str,
    request: CreatePortfolioStepRequest,
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioMutationResponse:
    try:
        return await orchestrator.add_step(user=user, portfolio_id=portfolio_id, request=request)
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise


@router.patch("/{portfolio_id}/steps/{step_id}", response_model=PortfolioMutationResponse)
async def update_portfolio_step(
    portfolio_id: str,
    step_id: str,
    request: UpdatePortfolioStepRequest,
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioMutationResponse:
    try:
        return await orchestrator.update_step(
            user=user,
            portfolio_id=portfolio_id,
            step_id=step_id,
            request=request,
        )
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise


@router.delete("/{portfolio_id}/steps/{step_id}", response_model=PortfolioMutationResponse)
async def delete_portfolio_step(
    portfolio_id: str,
    step_id: str,
    profile_id: str | None = Query(default=None, max_length=36),
    user: UserDto | None = Depends(get_optional_user),
    orchestrator: PortfolioOrchestrator = Depends(portfolio_orchestrator),
) -> PortfolioMutationResponse:
    try:
        return await orchestrator.delete_step(
            user=user,
            profile_id=profile_id,
            portfolio_id=portfolio_id,
            step_id=step_id,
        )
    except (PortfolioError, ProfileError) as error:
        _raise_portfolio(error)
        raise
