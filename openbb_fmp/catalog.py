"""Select FMP Workspace widgets from the installed API routes."""

from copy import deepcopy
from dataclasses import dataclass


@dataclass
class WorkspaceCatalog:
    """Fallback widgets and the selected widget for each provider model."""

    widgets: dict[str, dict]
    model_widgets: dict[str, str]


def build_catalog(openapi: dict) -> WorkspaceCatalog:
    """Prefer visible standard FMP widgets over provider-specific widgets."""
    from openbb_platform_api.utils.widgets import build_json

    schema = deepcopy(openapi)
    widgets = build_json(schema, [])
    standard: dict[str, str] = {}
    fallback: dict[str, str] = {}
    for widget_id, widget in widgets.items():
        if widget.get("type") == "chart" or not any(
            param.get("paramName") == "provider" and param.get("value") == "fmp"
            for param in widget.get("params", [])
        ):
            continue
        model = (
            schema["paths"]
            .get(widget.get("endpoint"), {})
            .get("get", {})
            .get("model", "")
        )
        if model.startswith("Fmp"):
            fallback.setdefault(model[3:], widget_id)
        elif model:
            standard.setdefault(model, widget_id)
    selected = {**fallback, **standard}
    return WorkspaceCatalog(
        widgets={
            widget_id: widgets[widget_id]
            for model, widget_id in fallback.items()
            if model not in standard
        },
        model_widgets=selected,
    )
