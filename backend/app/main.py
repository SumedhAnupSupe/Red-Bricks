from fastapi import FastAPI
from pydantic import BaseModel

from app.api.routes.auth import router as auth_router
from app.api.routes.corrections import router as corrections_router
from app.api.routes.customers import router as customers_router
from app.api.routes.employees import router as employees_router
from app.api.routes.internal_sync import router as internal_sync_router
from app.api.routes.operations import router as operations_router
from app.api.routes.photos import router as photos_router
from app.api.routes.reviews import router as reviews_router
from app.api.routes.sales import router as sales_router
from app.api.routes.sync import router as sync_router


class HealthResponse(BaseModel):
    status: str
    service: str


def create_app() -> FastAPI:
    application = FastAPI(
        title="Red Bricks API",
        version="0.6.0",
        description="Private API for Red Bricks operations.",
    )
    application.include_router(auth_router, prefix="/api/v1")
    application.include_router(employees_router, prefix="/api/v1")
    application.include_router(customers_router, prefix="/api/v1")
    application.include_router(sales_router, prefix="/api/v1")
    application.include_router(operations_router, prefix="/api/v1")
    application.include_router(sync_router, prefix="/api/v1")
    application.include_router(reviews_router, prefix="/api/v1")
    application.include_router(corrections_router, prefix="/api/v1")
    application.include_router(photos_router, prefix="/api/v1")
    application.include_router(internal_sync_router, prefix="/api/v1")

    @application.get("/health", response_model=HealthResponse, tags=["system"])
    async def health() -> HealthResponse:
        return HealthResponse(status="ok", service="red-bricks-api")

    return application


app = create_app()
