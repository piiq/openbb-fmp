"""Bounded, cached ticker suggestions for Workspace selectors."""

import asyncio
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient
from openbb_core.provider.utils.errors import EmptyDataError, UnauthorizedError

from openbb_fmp import parameters
from openbb_fmp.models.equity_search import FMPEquitySearchFetcher
from tests.test_fmp_fetchers import test_credentials as test_credentials
from tests.test_fmp_fetchers import vcr_config as vcr_config


@pytest.fixture(autouse=True)
def clear_symbol_cache():
    parameters._cache.clear()
    yield
    parameters._cache.clear()


@pytest.mark.parametrize(
    "endpoint", ["symbols", "crypto_symbols", "currency_symbols", "index_symbols"]
)
@pytest.mark.parametrize("query", ["", " ", "A"])
def test_short_search_does_not_require_credentials(endpoint, query, monkeypatch):
    from openbb_core.api.rest_api import app

    key = Mock(side_effect=AssertionError("Short searches must not load credentials"))
    monkeypatch.setattr(parameters, "_api_key", key)
    with TestClient(app) as client:
        response = client.get(
            f"/api/v1/fmp/options/{endpoint}", params={"query": query}
        )
    assert response.status_code == 200, response.text
    assert response.json() == []
    key.assert_not_called()


async def test_equity_search_merges_and_limits_results(monkeypatch):
    rows = [
        {"symbol": f"AAP{i:02}", "name": "Apple Listing", "exchange": "NYSE"}
        for i in range(30)
    ]
    exact = {"symbol": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ"}
    fetch = AsyncMock(side_effect=[rows + [exact], [exact]])
    monkeypatch.setattr(parameters, "_api_key", lambda cc: "test-key")
    monkeypatch.setattr(FMPEquitySearchFetcher, "aextract_data", fetch)
    options = await parameters.symbols(None, " AAP ")
    assert len(options) == 20
    assert len({item.value for item in options}) == 20
    assert all("Apple" in item.label for item in options)
    assert {call.args[0].is_symbol for call in fetch.await_args_list} == {True, False}
    assert all(call.args[0].limit == 20 for call in fetch.await_args_list)


async def test_exact_symbol_is_first(monkeypatch):
    rows = [
        {"symbol": "AAPL.DE", "name": "Apple", "exchange": "XETRA"},
        {"symbol": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ"},
    ]
    monkeypatch.setattr(parameters, "_api_key", lambda cc: "test-key")
    monkeypatch.setattr(
        FMPEquitySearchFetcher, "aextract_data", AsyncMock(return_value=rows)
    )
    options = await parameters.symbols(None, "AaPl")
    assert [item.value for item in options] == ["AAPL", "AAPL.DE"]
    assert options[0].label == "AAPL — Apple Inc. · NASDAQ"


async def test_search_cache_normalizes_query_and_separates_credentials(monkeypatch):
    fetch = AsyncMock(return_value=[{"symbol": "AAPL", "name": "Apple Inc."}])
    monkeypatch.setattr(FMPEquitySearchFetcher, "aextract_data", fetch)
    monkeypatch.setattr(
        parameters, "_api_key", Mock(side_effect=["first", "first", "second"])
    )
    assert await parameters.symbols(None, "AAPL")
    assert await parameters.symbols(None, " aapl ")
    assert fetch.await_count == 2
    assert await parameters.symbols(None, "AAPL")
    assert fetch.await_count == 4


async def test_identical_concurrent_searches_share_upstream_requests(monkeypatch):
    started = asyncio.Event()
    release = asyncio.Event()
    count = 0

    async def fetch(query, credentials):
        nonlocal count
        count += 1
        if count == 2:
            started.set()
        await release.wait()
        return [{"symbol": "AAPL", "name": "Apple Inc."}]

    upstream = AsyncMock(side_effect=fetch)
    monkeypatch.setattr(FMPEquitySearchFetcher, "aextract_data", upstream)
    monkeypatch.setattr(parameters, "_api_key", lambda cc: "test-key")
    first = asyncio.create_task(parameters.symbols(None, "AAPL"))
    second = asyncio.create_task(parameters.symbols(None, "AAPL"))
    await asyncio.wait_for(started.wait(), timeout=1)
    release.set()
    assert await first == await second
    assert upstream.await_count == 2


async def test_no_matches_return_empty_options(monkeypatch):
    fetch = AsyncMock(side_effect=EmptyDataError())
    monkeypatch.setattr(FMPEquitySearchFetcher, "aextract_data", fetch)
    monkeypatch.setattr(parameters, "_api_key", lambda cc: "test-key")
    assert await parameters.symbols(None, "unknown-ticker") == []
    assert await parameters.symbols(None, "unknown-ticker") == []
    assert fetch.await_count == 2


async def test_authorization_error_is_not_hidden_or_cached(monkeypatch):
    fetch = AsyncMock(
        side_effect=[UnauthorizedError("Access denied"), [], [{"symbol": "AAPL"}], []]
    )
    monkeypatch.setattr(FMPEquitySearchFetcher, "aextract_data", fetch)
    monkeypatch.setattr(parameters, "_api_key", lambda cc: "test-key")
    with pytest.raises(UnauthorizedError, match="Access denied"):
        await parameters.symbols(None, "AAPL")
    assert [item.value for item in await parameters.symbols(None, "AAPL")] == ["AAPL"]
    assert fetch.await_count == 4


async def test_family_list_is_cached_across_queries(monkeypatch):
    from openbb_fmp.models.currency_pairs import FMPCurrencyPairsFetcher

    fetch = AsyncMock(
        return_value=[
            {"symbol": "EURUSD", "fromName": "Euro", "toName": "U.S. Dollar"},
            {"symbol": "GBPUSD", "fromName": "British Pound", "toName": "U.S. Dollar"},
        ]
    )
    monkeypatch.setattr(FMPCurrencyPairsFetcher, "aextract_data", fetch)
    monkeypatch.setattr(parameters, "_api_key", lambda cc: "test-key")
    assert [item.value for item in await parameters.currency_symbols(None, "euro")] == [
        "EURUSD"
    ]
    assert len(await parameters.currency_symbols(None, "dollar")) == 2
    fetch.assert_awaited_once()


async def test_search_cache_is_bounded(monkeypatch):
    monkeypatch.setattr(parameters, "_CACHE_ENTRIES", 2)
    monkeypatch.setattr(parameters, "_api_key", lambda cc: "test-key")
    monkeypatch.setattr(
        FMPEquitySearchFetcher, "aextract_data", AsyncMock(return_value=[])
    )
    for query in ("aa", "bb", "cc"):
        await parameters.symbols(None, query)
    assert len(parameters._cache) == 2
    assert ("symbols", "test-key", "aa") not in parameters._cache


@pytest.mark.record_http
@pytest.mark.parametrize(
    "endpoint,query,expected",
    [
        ("symbols", "AAPL", "AAPL"),
        ("symbols", "Apple", "AAPL"),
        ("symbols", "SPY", "SPY"),
        ("crypto_symbols", "BTCUSD", "BTCUSD"),
        ("currency_symbols", "EURUSD", "EURUSD"),
        ("index_symbols", "^DJI", "^DJI"),
    ],
    ids=["ticker", "company", "etf", "crypto", "currency", "index"],
)
def test_live_symbol_options(endpoint, query, expected):
    from openbb_core.api.rest_api import app

    with TestClient(app) as client:
        response = client.get(
            f"/api/v1/fmp/options/{endpoint}", params={"query": query}
        )
    assert response.status_code == 200, response.text
    options = response.json()
    assert 1 <= len(options) <= 20
    assert expected in {item["value"] for item in options}
    assert all(item["label"].startswith(item["value"]) for item in options)
    assert all(set(item) == {"label", "value"} for item in options)


@pytest.mark.record_http
@pytest.mark.parametrize("kind", ["quote", "historical"])
def test_live_multisymbol_widget_data(kind):
    pytest.importorskip("openbb_equity")
    from openbb_core.api.rest_api import app

    params = {"symbol": "AAPL,MSFT", "provider": "fmp"}
    if kind == "historical":
        params.update(start_date="2025-01-02", end_date="2025-01-03")
    with TestClient(app) as client:
        response = client.get(f"/api/v1/equity/price/{kind}", params=params)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["provider"] == "fmp"
    rows = body["results"]
    assert {row["symbol"] for row in rows} == {"AAPL", "MSFT"}
    if kind == "quote":
        assert len(rows) == 2
        assert all(isinstance(row["last_price"], int | float) for row in rows)
    else:
        assert len(rows) == 4
        assert {row["date"][:10] for row in rows} == {"2025-01-02", "2025-01-03"}
        assert all(isinstance(row["close"], int | float) for row in rows)
