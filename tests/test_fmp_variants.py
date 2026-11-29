"""Replay FMP endpoint variants beyond the default fetcher queries."""

from datetime import date
from typing import Any, cast

import pytest

from openbb_fmp import STANDARD_FETCHERS
from tests.test_fmp_fetchers import test_credentials
from tests.test_fmp_fetchers import vcr_config as vcr_config

FETCHERS = cast(dict[str, Any], STANDARD_FETCHERS)


@pytest.mark.record_http
@pytest.mark.parametrize(
    "model", ["IncomeStatement", "BalanceSheet", "CashFlowStatement"]
)
async def test_statement_ttm(model, credentials=test_credentials):
    results = await FETCHERS[model].fetch_data(
        {"symbol": "AAPL", "period": "ttm", "limit": 1}, credentials
    )
    assert len(results) == 1


@pytest.mark.record_http
@pytest.mark.parametrize(
    "market", ["commodity", "crypto", "etf", "index", "mutual_fund"]
)
async def test_market_snapshot_variant(market, credentials=test_credentials):
    results = await FETCHERS["MarketSnapshots"].fetch_data(
        {"market": market}, credentials
    )
    assert results
    assert all(item.symbol for item in results)


@pytest.mark.record_http
@pytest.mark.parametrize(
    ("symbol", "historical"),
    [
        ("sp500", False),
        ("nasdaq", False),
        ("sp500", True),
        ("nasdaq", True),
        ("dowjones", True),
    ],
)
async def test_index_constituent_variant(
    symbol, historical, credentials=test_credentials
):
    results = await FETCHERS["IndexConstituents"].fetch_data(
        {"symbol": symbol, "historical": historical}, credentials
    )
    assert results
    assert all(item.symbol for item in results)


@pytest.mark.record_http
@pytest.mark.parametrize(
    ("chamber", "symbol"), [("house", None), ("house", "AAPL"), ("senate", "AAPL")]
)
async def test_government_trade_variant(chamber, symbol, credentials=test_credentials):
    results = await FETCHERS["GovernmentTrades"].fetch_data(
        {"symbol": symbol, "chamber": chamber, "limit": 1}, credentials
    )
    assert len(results) == 1


@pytest.mark.record_http
async def test_company_press_release(credentials=test_credentials):
    results = await FETCHERS["CompanyNews"].fetch_data(
        {"symbol": "AAPL", "press_release": True, "limit": 1}, credentials
    )
    assert len(results) == 1
    assert results[0].title


@pytest.mark.record_http
async def test_company_filings_by_cik(credentials=test_credentials):
    results = await FETCHERS["CompanyFilings"].fetch_data(
        {
            "cik": "0000320193",
            "limit": 1,
            "start_date": date(2025, 1, 1),
            "end_date": date(2025, 12, 31),
        },
        credentials,
    )
    assert len(results) == 1


@pytest.mark.record_http
async def test_discovery_filings_by_form_type(credentials=test_credentials):
    results = await FETCHERS["DiscoveryFilings"].fetch_data(
        {
            "form_type": "8-K",
            "limit": 1,
            "start_date": "2025-01-02",
            "end_date": "2025-01-03",
        },
        credentials,
    )
    assert len(results) == 1
    assert results[0].form_type == "8-K"


@pytest.mark.record_http
async def test_insider_statistics(credentials=test_credentials):
    results = await FETCHERS["InsiderTrading"].fetch_data(
        {"symbol": "AAPL", "statistics": True}, credentials
    )
    assert results
    assert all(item.symbol == "AAPL" for item in results)
