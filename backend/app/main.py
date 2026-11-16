"""Application entry point: `uvicorn app.main:app`."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.error_handlers import register_error_handlers
from app.api.routers import appointments, auth, customers, resources, services
from app.bootstrap import bootstrap_admin
from app.core.config import get_settings
from app.core.database import get_sessionmaker


@asynccontextmanager
async def lifespan(_: FastAPI):
    with get_sessionmaker()() as session:
        bootstrap_admin(session, get_settings())
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Appointment Manager API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    for module in (auth, customers, services, resources, appointments):
        app.include_router(module.router)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
