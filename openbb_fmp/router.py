"""Provider-specific commands and Workspace equity research template."""

import json
from pathlib import Path
from typing import get_args

from fastapi import FastAPI
from fastapi.dependencies.utils import get_flat_params
from openbb_core.app.extension_loader import ExtensionLoader
from openbb_core.app.model.command_context import CommandContext
from openbb_core.app.model.obbject import OBBject
from openbb_core.app.provider_interface import (
    ExtraParams,
    ProviderChoices,
    StandardParams,
)
from openbb_core.app.query import Query
from openbb_core.app.route_iter import iter_api_routes
from openbb_core.app.router import Router
from openbb_core.provider.utils.helpers import to_snake_case

from openbb_fmp import FETCHERS
from openbb_fmp.parameters import router as options_router

router = Router(description="Financial Modeling Prep data.")
router.include_router(options_router, prefix="/options")


def _standard_widget_models() -> set[str]:
    """Find visible commands in installed domain routers without loading this router."""
    models: set[str] = set()
    for entry_point in ExtensionLoader().core_entry_points:
        if entry_point.name == "fmp":
            continue
        extension = entry_point.load()
        api_router = (
            extension.api_router if isinstance(extension, Router) else extension
        )
        if isinstance(api_router, FastAPI):
            api_router = api_router.router
        for route in iter_api_routes(api_router):
            metadata = route.openapi_extra or {}
            widget = metadata.get("widget_config", {})
            if (
                "GET" in route.methods
                and route.include_in_schema
                and not widget.get("exclude")
                and widget.get("type") != "chart"
                and any(
                    field.name == "provider"
                    and (
                        field.default == "fmp"
                        or "fmp" in get_args(field.field_info.annotation)
                    )
                    for field in get_flat_params(route.dependant)
                )
            ):
                models.add(metadata.get("model", ""))
    return models


_standard_models = _standard_widget_models()


def _register_command(model: str) -> None:
    """Bind a command to the FMP fetcher and its query and response schemas."""

    async def command(
        cc: CommandContext,
        provider_choices: ProviderChoices,
        standard_params: StandardParams,
        extra_params: ExtraParams,
    ) -> OBBject:
        return await OBBject.from_query(Query(**locals()))

    command.__name__ = to_snake_case(model)
    command.__qualname__ = command.__name__
    label = " ".join(
        word.upper()
        if word in {"etf", "eps", "ebitda", "esg", "ipo", "nport", "pe"}
        else word.title()
        for word in command.__name__.split("_")
    )
    command.__doc__ = f"Get {label.lower()} from Financial Modeling Prep."
    router.command(
        model=f"Fmp{model}",
        widget_config={
            "name": label,
            "description": command.__doc__,
            "source": ["FMP"],
            **({"exclude": True} if model in _standard_models else {}),
            "runButton": True,
            "refetchInterval": False,
        },
        mcp_config={"expose": True},
    )(command)


for _model in FETCHERS:
    _register_command(_model)


@router.api_router.get("/apps.json", include_in_schema=False)
async def apps() -> list:
    """Resolve dashboard widget IDs against the installed domain routers."""
    from openbb_core.api.rest_api import app

    from openbb_fmp.catalog import build_catalog

    catalog = build_catalog(app.openapi())
    widget_ids = {
        f"fmp_{to_snake_case(model)}_fmp_obb": widget_id
        for model, widget_id in catalog.model_widgets.items()
    }
    dashboards = json.loads((Path(__file__).parent / "assets/apps.json").read_text())
    for dashboard in dashboards:
        for group in dashboard.get("groups", []):
            group["widgetIds"] = [
                widget_ids[item] for item in group.get("widgetIds", [])
            ]
        for tab in dashboard["tabs"].values():
            for item in tab["layout"]:
                item["i"] = widget_ids[item["i"]]
    return dashboards
