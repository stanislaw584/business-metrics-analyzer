"""Read exchange rates published by ExchangeRate-API."""
import asyncio
from decimal import Decimal

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.domain.exceptions import ExternalServiceError

BASE_URL = "https://open.er-api.com/v6/latest"
retry_network = retry(
    retry=retry_if_exception_type(httpx.TransportError),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.1, max=1),
    reraise=True,
)


def read_rate(response: httpx.Response, target: str) -> Decimal:
    response.raise_for_status()
    payload = response.json()
    if payload.get("result") != "success" or target not in payload.get("rates", {}):
        raise ExternalServiceError(f"No exchange rate for {target}")
    value = Decimal(str(payload["rates"][target]))
    if not value.is_finite() or value <= 0:
        raise ExternalServiceError(f"Invalid exchange rate for {target}")
    return value


@retry_network
def request_rate(client: httpx.Client, base: str) -> httpx.Response:
    return client.get(f"{BASE_URL}/{base}")


def get_rate(base: str, target: str) -> Decimal:
    try:
        with httpx.Client(timeout=5) as client:
            return read_rate(request_rate(client, base), target)
    except (httpx.HTTPError, ValueError, ArithmeticError, AttributeError, TypeError) as exc:
        raise ExternalServiceError(f"Cannot read rate {base}/{target}") from exc


@retry_network
async def fetch_rate(client: httpx.AsyncClient, base: str, target: str) -> Decimal:
    return read_rate(await client.get(f"{BASE_URL}/{base}"), target)


async def fetch_rates(pairs: list[tuple[str, str]]) -> dict[str, Decimal | None]:
    # Preserve successful pairs when a different request fails.
    async with httpx.AsyncClient(timeout=5) as client:
        results = await asyncio.gather(
            *(fetch_rate(client, base, target) for base, target in pairs),
            return_exceptions=True,
        )
    return {
        f"{base}/{target}": None if isinstance(result, BaseException) else result
        for (base, target), result in zip(pairs, results)
    }
