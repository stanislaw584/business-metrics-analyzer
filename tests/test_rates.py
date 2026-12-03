from decimal import Decimal

import httpx
import pytest
import respx

from src.domain.exceptions import ExternalServiceError
from src.infrastructure.external.rate_client import BASE_URL, fetch_rates, get_rate


def response():
    return httpx.Response(200, json={"result": "success", "rates": {"EUR": 0.9}})


@respx.mock
def test_rate_recovers():
    route = respx.get(f"{BASE_URL}/USD").mock(side_effect=[httpx.ConnectError("offline"), response()])
    assert get_rate("USD", "EUR") == Decimal("0.9")
    assert route.call_count == 2


@respx.mock
def test_rate_exhausts_retries():
    route = respx.get(f"{BASE_URL}/USD").mock(side_effect=httpx.ConnectError("offline"))
    with pytest.raises(ExternalServiceError):
        get_rate("USD", "EUR")
    assert route.call_count == 3


@pytest.mark.asyncio
@respx.mock
async def test_batch_keeps_successes():
    respx.get(f"{BASE_URL}/USD").mock(return_value=response())
    respx.get(f"{BASE_URL}/XXX").mock(return_value=httpx.Response(404))
    assert await fetch_rates([("USD", "EUR"), ("XXX", "EUR")]) == {
        "USD/EUR": Decimal("0.9"), "XXX/EUR": None,
    }


@respx.mock
def test_monthly_import_updates_same_pair(session):
    from fastapi.testclient import TestClient
    from sqlalchemy import select
    from sqlalchemy.orm import sessionmaker

    from src.api.dependencies import get_uow
    from src.api.main import app
    from src.models import ExchangeRate
    from src.uow import UnitOfWork

    app.dependency_overrides[get_uow] = lambda: UnitOfWork(sessionmaker(session.get_bind()))
    try:
        route = respx.get(f"{BASE_URL}/USD")
        client = TestClient(app)
        for quote in ("0.90", "0.91"):
            route.mock(return_value=httpx.Response(200, json={"result": "success", "rates": {"EUR": quote}}))
            assert client.post("/rates/import", json=[["USD", "EUR"]]).is_success
        assert session.scalars(select(ExchangeRate.rate)).one() == "0.91"
    finally:
        app.dependency_overrides.pop(get_uow)
