"""Workspace templates, generated widgets, and standard MCP tools."""

from pathlib import Path

import pytest
import vcr


async def test_workspace_dashboard():
    pytest.importorskip("openbb_equity")
    widgets_module = pytest.importorskip("openbb_platform_api.utils.widgets")
    from openbb_core.api.rest_api import app

    from openbb_fmp.catalog import build_catalog
    from openbb_fmp.router import apps

    widgets = widgets_module.build_json(app.openapi(), [])
    catalog = build_catalog(app.openapi())
    assert set(catalog.model_widgets.values()) <= widgets.keys()
    dashboards = await apps()
    for dashboard in dashboards:
        groups = {group["name"]: group for group in dashboard["groups"]}
        assert groups["Symbol"]["paramName"] == "symbol"
        assert groups["Symbol"]["type"] == "endpointParam"
        for group in groups.values():
            assert set(group["widgetIds"]) <= widgets.keys()
        for tab in dashboard["tabs"].values():
            for item in tab["layout"]:
                assert item["i"] in widgets, item["i"]
                widget = widgets[item["i"]]
                assert widget["name"] and widget["description"]
                assert set(item.get("groups", [])) <= groups.keys()
                if "Symbol" in item.get("groups", []):
                    symbol = next(
                        param
                        for param in widget["params"]
                        if param["paramName"] == "symbol"
                    )
                    assert symbol["type"] == "endpoint"
                    assert symbol["searchParam"] == "query"
                    assert symbol["optionsEndpoint"].endswith("/fmp/options/symbols")


@pytest.fixture
def mcp_server():
    pytest.importorskip("openbb_equity")
    mcp_app = pytest.importorskip("openbb_mcp_server.app.app")
    from openbb_core.api.rest_api import app
    from openbb_mcp_server.models.settings import MCPSettings

    settings = MCPSettings(
        api_prefix="/api/v1",
        default_skills_dir=None,
        enable_cli_tools=False,
        enable_tool_discovery=False,
    )
    return mcp_app.create_mcp_server(settings, app)


@pytest.mark.parametrize("tool_name", ["equity_price_quote", "fmp_equity_quote"])
async def test_mcp_tools(mcp_server, quote_recording, tool_name):
    from fastmcp import Client
    from openbb_core.app.router import CommandMap
    from openbb_mcp_server.utils.fastapi import route_naming

    from openbb_fmp import fmp_provider

    async with Client(mcp_server) as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        data_tools = {
            route_naming(path, "")[2]
            for path, model in CommandMap().commands_model.items()
            if model in fmp_provider.fetcher_dict
        }
        assert data_tools
        assert data_tools <= tools.keys()
        assert {
            f"fmp_options_{name}"
            for name in (
                "exchanges",
                "screener_exchanges",
                "etf_exchanges",
                "sectors",
                "screener_sectors",
                "industries",
                "screener_industries",
                "countries",
                "transcript_years",
                "transcript_quarters",
                "symbols",
                "crypto_symbols",
                "currency_symbols",
                "index_symbols",
            )
        } <= tools.keys()
        year_schema = tools["equity_fundamental_transcript"].input_schema["properties"][
            "year"
        ]
        quarter_schema = tools["equity_fundamental_transcript"].input_schema[
            "properties"
        ]["quarter"]
        assert "fmp_options_transcript_years" in year_schema["description"]
        assert "fmp_options_transcript_quarters" in quarter_schema["description"]
        assert "year=<the year you pass here>" in quarter_schema["description"]
        result = await client.call_tool(
            tool_name, {"symbol": "AAPL", "provider": "fmp"}
        )
        assert not result.is_error
        assert "AAPL" in str(result.content)


@pytest.mark.parametrize(
    "tool_name,arguments,cassette,expected",
    [
        (
            "fmp_options_screener_sectors",
            {},
            "test_market_categories[sector]",
            "technology",
        ),
        (
            "fmp_options_symbols",
            {"query": "AAPL"},
            "test_live_symbol_options[ticker]",
            "AAPL",
        ),
    ],
)
async def test_mcp_parameter_lookup(
    mcp_server, tool_name, arguments, cassette, expected
):
    from fastmcp import Client

    from openbb_fmp import parameters

    parameters._cache.clear()
    path = (
        Path(__file__).parent
        / "record/http/test_fmp_fetchers"
        / f"{cassette}_urllib3_v2.yaml"
    )
    with vcr.VCR(
        record_mode="none",
        ignore_hosts=["testserver", "fastapi"],
        filter_query_parameters=[("apikey", "MOCK_API_KEY")],
    ).use_cassette(str(path)):
        async with Client(mcp_server) as client:
            result = await client.call_tool(tool_name, arguments)
    parameters._cache.clear()
    assert not result.is_error
    assert expected in str(result.content)
