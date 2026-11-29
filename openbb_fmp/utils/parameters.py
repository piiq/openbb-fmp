"""Workspace parameter lookup definitions shared with MCP."""

from openbb_core.app.service.system_service import SystemService


def parameter_options(endpoint: str, **params: str) -> dict:
    """Describe a parameter backed by an FMP options endpoint."""
    config: dict = {
        "type": "endpoint",
        "optionsEndpoint": (
            f"{SystemService().system_settings.api_settings.prefix}/fmp/options/{endpoint}"
        ),
    }
    if params:
        config["optionsParams"] = params
    return {"x-widget_config": config}


def symbol_options(endpoint: str, *, multiple: bool) -> dict:
    """Describe remote ticker search while preserving endpoint symbol limits."""
    config = parameter_options(endpoint)
    config["x-widget_config"].update(
        searchParam="query", allowCustom=True, multiSelect=multiple, multiple=False
    )
    return config
