"""Verify Workspace metadata and MCP tools against OpenBB's integrations."""

import pytest
from fastapi.testclient import TestClient
from openbb_core.provider.utils.helpers import to_snake_case

from openbb_fmp import STANDARD_FETCHERS


def test_workspace_dashboard():
    widgets_module = pytest.importorskip("openbb_platform_api.utils.widgets")
    from openbb_core.api.rest_api import app

    widgets = widgets_module.build_json(app.openapi(), [])
    fmp_widgets = {
        key: value for key, value in widgets.items() if key.startswith("fmp_")
    }
    assert len(fmp_widgets) == len(STANDARD_FETCHERS)
    for widget in fmp_widgets.values():
        assert widget["name"]
        assert widget["description"]
    with TestClient(app) as client:
        response = client.get("/api/v1/fmp/apps.json")
    assert response.status_code == 200
    for dashboard in response.json():
        groups = {group["name"]: group for group in dashboard["groups"]}
        assert groups["Symbol"]["paramName"] == "symbol"
        assert groups["Symbol"]["type"] == "endpointParam"
        for tab in dashboard["tabs"].values():
            for item in tab["layout"]:
                assert item["i"] in widgets, item["i"]
                assert set(item["groups"]) <= groups.keys()


async def test_workspace_app_discovery():
    service = pytest.importorskip("openbb_platform_api.service.apps_service")
    from openbb_core.api.rest_api import app

    discovered = await service.get_additional_apps(app)
    assert discovered["/api/v1/fmp/"][0]["name"] == "FMP Equity Research"


async def test_mcp_tools(quote_recording):
    mcp_app = pytest.importorskip("openbb_mcp_server.app.app")
    from fastmcp import Client
    from openbb_core.api.rest_api import app
    from openbb_mcp_server.models.settings import MCPSettings

    settings = MCPSettings(
        api_prefix="/api/v1",
        default_skills_dir=None,
        enable_cli_tools=False,
        enable_tool_discovery=False,
        allowed_tool_categories=["fmp"],
    )
    server = mcp_app.create_mcp_server(settings, app)
    async with Client(server) as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        assert {
            f"fmp_{to_snake_case(model)}" for model in STANDARD_FETCHERS
        } <= tools.keys()
        result = await client.call_tool("fmp_equity_quote", {"symbol": "AAPL"})
        assert not result.is_error
        assert "AAPL" in str(result.content)
