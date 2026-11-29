"""Exercise the provider through standard OpenBB commands and direct fetchers."""

from importlib.metadata import entry_points
from pathlib import Path
from typing import Any, cast

import pytest
import vcr
from fastapi.testclient import TestClient
from pydantic import SecretStr

from openbb_fmp import fmp_provider


def test_installed_entry_points():
    provider = entry_points(group="openbb_provider_extension", name="fmp")
    assert list(provider)[0].load() is fmp_provider
    assert list(entry_points(group="openbb_core_extension", name="fmp"))
    assert fmp_provider.credentials == ["fmp_api_key"]
    assert (
        fmp_provider.fetcher_dict["FmpEquityQuote"]
        is fmp_provider.fetcher_dict["EquityQuote"]
    )


@pytest.mark.parametrize("dedicated", [False, True])
def test_python_client(quote_recording, dedicated):
    pytest.importorskip("openbb_equity")
    from openbb import obb

    client = cast(Any, obb)
    assert hasattr(client, "fmp")
    client.user.credentials.fmp_api_key = "MOCK_API_KEY"
    result = (
        client.fmp.equity_quote(symbol="AAPL")
        if dedicated
        else client.equity.price.quote(symbol="AAPL", provider="fmp")
    )
    assert result.provider == "fmp"
    assert result.results[0].symbol == "AAPL"
    assert not result.to_dataframe().empty


@pytest.mark.parametrize(
    "path", ["/api/v1/equity/price/quote", "/api/v1/fmp/equity_quote"]
)
def test_rest_api(quote_recording, monkeypatch, path):
    pytest.importorskip("openbb_equity")
    from openbb_core.api.rest_api import app

    monkeypatch.setenv("FMP_API_KEY", "MOCK_API_KEY")
    assert "/api/v1/fmp/equity_quote" in app.openapi()["paths"]
    with TestClient(app) as client:
        response = client.get(path, params={"symbol": "AAPL", "provider": "fmp"})
    assert response.status_code == 200, response.text
    assert response.json()["provider"] == "fmp"
    assert response.json()["results"][0]["symbol"] == "AAPL"


def test_cli(quote_recording, capsys):
    pytest.importorskip("openbb_equity")
    cli = pytest.importorskip("openbb_cli.cli")
    assert (
        cli.main(["equity.price.quote", "--symbol", "AAPL", "--provider", "fmp"]) == 0
    )
    assert "AAPL" in capsys.readouterr().out


@pytest.mark.parametrize(
    "params,cassette",
    [
        ({"query": "Apple", "limit": 2}, "test_security_search[name]"),
        (
            {"query": "037833100", "identifier_type": "cusip", "limit": 2},
            "test_security_search[cusip]",
        ),
    ],
)
def test_standard_search(params, cassette):
    pytest.importorskip("openbb_equity")
    from openbb import obb
    from openbb_core.api.rest_api import app

    path = (
        Path(__file__).parent
        / "record/http/test_fmp_fetchers"
        / f"{cassette}_urllib3_v2.yaml"
    )
    with vcr.VCR(
        record_mode="none",
        ignore_hosts=["fastapi", "testserver"],
        filter_query_parameters=[("apikey", "MOCK_API_KEY")],
    ).use_cassette(str(path), allow_playback_repeats=True):
        result = cast(Any, obb).equity.search(**params, provider="fmp")
        assert result.results[0].name
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/equity/search", params={**params, "provider": "fmp"}
            )
    assert response.status_code == 200, response.text
    assert response.json()["results"][0]["name"]


@pytest.mark.parametrize(
    "model,params,cassette,field",
    [
        (
            "DiscountedCashFlow",
            {"symbol": "AAPL", "method": "levered"},
            "test_research_dcf[levered]",
            "price",
        ),
        (
            "SectorPE",
            {
                "sector": "Technology",
                "exchange": "NASDAQ",
                "historical": True,
                "start_date": "2025-01-02",
                "end_date": "2025-01-03",
            },
            "test_market_context[True-sector_pe]",
            "pe_ratio",
        ),
    ],
)
async def test_provider_query_without_router(model, params, cassette, field):
    from openbb_core.provider.query_executor import QueryExecutor

    path = (
        Path(__file__).parent
        / "record/http/test_fmp_fetchers"
        / f"{cassette}_urllib3_v2.yaml"
    )
    with vcr.VCR(
        record_mode="none", filter_query_parameters=[("apikey", "MOCK_API_KEY")]
    ).use_cassette(str(path)):
        result = await QueryExecutor().execute(
            "fmp", model, params, {"fmp_api_key": SecretStr("MOCK_API_KEY")}
        )
    assert getattr(result[0], field) is not None
