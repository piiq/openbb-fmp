"""Workspace widget selection across installed OpenBB routers."""

from copy import deepcopy
from types import SimpleNamespace
from typing import Literal

import pytest


@pytest.fixture(scope="module")
def openapi():
    pytest.importorskip("openbb_equity")
    pytest.importorskip("openbb_platform_api.utils.widgets")
    from openbb_core.api.rest_api import app

    return app.openapi()


@pytest.fixture
def build_catalog():
    from openbb_fmp.catalog import build_catalog

    return build_catalog


def model_path(schema, model):
    matches = [
        path
        for path, operations in schema["paths"].items()
        if operations.get("get", {}).get("model") == model
    ]
    assert len(matches) == 1, (model, matches)
    return matches[0]


def fmp_schema(openapi):
    schema = deepcopy(openapi)
    schema["paths"] = {
        path: operations
        for path, operations in schema["paths"].items()
        if str(operations.get("get", {}).get("model", "")).startswith("Fmp")
        or not operations.get("get", {}).get("model")
    }
    for operations in schema["paths"].values():
        operation = operations.get("get", {})
        if str(operation.get("model", "")).startswith("Fmp"):
            operation.setdefault("widget_config", {}).pop("exclude", None)
    return schema


def show_fmp_quote(schema):
    operation = schema["paths"][model_path(schema, "FmpEquityQuote")]["get"]
    operation.setdefault("widget_config", {}).pop("exclude", None)


def widget_for_path(widgets, path):
    matches = [
        widget_id
        for widget_id, widget in widgets.items()
        if widget.get("endpoint") == path
        and any(
            param.get("paramName") == "provider" and param.get("value") == "fmp"
            for param in widget.get("params", [])
        )
        and widget.get("type") != "chart"
    ]
    assert len(matches) == 1, (path, matches)
    return matches[0]


def test_standard_router_widget_is_preferred(openapi, build_catalog):
    from openbb_platform_api.utils.widgets import build_json

    standard_path = model_path(openapi, "EquityQuote")
    vendor_path = model_path(openapi, "FmpEquityQuote")
    standard_widget = widget_for_path(build_json(deepcopy(openapi), []), standard_path)

    catalog = build_catalog(openapi)

    assert catalog.model_widgets["EquityQuote"] == standard_widget
    assert not any(
        widget.get("endpoint") == vendor_path for widget in catalog.widgets.values()
    )
    assert all(
        openapi["paths"][widget["endpoint"]]["get"]["model"].startswith("Fmp")
        for widget in catalog.widgets.values()
    )


def test_published_widgets_omit_exclusion_metadata(openapi):
    from openbb_platform_api.utils.widgets import build_json

    widgets = build_json(deepcopy(openapi), [])
    fallback_path = model_path(openapi, "FmpAvailableExchanges")

    assert widgets["fmp_available_exchanges_fmp_obb"]["endpoint"] == fallback_path
    assert all("exclude" not in widget for widget in widgets.values())


def test_fmp_widgets_cover_standalone_installation(openapi, build_catalog):
    schema = fmp_schema(openapi)
    models = {
        operation["get"]["model"][3:]: path
        for path, operation in schema["paths"].items()
        if str(operation.get("get", {}).get("model", "")).startswith("Fmp")
    }
    assert "EquityQuote" in models
    assert "TechnicalIndicator" in models

    catalog = build_catalog(schema)

    assert catalog.model_widgets.keys() == models.keys()
    for model, path in models.items():
        widget = catalog.widgets[catalog.model_widgets[model]]
        assert widget["endpoint"] == path


def test_missing_standard_route_uses_vendor_widget(openapi, build_catalog):
    schema = deepcopy(openapi)
    del schema["paths"][model_path(schema, "EquityQuote")]
    show_fmp_quote(schema)

    catalog = build_catalog(schema)

    quote_widget = catalog.widgets[catalog.model_widgets["EquityQuote"]]
    assert quote_widget["endpoint"] == model_path(schema, "FmpEquityQuote")
    assert catalog.model_widgets["EquityHistorical"] not in catalog.widgets


def test_other_provider_route_does_not_hide_fmp_widget(openapi, build_catalog):
    schema = deepcopy(openapi)
    operation = schema["paths"][model_path(schema, "EquityQuote")]["get"]
    provider = next(
        parameter
        for parameter in operation["parameters"]
        if parameter["name"] == "provider"
    )
    provider["schema"] = {
        "const": "other_provider",
        "type": "string",
        "default": "other_provider",
        "title": "Provider",
    }
    show_fmp_quote(schema)

    catalog = build_catalog(schema)

    widget = catalog.widgets[catalog.model_widgets["EquityQuote"]]
    assert widget["endpoint"] == model_path(schema, "FmpEquityQuote")


def test_excluded_standard_widget_uses_vendor_widget(openapi, build_catalog):
    schema = deepcopy(openapi)
    operation = schema["paths"][model_path(schema, "EquityQuote")]["get"]
    operation["widget_config"] = {"exclude": True}
    show_fmp_quote(schema)

    catalog = build_catalog(schema)

    widget = catalog.widgets[catalog.model_widgets["EquityQuote"]]
    assert widget["endpoint"] == model_path(schema, "FmpEquityQuote")


def test_unavailable_fallback_is_not_published(openapi, build_catalog):
    schema = deepcopy(openapi)
    del schema["paths"][model_path(schema, "EquityQuote")]
    vendor_path = model_path(schema, "FmpEquityQuote")
    schema["paths"][vendor_path]["get"].setdefault("widget_config", {})["exclude"] = (
        True
    )

    catalog = build_catalog(schema)

    assert "EquityQuote" not in catalog.model_widgets
    assert not any(
        widget.get("endpoint") == vendor_path for widget in catalog.widgets.values()
    )


def test_catalog_preserves_data_operations(openapi, build_catalog):
    schema = deepcopy(openapi)
    before = deepcopy(schema)

    build_catalog(schema)

    assert schema == before


def test_platform_catalog_matches_selected_widgets(openapi, build_catalog, monkeypatch):
    from openbb_platform_api.service import widgets_service

    monkeypatch.setattr(widgets_service, "FIRST_RUN", False)
    monkeypatch.setattr(widgets_service, "PATH_WIDGETS", {})
    catalog = build_catalog(openapi)

    widgets = widgets_service.get_widgets_json(False, deepcopy(openapi), [])

    assert set(catalog.model_widgets.values()) <= widgets.keys()
    assert catalog.widgets.keys() <= widgets.keys()
    for canonical_model, selected_id in catalog.model_widgets.items():
        vendor_path = model_path(openapi, f"Fmp{canonical_model}")
        vendor_widgets = [
            widget
            for widget in widgets.values()
            if widget.get("endpoint") == vendor_path
        ]
        if selected_id in catalog.widgets:
            assert vendor_widgets
        else:
            assert not vendor_widgets


def test_fallback_parameters_reference_lookup_routes(openapi, build_catalog):
    schema = fmp_schema(openapi)
    catalog = build_catalog(schema)
    screener_id = catalog.model_widgets["EquityScreener"]
    screener = catalog.widgets[screener_id]
    path = screener["endpoint"].split("/fmp/", 1)[0] + "/fmp/"
    parameters = {parameter["paramName"]: parameter for parameter in screener["params"]}
    for name in ("sector", "industry", "country", "exchange"):
        endpoint = parameters[name]["optionsEndpoint"]
        assert endpoint.startswith(f"{path}options/")
        assert endpoint in schema["paths"]


@pytest.mark.parametrize("extension_kind", ["router", "api_router"])
@pytest.mark.parametrize(
    ("provider", "method", "widget_config", "include_in_schema", "expected"),
    [
        ("fmp", "GET", {}, True, {"EquityQuote"}),
        ("required_fmp", "GET", {}, True, {"EquityQuote"}),
        ("other", "GET", {}, True, set()),
        (None, "GET", {}, True, set()),
        ("fmp", "POST", {}, True, set()),
        ("fmp", "GET", {"exclude": True}, True, set()),
        ("fmp", "GET", {"type": "chart"}, True, set()),
        ("fmp", "GET", {}, False, set()),
    ],
)
def test_runtime_exclusion_requires_visible_fmp_get_widget(
    monkeypatch,
    extension_kind,
    provider,
    method,
    widget_config,
    include_in_schema,
    expected,
):
    from fastapi import APIRouter
    from openbb_core.app.extension_loader import ExtensionLoader
    from openbb_core.app.router import Router

    from openbb_fmp.router import _standard_widget_models

    async def fmp_endpoint(provider: Literal["fmp"] = "fmp"):
        return []

    async def required_fmp_endpoint(provider: Literal["fmp"]):
        return []

    async def other_endpoint(provider: Literal["other"] = "other"):
        return []

    async def endpoint_without_provider():
        return []

    endpoints = {
        "fmp": fmp_endpoint,
        "required_fmp": required_fmp_endpoint,
        "other": other_endpoint,
        None: endpoint_without_provider,
    }
    extension = Router() if extension_kind == "router" else APIRouter()
    api_router = extension.api_router if isinstance(extension, Router) else extension
    api_router.add_api_route(
        "/quote",
        endpoints[provider],
        methods=[method],
        include_in_schema=include_in_schema,
        openapi_extra={"model": "EquityQuote", "widget_config": widget_config},
    )
    entry_point = SimpleNamespace(name="equity", load=lambda: extension)
    monkeypatch.setattr(
        ExtensionLoader, "core_entry_points", property(lambda self: [entry_point])
    )

    assert _standard_widget_models() == expected
