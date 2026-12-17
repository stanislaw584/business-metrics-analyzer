"""Compare the same five rate requests under a controlled network delay."""
import asyncio
from time import perf_counter

import httpx

from src.infrastructure.external.rate_client import fetch_rate


async def delayed_response(request):
    await asyncio.sleep(0.5)
    return httpx.Response(200, json={"result": "success", "rates": {"EUR": 0.9}})


async def benchmark():
    bases = ("USD", "GBP", "CHF", "JPY", "CAD")
    async with httpx.AsyncClient(transport=httpx.MockTransport(delayed_response)) as client:
        start = perf_counter()
        sequential = [await fetch_rate(client, base, "EUR") for base in bases]
        middle = perf_counter()
        concurrent = await asyncio.gather(*(fetch_rate(client, base, "EUR") for base in bases))
        end = perf_counter()
    assert sequential == concurrent
    print(f"Sequential: {middle - start:.3f} s; concurrent: {end - middle:.3f} s")


if __name__ == "__main__":
    asyncio.run(benchmark())
