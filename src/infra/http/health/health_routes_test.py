from fastapi.testclient import TestClient

from config.env import Config
from main import build_app


def test_health_is_ok_with_the_database_available(client: TestClient) -> None:
    response = client.get("/health")

    assert (response.status_code, response.json()) == (200, {"status": "ok"})


def test_health_is_503_without_the_database() -> None:
    unreachable = Config(
        database_url="postgresql+psycopg://x:x@127.0.0.1:1/x",
        gateway_delay_scale=1,
        partner_api_key="x",
    )

    response = TestClient(build_app(unreachable)).get("/health")

    assert response.status_code == 503


def test_unknown_route_and_method_are_404(client: TestClient) -> None:
    assert client.get("/nao-existe").status_code == 404
    assert client.post("/health").status_code == 404
    assert client.get("/health/").status_code == 404
    assert client.get("/organizador/").status_code == 404
