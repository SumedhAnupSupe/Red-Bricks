import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient


def test_vercel_entrypoint_exposes_fastapi_health_route() -> None:
    repository_root = Path(__file__).resolve().parents[2]
    entrypoint = repository_root / "api" / "index.py"
    spec = importlib.util.spec_from_file_location("red_bricks_vercel_entrypoint", entrypoint)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    response = TestClient(module.app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "red-bricks-api"}
