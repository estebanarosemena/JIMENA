"""Creates the FastAPI application. Run with: uvicorn app.main:app --reload"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.error_handlers import register_error_handlers
from app.api.routers import appointments, auth, catalog, customers, users
from app.core.config import get_settings


def create_app() -> FastAPI:
    """Build the application with its routers and error handlers."""
    application = FastAPI(title="JIMENA - Appointment Manager", version="1.0.0")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in get_settings().cors_origins.split(",")],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for router in (
        auth.router,
        users.router,
        customers.router,
        catalog.services_router,
        catalog.resources_router,
        appointments.router,
    ):
        application.include_router(router)
    register_error_handlers(application)

    @application.get("/api/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return application


app = create_app()
