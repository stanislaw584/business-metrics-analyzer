from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from kombu.exceptions import OperationalError as BrokerError
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.orm import sessionmaker

from src.api.dependencies import get_uow
from src.api.main import app
from src.api import metrics
from src.uow import UnitOfWork


@pytest.fixture
def client(session):
    app.dependency_overrides[get_uow] = lambda: UnitOfWork(sessionmaker(bind=session.get_bind()))
    try:
        with TestClient(app) as http:
            yield http
    finally:
        app.dependency_overrides.pop(get_uow)


def test_kpi_crud(client):
    payload = {"period": "2026-02", "metric_name": "cost", "value": "150"}
    created = client.post("/kpi", json=payload)
    assert created.status_code == 201
    url = f"/kpi/{created.json()['id']}"
    assert client.post("/kpi", json=payload).status_code == 409
    assert client.get(url).json()["metric_name"] == "cost"
    assert client.put(url, json={"value": "200.00"}).json()["value"] == "200.00"
    assert len(client.get("/kpi", params={"month": "2026-02"}).json()) == 1
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.post("/kpi", json={**payload, "metric_name": "missing"}).status_code == 422


def test_task_api(client, monkeypatch):
    task_id = str(uuid4())
    monkeypatch.setattr(metrics.recalculate_kpi, "delay", lambda month: SimpleNamespace(id=task_id))
    response = client.post("/kpi/recalculate/2026-01")
    assert response.status_code == 202
    assert response.json() == {"task_id": task_id}
    assert client.post("/kpi/recalculate/2026-13").status_code == 422
    result = {"revenue": "1500.00"}
    monkeypatch.setattr(metrics.celery_app, "AsyncResult", lambda task: SimpleNamespace(state="SUCCESS", result=result))
    assert client.get(f"/tasks/{task_id}").json() == {"status": "SUCCESS", "result": result}


def test_queue_unavailable(client, monkeypatch):
    def offline(*args):
        raise BrokerError("offline")

    monkeypatch.setattr(metrics.recalculate_kpi, "delay", offline)
    assert client.post("/kpi/recalculate/2026-01").status_code == 503


def test_demo_page(client):
    page = client.get("/demo")
    assert page.status_code == 200
    assert "Celery" in page.text
    assert "Response time" in page.text
    assert "Список товаров" in page.text
    assert "Импорт двух курсов" in page.text
    assert "recalculate-local" not in page.text
    assert "Вариант Б" not in page.text


def test_status_unavailable(client, monkeypatch):
    class Offline:
        @property
        def state(self):
            raise RedisConnectionError("offline")

    monkeypatch.setattr(metrics.celery_app, "AsyncResult", lambda task: Offline())
    assert client.get(f"/tasks/{uuid4()}").status_code == 503
