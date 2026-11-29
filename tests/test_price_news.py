"""Exercise historical price selection and the two FMP news schemas."""

from datetime import date
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from pydantic import ValidationError

from openbb_fmp.models.equity_historical import FMPEquityHistoricalFetcher
from openbb_fmp.models.world_news import FMPWorldNewsFetcher
from openbb_fmp.utils.helpers import get_historical_ohlc


@pytest.mark.parametrize(
    ("interval", "endpoint"),
    [
        ("1m", "historical-chart/1min"),
        ("5m", "historical-chart/5min"),
        ("15m", "historical-chart/15min"),
        ("30m", "historical-chart/30min"),
        ("1h", "historical-chart/1hour"),
        ("4h", "historical-chart/4hour"),
        ("1d", "historical-price-eod/full"),
    ],
)
async def test_historical_intervals(monkeypatch, interval, endpoint):
    """Every advertised interval selects a valid path and preserves its query."""
    urls = []

    async def request(url, **kwargs):
        urls.append(url)
        return [{"date": "2025-01-02", "open": 1, "high": 2, "low": 1, "close": 2}]

    monkeypatch.setattr("openbb_core.provider.utils.helpers.amake_request", request)
    query = FMPEquityHistoricalFetcher.transform_query(
        {
            "symbol": "AAPL,MSFT",
            "interval": interval,
            "start_date": date(2025, 1, 2),
            "end_date": date(2025, 1, 3),
        }
    )
    results = await get_historical_ohlc(query, {"fmp_api_key": "MOCK_API_KEY"})

    assert {item["symbol"] for item in results} == {"AAPL", "MSFT"}
    assert query.interval == interval
    assert len(urls) == 2
    for url in urls:
        parsed = urlsplit(url)
        assert parsed.path == f"/stable/{endpoint}"
        params = parse_qs(parsed.query)
        assert params["from"] == ["2025-01-02"]
        assert params["to"] == ["2025-01-03"]
        assert params["apikey"] == ["MOCK_API_KEY"]
        assert "interval" not in params


@pytest.mark.parametrize("adjustment", ["unadjusted", "splits_and_dividends"])
def test_adjustments_require_daily_prices(adjustment):
    with pytest.raises(ValidationError, match="daily"):
        FMPEquityHistoricalFetcher.transform_query(
            {"symbol": "AAPL", "interval": "15m", "adjustment": adjustment}
        )


async def test_unsupported_historical_interval_fails_before_request():
    with pytest.raises(ValueError, match="Unsupported FMP historical price interval"):
        await get_historical_ohlc(
            SimpleNamespace(interval="2m"), {"fmp_api_key": "MOCK_API_KEY"}
        )


@pytest.mark.parametrize(
    ("topic", "endpoint"),
    [
        ("general", "news/general-latest"),
        ("stocks", "news/stock-latest"),
        ("fmp_articles", "fmp-articles"),
        ("press_releases", "news/press-releases-latest"),
        ("forex", "news/forex-latest"),
        ("crypto", "news/crypto-latest"),
    ],
)
async def test_news_endpoints_and_fields(monkeypatch, topic, endpoint):
    """Article-specific fields survive normalization into the shared news model."""
    urls = []

    async def get_data_many(url, **kwargs):
        urls.append(url)
        if topic == "fmp_articles":
            return [
                {
                    "title": "Company report",
                    "date": "2025-01-02 12:00:00",
                    "content": "Article body",
                    "tickers": "AAPL",
                    "image": "https://example.com/image.png",
                    "link": "https://example.com/article",
                    "author": "Article author",
                    "site": "FMP",
                }
            ]
        return [
            {
                "title": "Company report",
                "publishedDate": "2025-01-02 12:00:00",
                "text": "Article excerpt",
                "url": "https://example.com/article",
                "publisher": "Article author",
                "site": "News site",
            }
        ]

    monkeypatch.setattr("openbb_fmp.utils.helpers.get_data_many", get_data_many)
    results = await FMPWorldNewsFetcher.fetch_data(
        {"topic": topic, "limit": 1}, {"fmp_api_key": "MOCK_API_KEY"}
    )

    assert isinstance(results, list)
    assert urlsplit(urls[0]).path == f"/stable/{endpoint}"
    assert parse_qs(urlsplit(urls[0]).query)["page"] == ["0"]
    assert results[0].title == "Company report"
    assert results[0].date.date() == date(2025, 1, 2)
    assert results[0].url == "https://example.com/article"
    assert results[0].author == "Article author"
    if topic == "fmp_articles":
        assert results[0].body == "Article body"
        assert results[0].source == "FMP"
    else:
        assert results[0].excerpt == "Article excerpt"
