import httpx
import pytest
import respx
from decimal import Decimal
from src.domain.exceptions import ExternalServiceError
from src.infrastructure.external.rate_client import RateClient, URL, fetch_rates_concurrently


@respx.mock
def test_rate():
    respx.get(URL.format(base="USD")).respond(json={"rates": {"RUB": 92.5}})
    assert RateClient().get_rate("USD", "RUB") == Decimal("92.5")


@respx.mock
def test_retries():
    route = respx.get(URL.format(base="USD")).mock(side_effect=httpx.ConnectError("offline"))
    with pytest.raises(ExternalServiceError):
        RateClient().get_rate("USD", "RUB")
    assert route.call_count == 3


@pytest.mark.asyncio
@respx.mock
async def test_batch():
    respx.get(URL.format(base="USD")).respond(json={"rates": {"RUB": 92.5, "EUR": 0.92}})
    result = await fetch_rates_concurrently([("USD","RUB"), ("USD","EUR"), ("USD","XXX")])
    assert result == {"USD/RUB": Decimal("92.5"), "USD/EUR": Decimal("0.92"), "USD/XXX": 0}
