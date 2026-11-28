"""Exercise installed entry points, generated commands, and the REST API."""

from importlib.metadata import entry_points
from pathlib import Path
from typing import Any, cast

import pytest
import vcr
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from openbb_fmp import STANDARD_FETCHERS, fmp_provider
from openbb_fmp.router import router


@pytest.mark.parametrize("model", STANDARD_FETCHERS)
def test_standalone_command(model):
    """Every restored model has a command bound to the FMP provider."""
    from openbb_core.provider.utils.helpers import to_snake_case

    routes = {
        route.path: route
        for route in router.api_router.routes
        if isinstance(route, APIRoute)
    }
    route = routes[f"/{to_snake_case(model)}"]
    assert route.openapi_extra is not None
    assert route.openapi_extra["model"] == f"Fmp{model}"
    assert fmp_provider.fetcher_dict[f"Fmp{model}"] is STANDARD_FETCHERS[model]
    assert fmp_provider.fetcher_dict[model] is STANDARD_FETCHERS[model]


def test_installed_entry_points():
    provider = entry_points(group="openbb_provider_extension", name="fmp")
    extension = entry_points(group="openbb_core_extension", name="fmp")
    assert list(provider)[0].load() is fmp_provider
    assert list(extension)[0].load() is router
    assert fmp_provider.credentials == ["fmp_api_key"]


@pytest.fixture
def quote_recording():
    cassette = (
        Path(__file__).parent
        / "record/http/test_fmp_fetchers"
        / "test_fmp_equity_quote_fetcher_urllib3_v2.yaml"
    )
    with vcr.VCR(
        record_mode="none", filter_query_parameters=[("apikey", "MOCK_API_KEY")]
    ).use_cassette(str(cassette)):
        yield


def test_python_client(quote_recording):
    from openbb import obb

    client = cast(Any, obb)
    client.user.credentials.fmp_api_key = "MOCK_API_KEY"
    result = client.fmp.equity_quote(symbol="AAPL")
    assert result.provider == "fmp"
    assert result.results[0].symbol == "AAPL"
    assert not result.to_dataframe().empty


def test_rest_api(quote_recording, monkeypatch):
    from openbb_core.api.rest_api import app

    monkeypatch.setenv("FMP_API_KEY", "MOCK_API_KEY")
    with TestClient(app) as client:
        response = client.get("/api/v1/fmp/equity_quote", params={"symbol": "AAPL"})
    assert response.status_code == 200, response.text
    assert response.json()["provider"] == "fmp"
    assert response.json()["results"][0]["symbol"] == "AAPL"


def test_cli(quote_recording, capsys):
    cli = pytest.importorskip("openbb_cli.cli")
    assert cli.main(["fmp.equity_quote", "--symbol", "AAPL"]) == 0
    output = capsys.readouterr().out
    assert "AAPL" in output


def test_standard_router(quote_recording):
    pytest.importorskip("openbb_equity")
    from openbb import obb

    client = cast(Any, obb)
    result = client.equity.price.quote(symbol="AAPL", provider="fmp")
    assert result.provider == "fmp"
    assert result.results[0].symbol == "AAPL"
