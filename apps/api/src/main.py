import math
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src import db
from src.api.routers import billing, counselor, institutions, kb, profiles, roadmap
from src.config import settings
from src.middleware.body_size import RequestBodySizeLimitMiddleware
from src.models.ids import utcnow
from src.modules.application_plan.controller import router as application_plan_router
from src.modules.auth.controller import router as auth_router
from src.modules.data_platform.controller import router as data_platform_router
from src.modules.data_platform.orchestrator import DataPlatformOrchestrator
from src.modules.data_platform.repository import DataPlatformRepository
from src.modules.data_platform.service import DataPlatformService
from src.modules.health.controller import router as health_router
from src.modules.portfolios.controller import router as portfolio_router
from src.modules.transfer_tracker.controller import router as transfer_tracker_router
from src.repositories.history import HistoryRepository
from src.seed import seed_if_empty
from src.shared.errors import DomainError


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await db.init_db()
    async with db.SessionLocal() as session:
        await HistoryRepository(session).delete_older_than(
            utcnow() - timedelta(days=settings.history_retention_days)
        )
        await session.commit()
        await seed_if_empty(session)
        platform = DataPlatformOrchestrator(session, DataPlatformService(DataPlatformRepository(session)))
        await platform.sync_gold_release_from_overrides()
    yield


def _json_safe(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return [_json_safe(item) for item in value]
    return value


app = FastAPI(title="OpenCollege API", version="0.1.0", lifespan=lifespan)


@app.exception_handler(DomainError)
async def domain_error_handler(_request: Request, error: DomainError) -> JSONResponse:
    return JSONResponse(status_code=error.status_code, content={"detail": error.detail}, headers=error.headers)


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(
    _request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"detail": _json_safe(jsonable_encoder(exc.errors()))},
    )


app.add_middleware(RequestBodySizeLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health_router)
app.include_router(institutions.router)
app.include_router(roadmap.router)
app.include_router(counselor.router)
app.include_router(billing.router)
app.include_router(kb.router)
app.include_router(auth_router)
app.include_router(profiles.router)
app.include_router(transfer_tracker_router)
app.include_router(application_plan_router)
app.include_router(portfolio_router)
app.include_router(data_platform_router)
