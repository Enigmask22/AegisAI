import pytest
from app.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client() -> TestClient:
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def auth_headers() -> dict[str, str]:
    return {
        "X-User-Role": "admin",
        "X-Tenant-Id": "tenant_alpha",
        "X-User-Id": "user_001",
    }
