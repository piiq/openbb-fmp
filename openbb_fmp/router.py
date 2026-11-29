"""FMP commands available without installing OpenBB's standard routers."""

import json
from pathlib import Path

from openbb_core.app.model.command_context import CommandContext
from openbb_core.app.model.obbject import OBBject
from openbb_core.app.provider_interface import (
    ExtraParams,
    ProviderChoices,
    StandardParams,
)
from openbb_core.app.query import Query
from openbb_core.app.router import Router
from openbb_core.provider.utils.helpers import to_snake_case

from openbb_fmp import STANDARD_FETCHERS

router = Router(description="Financial Modeling Prep data.")


def _register_command(model: str) -> None:
    """Register a typed OpenBB command for one FMP model."""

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
        if word in {"etf", "eps", "ebitda", "esg", "ipo", "nport"}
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
        },
    )(command)


for _model in STANDARD_FETCHERS:
    _register_command(_model)


@router.api_router.get("/apps.json", include_in_schema=False)
async def apps() -> list:
    """Return the Workspace dashboard definition."""
    return json.loads((Path(__file__).parent / "assets/apps.json").read_text())
