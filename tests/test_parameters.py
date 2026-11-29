"""Reference-backed dropdowns and dependent transcript choices."""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
import vcr
from fastapi.testclient import TestClient

from openbb_fmp import parameters
from openbb_fmp.models.equity_screener import FMPEquityScreenerQueryParams
from openbb_fmp.models.etf_search import FMPEtfSearchQueryParams
from openbb_fmp.utils.definitions import Sectors


@pytest.fixture(autouse=True)
def clear_options_cache():
    parameters._cache.clear()
    yield
    parameters._cache.clear()


def _replay(name):
    path = (
        Path(__file__).parent
        / "record/http/test_fmp_fetchers"
        / f"{name}_urllib3_v2.yaml"
    )
    return vcr.VCR(
        record_mode="none",
        ignore_hosts=["testserver", "fastapi"],
        filter_query_parameters=[("apikey", "MOCK_API_KEY")],
    ).use_cassette(str(path))


@pytest.mark.parametrize(
    "endpoint,cassette,expected",
    [
        ("exchanges", "test_available_exchanges", "NASDAQ"),
        ("screener_exchanges", "test_available_exchanges", "NASDAQ"),
        ("etf_exchanges", "test_available_exchanges", "nasdaq"),
        ("sectors", "test_market_categories[sector]", "Technology"),
        ("screener_sectors", "test_market_categories[sector]", "technology"),
        ("industries", "test_market_categories[industry]", "Consumer Electronics"),
        (
            "screener_industries",
            "test_market_categories[industry]",
            "consumer_electronics",
        ),
        ("countries", "test_market_categories[country]", "US"),
    ],
)
def test_reference_dropdown(endpoint, cassette, expected):
    from openbb_core.api.rest_api import app

    with _replay(cassette), TestClient(app) as client:
        response = client.get(f"/api/v1/fmp/options/{endpoint}")
    assert response.status_code == 200, response.text
    rows = response.json()
    assert rows and all(row["label"] and row["value"] for row in rows)
    assert expected in {row["value"] for row in rows}
    assert all(set(row) == {"label", "value"} for row in rows)
    fields = {
        "screener_exchanges": "exchange",
        "screener_sectors": "sector",
        "screener_industries": "industry",
        "countries": "country",
    }
    if endpoint in fields:
        for row in rows:
            FMPEquityScreenerQueryParams(**{fields[endpoint]: row["value"]})
    if endpoint == "screener_sectors":
        assert {row["value"] for row in rows} == set(Sectors.__args__)
    if endpoint == "etf_exchanges":
        for row in rows:
            FMPEtfSearchQueryParams(exchange=row["value"])
    if endpoint == "countries":
        for row in rows:
            FMPEtfSearchQueryParams(country=row["value"])


def test_transcript_dependent_choices_share_request():
    from openbb_core.api.rest_api import app

    with (
        _replay("test_fmp_earnings_call_transcript_fetcher") as cassette,
        TestClient(app) as client,
    ):
        years = client.get(
            "/api/v1/fmp/options/transcript_years", params={"symbol": "AAPL"}
        )
        assert years.status_code == 200, years.text
        year = years.json()[0]["value"]
        quarters = client.get(
            "/api/v1/fmp/options/transcript_quarters",
            params={"symbol": "AAPL", "year": year},
        )
        assert quarters.status_code == 200, quarters.text
        assert quarters.json()
        assert all(
            row["label"] == f"Q{row['value']}" and row["value"] in (1, 2, 3, 4)
            for row in quarters.json()
        )
        assert cassette.play_count == 1
        other_year = client.get(
            "/api/v1/fmp/options/transcript_quarters",
            params={"symbol": "AAPL", "year": 1800},
        )
        assert other_year.status_code == 200 and other_year.json() == []
        assert cassette.play_count == 1


async def test_reference_cache_expiry_and_credentials(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(parameters, "monotonic", lambda: clock[0])
    fetch = AsyncMock(return_value=[{"sector": "Technology"}])
    monkeypatch.setattr(parameters.FMPMarketCategoriesFetcher, "aextract_data", fetch)
    await parameters._reference("sector", "first-key")
    await parameters._reference("sector", "first-key")
    assert fetch.await_count == 1
    await parameters._reference("sector", "second-key")
    assert fetch.await_count == 2
    clock[0] += 3601
    await parameters._reference("sector", "first-key")
    assert fetch.await_count == 3


async def test_failed_options_not_cached(monkeypatch):
    from openbb_core.provider.utils.errors import UnauthorizedError

    fetch = AsyncMock(
        side_effect=[
            UnauthorizedError("Check your FMP key."),
            [{"sector": "Technology"}],
        ]
    )
    monkeypatch.setattr(parameters.FMPMarketCategoriesFetcher, "aextract_data", fetch)
    with pytest.raises(UnauthorizedError):
        await parameters._reference("sector", "test-key")
    assert await parameters._reference("sector", "test-key") == [
        {"sector": "Technology"}
    ]
    assert fetch.await_count == 2


def test_parameter_widget_metadata():
    from openbb_core.api.rest_api import app
    from openbb_platform_api.utils.widgets import build_json

    widgets = build_json(app.openapi(), [])
    assert not any(name.startswith("fmp_options_") for name in widgets)
    for widget_id, expected in [
        ("equity_search_fmp_obb", {"exchange": "exchanges"}),
        ("fmp_sector_pe_fmp_obb", {"exchange": "exchanges", "sector": "sectors"}),
        (
            "fmp_sector_performance_fmp_obb",
            {"exchange": "exchanges", "sector": "sectors"},
        ),
        (
            "fmp_industry_pe_fmp_obb",
            {"exchange": "exchanges", "industry": "industries"},
        ),
        (
            "fmp_industry_performance_fmp_obb",
            {"exchange": "exchanges", "industry": "industries"},
        ),
        ("fmp_market_hours_fmp_obb", {"exchange": "exchanges"}),
        ("fmp_exchange_holidays_fmp_obb", {"exchange": "exchanges"}),
        (
            "equity_screener_fmp_obb",
            {
                "exchange": "screener_exchanges",
                "sector": "screener_sectors",
                "industry": "screener_industries",
                "country": "countries",
            },
        ),
        ("etf_search_fmp_obb", {"exchange": "etf_exchanges", "country": "countries"}),
        (
            "equity_compare_groups_fmp_obb",
            {"exchange": "exchanges", "sector": "sectors", "industry": "industries"},
        ),
        (
            "equity_fundamental_transcript_fmp_obb",
            {"year": "transcript_years", "quarter": "transcript_quarters"},
        ),
    ]:
        params = {param["paramName"]: param for param in widgets[widget_id]["params"]}
        for field, endpoint in expected.items():
            assert params[field]["type"] == "endpoint"
            assert params[field]["optionsEndpoint"] == f"/api/v1/fmp/options/{endpoint}"
    transcript = {
        param["paramName"]: param
        for param in widgets["equity_fundamental_transcript_fmp_obb"]["params"]
    }
    assert transcript["year"]["optionsParams"] == {"symbol": "$symbol"}
    assert transcript["quarter"]["optionsParams"] == {
        "symbol": "$symbol",
        "year": "$year",
    }


@pytest.mark.parametrize(
    "model,endpoint,multiple",
    [
        ("EquityQuote", "symbols", True),
        ("EquityHistorical", "symbols", True),
        ("EtfHistorical", "symbols", True),
        ("MarketCap", "symbols", True),
        ("TechnicalIndicator", "symbols", False),
        ("DiscountedCashFlow", "symbols", False),
        ("EarningsCallTranscript", "symbols", False),
        ("CryptoHistorical", "crypto_symbols", True),
        ("CurrencyHistorical", "currency_symbols", True),
        ("IndexHistorical", "index_symbols", True),
    ],
)
def test_searchable_symbol_widgets(model, endpoint, multiple):
    from openbb_core.api.rest_api import app
    from openbb_platform_api.utils.widgets import build_json

    from openbb_fmp.catalog import build_catalog

    schema = app.openapi()
    catalog = build_catalog(schema)
    widget = build_json(schema, [])[catalog.model_widgets[model]]
    symbol = next(p for p in widget["params"] if p["paramName"] == "symbol")
    assert symbol["type"] == "endpoint"
    assert symbol["searchParam"] == "query"
    assert symbol["allowCustom"] is True
    assert symbol["multiple"] is False
    assert symbol["multiSelect"] is multiple
    assert symbol["optionsEndpoint"] == f"/api/v1/fmp/options/{endpoint}"
    assert symbol["optionsEndpoint"] in schema["paths"]


def test_parameter_groups_preserve_identifier_formats():
    from openbb_core.api.rest_api import app
    from openbb_platform_api.utils.widgets import build_json

    widgets = build_json(app.openapi(), [])

    def endpoint(widget_id, field):
        params = {param["paramName"]: param for param in widgets[widget_id]["params"]}
        return params[field]["optionsEndpoint"]

    assert (
        len(
            {
                endpoint(name, "exchange")
                for name in (
                    "equity_search_fmp_obb",
                    "equity_screener_fmp_obb",
                    "etf_search_fmp_obb",
                )
            }
        )
        == 3
    )
    for field in ("sector", "industry"):
        assert endpoint("equity_screener_fmp_obb", field) != endpoint(
            "equity_compare_groups_fmp_obb", field
        )
    assert endpoint("equity_screener_fmp_obb", "country") == endpoint(
        "etf_search_fmp_obb", "country"
    )
    assert widgets["equity_compare_groups_fmp_obb"]["runButton"] is True
    assert widgets["equity_compare_groups_fmp_obb"]["refetchInterval"] is False


async def test_concurrent_lookups_share_request(monkeypatch):
    started = asyncio.Event()
    release = asyncio.Event()

    async def response(*args, **kwargs):
        started.set()
        await release.wait()
        return [{"sector": "Technology"}]

    fetch = AsyncMock(side_effect=response)
    monkeypatch.setattr(parameters.FMPMarketCategoriesFetcher, "aextract_data", fetch)
    first = asyncio.create_task(parameters._reference("sector", "test-key"))
    await started.wait()
    second = asyncio.create_task(parameters._reference("sector", "test-key"))
    release.set()
    results = await asyncio.gather(first, second)
    assert results == [[{"sector": "Technology"}], [{"sector": "Technology"}]]
    assert fetch.await_count == 1
