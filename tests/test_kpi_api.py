
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.api.dependencies import get_uow
from src.api.main import app
from src.uow import UnitOfWork


@pytest.fixture
def client(session):
    app.dependency_overrides[get_uow] = lambda: UnitOfWork(
        sessionmaker(bind=session.get_bind())
    )

    try:
        with TestClient(app) as http:
            yield http
    finally:
        app.dependency_overrides.pop(get_uow)


def test_kpi_crud(client):
    payload = {
        "period": "2026-02",
        "metric_name": "cost",
        "value": "150"
    }

    created = client.post("/kpi", json=payload)
    assert created.status_code == 201

    url = f"/kpi/{created.json()['id']}"

    assert client.post("/kpi", json=payload).status_code == 409
    assert client.get(url).json()["metric_name"] == "cost"
    assert client.put(
        url, json={"value": "200.00"}
    ).json()["value"] == "200.00"

    assert len(client.get(
        "/kpi", params={"month": "2026-02"}
    ).json()) == 1

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404

    assert client.post(
        "/kpi", json={**payload, "metric_name": "missing"}
    ).status_code == 422


def test_background_recalculation(client, sample):
    response = client.post("/kpi/recalculate/2026-01")

    assert response.status_code == 202
    assert response.json() == {"status": "accepted"}

    metrics = client.get(
        "/kpi", params={"month": "2026-01"}
    )

    assert metrics.status_code == 200
    assert len(metrics.json()) == 4


def test_background_recalculation_repeat(client, sample):
    client.post("/kpi/recalculate/2026-01")
    client.post("/kpi/recalculate/2026-01")

    response = client.get(
        "/kpi", params={"month": "2026-01"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 4


def test_background_invalid_month(client):
    response = client.post("/kpi/recalculate/2026-13")

    assert response.status_code == 422

