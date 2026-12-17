import asyncio
from decimal import Decimal, InvalidOperation
import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential
from src.domain.exceptions import ExternalServiceError

URL = "https://open.er-api.com/v6/latest/{base}"


def parse_rate(response, target):
    response.raise_for_status()
    value = Decimal(str(response.json()["rates"][target]))
    if not value.is_finite() or value <= 0:
        raise ValueError("Некорректный курс")
    return value


class RateClient:
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, max=4),
           retry=retry_if_exception_type(httpx.TransportError), reraise=True)
    def _request(self, base):
        return httpx.get(URL.format(base=base), timeout=5)

    def get_rate(self, base, target):
        try:
            return parse_rate(self._request(base), target)
        except (httpx.HTTPError, KeyError, ValueError, InvalidOperation, TypeError) as exc:
            raise ExternalServiceError("Не удалось получить курс") from exc


async def fetch_rate(client, base, target):
    return parse_rate(await client.get(URL.format(base=base)), target)


async def fetch_rates_concurrently(pairs):
    async with httpx.AsyncClient(timeout=5) as client:
        # Ошибка одной пары сохраняет результаты остальных запросов.
        rates = await asyncio.gather(*(fetch_rate(client, *p) for p in pairs), return_exceptions=True)
    return {f"{base}/{target}": Decimal("0.00") if isinstance(rate, Exception) else rate
            for (base, target), rate in zip(pairs, rates)}
