"""FMP data exposed through existing OpenBB search and comparison commands."""

from pathlib import Path
from typing import Any, cast

import pytest
import vcr
from fastapi.testclient import TestClient
from pydantic import ValidationError

from openbb_fmp.models.compare_groups import FMPCompareGroupsFetcher
from openbb_fmp.models.equity_search import FMPEquitySearchFetcher


def _replay(name: str):
    path = (
        Path(__file__).parent
        / "record/http/test_fmp_fetchers"
        / f"{name}_urllib3_v2.yaml"
    )
    return vcr.VCR(
        record_mode="none",
        ignore_hosts=["fastapi", "testserver"],
        filter_query_parameters=[("apikey", "MOCK_API_KEY")],
    ).use_cassette(str(path), allow_playback_repeats=True)


def _group_params(group: str, metric: str, historical: bool) -> dict[str, Any]:
    params: dict[str, Any] = {
        "group": group,
        "metric": metric,
        group: "Technology" if group == "sector" else "Biotechnology",
        "exchange": "NASDAQ",
        "historical": historical,
    }
    if historical:
        params.update(start_date="2025-01-02", end_date="2025-01-03")
    else:
        params["date"] = "2025-01-02"
    return params


@pytest.mark.parametrize("group", ["sector", "industry"])
@pytest.mark.parametrize("metric", ["performance", "pe"])
@pytest.mark.parametrize("historical", [False, True])
async def test_compare_groups_fetcher(group, metric, historical):
    params = _group_params(group, metric, historical)
    with _replay(f"test_market_context[{historical}-{group}_{metric}]"):
        rows = await FMPCompareGroupsFetcher.fetch_data(
            params, {"fmp_api_key": "MOCK_API_KEY"}
        )
    assert isinstance(rows, list)
    assert len(rows) == (2 if historical else 1)
    assert all(row.group == group and row.name == params[group] for row in rows)
    assert all(row.exchange == "NASDAQ" for row in rows)
    field = "change_percent" if metric == "performance" else "pe_ratio"
    other = "pe_ratio" if metric == "performance" else "change_percent"
    assert all(getattr(row, field) is not None for row in rows)
    assert all(getattr(row, other) is None for row in rows)
    assert all(not row.model_extra for row in rows)


def test_compare_groups_preserves_return_units():
    query = FMPCompareGroupsFetcher.transform_query({"group": "sector"})
    rows = FMPCompareGroupsFetcher.transform_data(
        query,
        [
            {
                "date": "2025-01-02",
                "exchange": "NASDAQ",
                "sector": "Technology",
                "averageChange": 1.25,
            }
        ],
    )
    assert rows[0].change_percent == 0.0125


@pytest.mark.parametrize(
    "params",
    [
        {"group": "sector", "industry": "Biotechnology"},
        {"group": "industry", "sector": "Technology"},
        {"historical": True},
        {"date": "2025-01-02", "start_date": "2025-01-01"},
    ],
)
def test_compare_groups_rejects_incompatible_filters(params):
    with pytest.raises(ValidationError):
        FMPCompareGroupsFetcher.transform_query(params)


async def test_cross_listing_search_fetcher():
    with _replay("test_exchange_variants"):
        rows = await FMPEquitySearchFetcher.fetch_data(
            {"query": "aapl", "cross_listings": True},
            {"fmp_api_key": "MOCK_API_KEY"},
        )
    assert isinstance(rows, list)
    assert len(rows) > 1
    assert all(
        row.name and row.currency and row.exchange and row.exchange_name for row in rows
    )
    apple = next(row for row in rows if row.symbol == "AAPL")
    assert apple.exchange == "NASDAQ"
    assert apple.market_cap
    assert apple.price
    assert apple.is_actively_trading is True


@pytest.mark.parametrize(
    "params",
    [
        {"query": "037833100", "identifier_type": "cusip"},
        {"query": "AAPL", "exchange": "NASDAQ"},
        {"query": "Apple Inc"},
        {"query": "AAPL,MSFT"},
    ],
)
def test_cross_listing_search_requires_one_ticker(params):
    with pytest.raises(ValidationError, match="Cross-listing"):
        FMPEquitySearchFetcher.transform_query({**params, "cross_listings": True})


@pytest.mark.parametrize("group", ["sector", "industry"])
@pytest.mark.parametrize("metric", ["performance", "pe"])
@pytest.mark.parametrize("historical", [False, True])
def test_standard_groups_python_and_api(group, metric, historical):
    pytest.importorskip("openbb_equity")
    from openbb import obb
    from openbb_core.api.rest_api import app

    params = _group_params(group, metric, historical)
    with _replay(f"test_market_context[{historical}-{group}_{metric}]"):
        result = cast(Any, obb).equity.compare.groups(**params, provider="fmp")
        assert result.provider == "fmp"
        assert result.results[0].name == params[group]
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/equity/compare/groups", params={**params, "provider": "fmp"}
            )
    assert response.status_code == 200, response.text
    assert response.json()["results"][0]["name"] == params[group]


def test_standard_cross_listing_search_python_and_api():
    pytest.importorskip("openbb_equity")
    from openbb import obb
    from openbb_core.api.rest_api import app

    params = {"query": "AAPL", "cross_listings": True, "provider": "fmp"}
    with _replay("test_exchange_variants"):
        result = cast(Any, obb).equity.search(**params)
        assert result.provider == "fmp"
        assert len(result.results) > 1
        with TestClient(app) as client:
            response = client.get("/api/v1/equity/search", params=params)
    assert response.status_code == 200, response.text
    rows = response.json()["results"]
    assert len(rows) > 1
    assert next(row for row in rows if row["symbol"] == "AAPL")["exchange"] == "NASDAQ"
