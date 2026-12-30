from fastapi import FastAPI
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str


def create_app() -> FastAPI:
    application = FastAPI(
        title="Red Bricks API",
        version="0.1.0",
        description="Private API for Red Bricks operations.",
    )

    @application.get("/health", response_model=HealthResponse, tags=["system"])
    async def health() -> HealthResponse:
        return HealthResponse(status="ok", service="red-bricks-api")

    return application


app = create_app()
