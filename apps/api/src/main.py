from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routers import billing, counselor, health, institutions, kb, profiles, roadmap
from src.modules.auth.controller import router as auth_router
from src.modules.transfer_tracker.controller import router as transfer_tracker_router
from src.config import settings
from src import db
from src.seed import seed_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await db.init_db()
    async with db.SessionLocal() as session:
        await seed_if_empty(session)
    yield


app = FastAPI(title="OpenCollege API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(institutions.router)
app.include_router(roadmap.router)
app.include_router(counselor.router)
app.include_router(billing.router)
app.include_router(kb.router)
app.include_router(auth_router)
app.include_router(profiles.router)
app.include_router(transfer_tracker_router)
