"""Validate stable calendar events requests and earnings response fields."""

from datetime import date, timedelta
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit

import pytest
from openbb_core.provider.utils.errors import EmptyDataError

from openbb_fmp.models.calendar_events import FMPCalendarEventsFetcher


@pytest.mark.parametrize(
    ("start", "end", "ranges"),
    [
        ("2025-01-07", "2025-01-07", [("2025-01-07", "2025-01-07")]),
        (
            "2025-01-01",
            "2025-01-16",
            [("2025-01-01", "2025-01-08"), ("2025-01-09", "2025-01-16")],
        ),
    ],
)
async def test_stable_calendar_events(monkeypatch, start, end, ranges):
    request = AsyncMock(
        return_value=[
            {
                "symbol": "AAPL",
                "date": start,
                "epsActual": None,
                "epsEstimated": 2.5,
                "revenueActual": None,
                "revenueEstimated": 1000000,
                "lastUpdated": "2025-01-01",
            }
        ]
    )
    monkeypatch.setattr("openbb_fmp.utils.helpers.get_data_urls", request)

    result = await FMPCalendarEventsFetcher.fetch_data(
        {"start_date": start, "end_date": end}, {"fmp_api_key": "MOCK_API_KEY"}
    )
    assert isinstance(result, list)

    urls = request.call_args.args[0]
    assert [urlsplit(url).path for url in urls] == ["/stable/earnings-calendar"] * len(
        ranges
    )
    assert [
        (
            parse_qs(urlsplit(url).query)["from"][0],
            parse_qs(urlsplit(url).query)["to"][0],
        )
        for url in urls
    ] == ranges
    assert result[0].date == date.fromisoformat(start)
    assert result[0].eps_actual is None
    assert result[0].eps_consensus == 2.5
    assert result[0].revenue_consensus == 1000000
    assert result[0].last_updated == date(2025, 1, 1)
    assert "announcement_date" not in result[0].model_dump()


def test_calendar_events_default_dates():
    query = FMPCalendarEventsFetcher.transform_query({})
    assert query.start_date == date.today()
    assert query.end_date == date.today() + timedelta(days=3)


def test_calendar_events_reversed_dates():
    with pytest.raises(ValueError, match="start_date must be on or before end_date"):
        FMPCalendarEventsFetcher.transform_query(
            {"start_date": "2025-01-08", "end_date": "2025-01-07"}
        )


async def test_calendar_events_empty_response(monkeypatch):
    monkeypatch.setattr(
        "openbb_fmp.utils.helpers.get_data_urls", AsyncMock(return_value=[])
    )
    with pytest.raises(EmptyDataError):
        await FMPCalendarEventsFetcher.fetch_data(
            {"start_date": "2025-01-07", "end_date": "2025-01-07"},
            {"fmp_api_key": "MOCK_API_KEY"},
        )
