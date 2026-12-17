import asyncio
from time import perf_counter
import httpx
import respx
from src.infrastructure.external.rate_client import URL, fetch_rate, fetch_rates_concurrently


async def benchmark():
    pairs = [("USD", code) for code in ("EUR", "RUB", "CHF", "CAD", "JPY")]

    async def delayed(request):
        await asyncio.sleep(0.5)
        return httpx.Response(200, json={"rates": {code: 1 for _, code in pairs}})

    with respx.mock() as mock:
        mock.get(URL.format(base="USD")).mock(side_effect=delayed)
        start = perf_counter()
        async with httpx.AsyncClient() as client:
            for pair in pairs:
                await fetch_rate(client, *pair)
        sequential = perf_counter() - start
        start = perf_counter()
        await fetch_rates_concurrently(pairs)
        concurrent = perf_counter() - start
    print(f"Последовательно {sequential:.3f} с. Конкурентно {concurrent:.3f} с. Ускорение {sequential/concurrent:.2f} раза.")


if __name__ == "__main__":
    asyncio.run(benchmark())
