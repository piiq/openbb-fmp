"""Record historical intervals, adjustments, and news topics against FMP."""

from datetime import date

import pytest

from openbb_fmp.models.crypto_historical import FMPCryptoHistoricalFetcher
from openbb_fmp.models.currency_historical import FMPCurrencyHistoricalFetcher
from openbb_fmp.models.equity_historical import FMPEquityHistoricalFetcher
from openbb_fmp.models.index_historical import FMPIndexHistoricalFetcher
from openbb_fmp.models.world_news import FMPWorldNewsFetcher
from tests.test_fmp_fetchers import test_credentials
from tests.test_fmp_fetchers import vcr_config as vcr_config


@pytest.mark.record_http
@pytest.mark.parametrize("interval", ["1m", "5m", "15m", "30m", "1h", "4h", "1d"])
async def test_equity_historical_interval(interval, credentials=test_credentials):
    results = await FMPEquityHistoricalFetcher.fetch_data(
        {
            "symbol": "AAPL",
            "interval": interval,
            "start_date": date(2026, 11, 23),
            "end_date": date(2026, 11, 23),
        },
        credentials,
    )
    assert isinstance(results, list) and results
    assert all(item.model_dump()["symbol"] == "AAPL" for item in results)


@pytest.mark.record_http
@pytest.mark.parametrize("adjustment", ["unadjusted", "splits_and_dividends"])
async def test_equity_historical_adjustment(adjustment, credentials=test_credentials):
    results = await FMPEquityHistoricalFetcher.fetch_data(
        {
            "symbol": "AAPL",
            "adjustment": adjustment,
            "start_date": date(2025, 1, 2),
            "end_date": date(2025, 1, 10),
        },
        credentials,
    )
    assert isinstance(results, list) and results
    assert all(item.close is not None and item.close > 0 for item in results)


@pytest.mark.record_http
@pytest.mark.parametrize(
    ("fetcher", "symbol"),
    [
        (FMPCryptoHistoricalFetcher, "BTCUSD"),
        (FMPCurrencyHistoricalFetcher, "EURUSD"),
        (FMPIndexHistoricalFetcher, "^VIX"),
    ],
    ids=["crypto", "currency", "index"],
)
@pytest.mark.parametrize("interval", ["1m", "5m", "1h"])
async def test_other_historical_intervals(
    fetcher, symbol, interval, credentials=test_credentials
):
    results = await fetcher.fetch_data(
        {
            "symbol": symbol,
            "interval": interval,
            "start_date": date(2026, 11, 23),
            "end_date": date(2026, 11, 23),
        },
        credentials,
    )
    assert isinstance(results, list) and results
    assert all(item.model_dump()["symbol"] == symbol for item in results)


@pytest.mark.record_http
@pytest.mark.parametrize(
    "topic", ["general", "stocks", "fmp_articles", "press_releases", "forex", "crypto"]
)
async def test_world_news_topic(topic, credentials=test_credentials):
    results = await FMPWorldNewsFetcher.fetch_data(
        {"topic": topic, "limit": 1}, credentials
    )
    assert isinstance(results, list) and results
    assert results[0].title
    assert results[0].source
    assert results[0].url
    if topic == "fmp_articles":
        assert results[0].body
