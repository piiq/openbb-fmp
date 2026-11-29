"""Recorded sector, industry, technical indicator and exchange data."""

from datetime import date
from typing import Any

import pytest
from pydantic import ValidationError

from openbb_fmp.models.market_context import (
    FMPIndustryContextQueryParams,
    FMPIndustryPeFetcher,
    FMPIndustryPerformanceFetcher,
    FMPSectorContextQueryParams,
    FMPSectorPeFetcher,
    FMPSectorPerformanceData,
    FMPSectorPerformanceFetcher,
)
from openbb_fmp.models.market_hours import (
    FMPMarketHolidaysFetcher,
    FMPMarketHolidaysQueryParams,
    FMPMarketHoursFetcher,
)
from openbb_fmp.models.technical_indicator import (
    FMPTechnicalIndicatorFetcher,
    FMPTechnicalIndicatorQueryParams,
)
from tests.test_fmp_fetchers import test_credentials
from tests.test_fmp_fetchers import vcr_config as vcr_config

CONTEXT_FETCHERS: dict[str, Any] = {
    "sector_performance": FMPSectorPerformanceFetcher,
    "industry_performance": FMPIndustryPerformanceFetcher,
    "sector_pe": FMPSectorPeFetcher,
    "industry_pe": FMPIndustryPeFetcher,
}


@pytest.mark.record_http
@pytest.mark.parametrize("model", CONTEXT_FETCHERS)
@pytest.mark.parametrize("historical", [False, True])
async def test_market_context(model, historical):
    dimension = "sector" if model.startswith("sector") else "industry"
    name = "Technology" if dimension == "sector" else "Biotechnology"
    params = {"exchange": "NASDAQ", dimension: name, "historical": historical}
    if historical:
        params.update(start_date="2025-01-02", end_date="2025-01-03")
    else:
        params["date"] = "2025-01-02"
    rows = await CONTEXT_FETCHERS[model].fetch_data(params, test_credentials)
    assert len(rows) == (2 if historical else 1)
    assert all(
        row.exchange == "NASDAQ" and getattr(row, dimension) == name for row in rows
    )
    assert all(date(2025, 1, 2) <= row.date <= date(2025, 1, 3) for row in rows)
    field = "change_percent" if model.endswith("performance") else "pe_ratio"
    assert all(getattr(row, field) is not None for row in rows)
    assert all(not row.model_extra for row in rows)


@pytest.mark.record_http
@pytest.mark.parametrize(
    "indicator",
    [
        "sma",
        "ema",
        "wma",
        "dema",
        "tema",
        "rsi",
        "standarddeviation",
        "williams",
        "adx",
    ],
)
async def test_technical_indicator(indicator):
    rows = await FMPTechnicalIndicatorFetcher.fetch_data(
        {
            "symbol": "AAPL",
            "indicator": indicator,
            "period_length": 14,
            "start_date": "2025-01-02",
            "end_date": "2025-01-03",
        },
        test_credentials,
    )
    assert isinstance(rows, list)
    assert len(rows) == 2
    assert rows[0].date < rows[1].date
    assert all(row.symbol == "AAPL" and row.indicator == indicator for row in rows)
    assert all(row.value is not None and not row.model_extra for row in rows)
    assert rows[0].unit == (
        "index" if indicator in {"rsi", "williams", "adx"} else "price"
    )
    if indicator in {"rsi", "adx"}:
        assert all(row.value is not None and 0 <= row.value <= 100 for row in rows)
    elif indicator == "williams":
        assert all(row.value is not None and -100 <= row.value <= 0 for row in rows)


@pytest.mark.record_http
@pytest.mark.parametrize("interval", ["1m", "5m", "15m", "30m", "1h", "4h"])
async def test_technical_indicator_intraday(interval):
    rows = await FMPTechnicalIndicatorFetcher.fetch_data(
        {
            "symbol": "AAPL",
            "interval": interval,
            "start_date": "2025-01-02",
            "end_date": "2025-01-02",
        },
        test_credentials,
    )
    assert isinstance(rows, list)
    assert rows
    assert all(row.date.date() == date(2025, 1, 2) for row in rows)
    assert all(row.value is not None for row in rows)


@pytest.mark.record_http
@pytest.mark.parametrize("exchange", ["NASDAQ", None])
async def test_market_hours(exchange):
    rows = await FMPMarketHoursFetcher.fetch_data(
        {"exchange": exchange, "timestamp": 1735830000}, test_credentials
    )
    assert isinstance(rows, list)
    assert rows
    if exchange:
        assert len(rows) == 1 and rows[0].exchange == exchange
    else:
        assert len(rows) > 1
    assert all(row.exchange and row.name for row in rows)
    assert all(row.opening_time and row.closing_time for row in rows)
    assert all(not row.model_extra for row in rows)


@pytest.mark.record_http
async def test_market_holidays():
    rows = await FMPMarketHolidaysFetcher.fetch_data(
        {"exchange": "NASDAQ", "start_date": "2025-01-01", "end_date": "2025-12-31"},
        test_credentials,
    )
    assert isinstance(rows, list)
    assert rows
    assert all(row.exchange == "NASDAQ" and row.date.year == 2025 for row in rows)
    assert rows == sorted(rows, key=lambda row: row.date)
    assert any(not row.is_closed and row.closing_time for row in rows)
    assert all(not row.model_extra for row in rows)


def test_market_performance_percent_units():
    row = FMPSectorPerformanceData.model_validate(
        {
            "date": "2025-01-02",
            "sector": "Technology",
            "exchange": "NASDAQ",
            "averageChange": -1.25,
        }
    )
    assert row.change_percent == -0.0125
    assert "averageChange" not in row.model_dump()


@pytest.mark.parametrize(
    "query", [FMPSectorContextQueryParams, FMPIndustryContextQueryParams]
)
@pytest.mark.parametrize(
    "params",
    [
        {"historical": True},
        {"start_date": "2025-01-02"},
        {
            "historical": True,
            "sector": "Technology",
            "industry": "Biotechnology",
            "date": "2025-01-02",
        },
        {
            "historical": True,
            "sector": "Technology",
            "industry": "Biotechnology",
            "start_date": "2025-01-03",
            "end_date": "2025-01-02",
        },
    ],
)
def test_market_context_invalid_selection(query, params):
    with pytest.raises(ValidationError):
        query(**params)


@pytest.mark.parametrize(
    "params",
    [
        {"symbol": ""},
        {"symbol": "AAPL,MSFT"},
        {"symbol": "AAPL", "indicator": "macd"},
        {"symbol": "AAPL", "period_length": 0},
        {"symbol": "AAPL", "interval": "2h"},
        {"symbol": "AAPL", "start_date": "2025-01-03", "end_date": "2025-01-02"},
    ],
)
def test_technical_indicator_invalid_selection(params):
    with pytest.raises(ValidationError):
        FMPTechnicalIndicatorQueryParams(**params)


def test_market_holidays_invalid_dates():
    with pytest.raises(ValidationError, match="start_date"):
        FMPMarketHolidaysQueryParams(start_date="2025-01-03", end_date="2025-01-02")


async def test_snapshot_weekend_default_and_empty_guidance(monkeypatch):
    from openbb_core.provider.utils.errors import EmptyDataError

    from openbb_fmp.models import market_context

    class Sunday(date):
        @classmethod
        def today(cls):
            return cls(2025, 1, 5)

    async def empty_snapshot(url, **kwargs):
        assert "date=2025-01-03" in url
        raise EmptyDataError()

    monkeypatch.setattr(market_context, "dateType", Sunday)
    monkeypatch.setattr(market_context, "get_data_many", empty_snapshot)
    with pytest.raises(EmptyDataError, match="2025-01-03.*earlier trading date"):
        await FMPSectorPerformanceFetcher.fetch_data({}, test_credentials)
