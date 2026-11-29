"""FMP reference values for Workspace parameters and MCP tools.

Workspace groups parameters by options endpoint, so incompatible value formats
use separate routes.
"""

import asyncio
from collections import OrderedDict
from functools import lru_cache
from time import monotonic
from typing import Literal, get_args
from urllib.parse import urlencode

from openbb_core.app.model.command_context import CommandContext
from openbb_core.app.router import Router
from openbb_core.provider.query_executor import QueryExecutor
from openbb_core.provider.utils.errors import EmptyDataError
from pydantic import BaseModel, Field, ValidationError

from openbb_fmp.models.market_reference import (
    FMPAvailableExchangesFetcher,
    FMPAvailableExchangesQueryParams,
    FMPMarketCategoriesFetcher,
    FMPMarketCategoriesQueryParams,
)
from openbb_fmp.utils.definitions import Countries, Exchanges, IndustryChoices, Sectors
from openbb_fmp.utils.helpers import get_data_many
from openbb_fmp.utils.query_params import SingleSymbolQueryParams

router = Router(description="FMP parameter choices.")


class ParameterOption(BaseModel):
    """A Workspace dropdown value."""

    label: str = Field(description="Display label.")
    value: str | int = Field(description="Value accepted by the data command.")


ReferenceResource = Literal[
    "exchange",
    "sector",
    "industry",
    "country",
    "transcript",
    "symbols",
    "crypto_symbols",
    "currency_symbols",
    "index_symbols",
]

_cache: OrderedDict[tuple[str, str, str], tuple[float, list[dict]]] = OrderedDict()
_CACHE_SECONDS = 3600
_CACHE_ENTRIES = 128
_pending: dict[
    tuple[asyncio.AbstractEventLoop, tuple[str, str, str]], asyncio.Task[list[dict]]
] = {}


def _api_key(cc: CommandContext) -> str:
    from openbb_fmp import fmp_provider

    return QueryExecutor.filter_credentials(
        cc.user_settings.credentials.model_dump(), fmp_provider, True
    )["fmp_api_key"]


async def _reference(
    resource: ReferenceResource,
    api_key: str,
    symbol: str = "",
) -> list[dict]:
    """Reuse small reference responses for one hour, separately for each key."""
    key = (resource, api_key, symbol)
    cached = _cache.get(key)
    if cached and cached[0] > monotonic():
        _cache.move_to_end(key)
        return cached[1]

    pending_key = (asyncio.get_running_loop(), key)
    task = _pending.get(pending_key)
    if task is None:
        task = asyncio.create_task(_fetch_reference(resource, api_key, symbol))
        _pending[pending_key] = task

        def completed(done: asyncio.Task) -> None:
            _pending.pop(pending_key, None)
            if not done.cancelled():
                done.exception()

        task.add_done_callback(completed)
    return await asyncio.shield(task)


async def _fetch_reference(
    resource: ReferenceResource,
    api_key: str,
    symbol: str,
) -> list[dict]:
    key = (resource, api_key, symbol)
    credentials = {"fmp_api_key": api_key}
    if resource == "exchange":
        rows = await FMPAvailableExchangesFetcher.aextract_data(
            FMPAvailableExchangesQueryParams(), credentials
        )
    elif resource == "transcript":
        params = urlencode({"symbol": symbol, "apikey": api_key})
        rows = await get_data_many(
            f"https://financialmodelingprep.com/stable/earning-call-transcript-dates?{params}"
        )
    elif resource == "symbols":
        from openbb_fmp.models.equity_search import FMPEquitySearchFetcher

        async def search(is_symbol: bool) -> list[dict]:
            query = FMPEquitySearchFetcher.transform_query(
                {"query": symbol, "is_symbol": is_symbol, "limit": 20}
            )
            try:
                return await FMPEquitySearchFetcher.aextract_data(query, credentials)
            except EmptyDataError:
                return []

        matches = await asyncio.gather(search(True), search(False))
        rows = [row for result in matches for row in result]
    elif resource == "crypto_symbols":
        from openbb_fmp.models.crypto_search import FMPCryptoSearchFetcher

        rows = await FMPCryptoSearchFetcher.aextract_data(
            FMPCryptoSearchFetcher.transform_query({}), credentials
        )
    elif resource == "currency_symbols":
        from openbb_fmp.models.currency_pairs import FMPCurrencyPairsFetcher

        rows = await FMPCurrencyPairsFetcher.aextract_data(
            FMPCurrencyPairsFetcher.transform_query({}), credentials
        )
    elif resource == "index_symbols":
        from openbb_fmp.models.available_indices import FMPAvailableIndicesFetcher

        rows = await FMPAvailableIndicesFetcher.aextract_data(
            FMPAvailableIndicesFetcher.transform_query({}), credentials
        )
    else:
        query = FMPMarketCategoriesQueryParams(category=resource)
        rows = await FMPMarketCategoriesFetcher.aextract_data(query, credentials)

    _cache[key] = (monotonic() + _CACHE_SECONDS, rows)
    _cache.move_to_end(key)
    if len(_cache) > _CACHE_ENTRIES:
        _cache.popitem(last=False)
    return rows


async def _symbol_options(
    cc: CommandContext,
    query: str,
    resource: Literal["symbols", "crypto_symbols", "currency_symbols", "index_symbols"],
) -> list[ParameterOption]:
    """Search tickers and names without returning the complete instrument list."""
    query = query.strip().casefold()
    if len(query) < 2:
        return []
    rows = await _reference(
        resource, _api_key(cc), query if resource == "symbols" else ""
    )
    matches: dict[str, ParameterOption] = {}
    for row in rows:
        symbol = row["symbol"]
        name = (
            row.get("name")
            or row.get("companyName")
            or " / ".join(
                value for value in (row.get("fromName"), row.get("toName")) if value
            )
        )
        if query not in symbol.casefold() and query not in name.casefold():
            continue
        exchange = row.get("exchangeShortName") or row.get("exchange")
        label = f"{symbol} — {name}" if name else symbol
        if exchange:
            label = f"{label} · {exchange}"
        matches.setdefault(symbol, ParameterOption(label=label, value=symbol))
    return sorted(
        matches.values(),
        key=lambda option: (
            str(option.value).casefold() != query,
            not str(option.value).casefold().startswith(query),
            str(option.value).casefold(),
        ),
    )[:20]


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def symbols(cc: CommandContext, query: str = "") -> list[ParameterOption]:
    """Search equity and ETF tickers or company names; enter at least two characters."""
    return await _symbol_options(cc, query, "symbols")


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def crypto_symbols(cc: CommandContext, query: str = "") -> list[ParameterOption]:
    """Search cryptocurrency tickers or names; enter at least two characters."""
    return await _symbol_options(cc, query, "crypto_symbols")


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def currency_symbols(
    cc: CommandContext, query: str = ""
) -> list[ParameterOption]:
    """Search currency pairs or currency names; enter at least two characters."""
    return await _symbol_options(cc, query, "currency_symbols")


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def index_symbols(cc: CommandContext, query: str = "") -> list[ParameterOption]:
    """Search index tickers or names; enter at least two characters."""
    return await _symbol_options(cc, query, "index_symbols")


@lru_cache(maxsize=128)
def _screener_exchange(code: str) -> bool:
    """Check exchange codes against the screener's exchange parser."""
    from openbb_fmp.models.equity_screener import FMPEquityScreenerQueryParams

    try:
        FMPEquityScreenerQueryParams(exchange=code)
    except ValidationError:
        return False
    return True


async def _exchange_options(
    cc: CommandContext,
    scope: Literal["search", "screener", "etf"] = "search",
) -> list[ParameterOption]:
    """List FMP exchange codes accepted by the selected command family."""
    rows = await _reference("exchange", _api_key(cc))
    allowed = set(Exchanges.__args__) if scope == "screener" else None
    if scope == "etf":
        from openbb_fmp.models.etf_search import FMPEtfSearchQueryParams

        allowed = set(
            get_args(
                get_args(FMPEtfSearchQueryParams.model_fields["exchange"].annotation)[0]
            )
        )
    return [
        ParameterOption(
            label=f"{row['name']} ({row['exchange']})",
            value=row["exchange"].lower() if scope == "etf" else row["exchange"],
        )
        for row in sorted(rows, key=lambda row: row["name"])
        if allowed is None or row["exchange"].lower() in allowed
        if scope != "screener" or _screener_exchange(row["exchange"])
    ]


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def exchanges(cc: CommandContext) -> list[ParameterOption]:
    """List FMP exchange codes for search and market comparisons."""
    return await _exchange_options(cc, "search")


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def screener_exchanges(cc: CommandContext) -> list[ParameterOption]:
    """List exchange codes accepted by the equity screener."""
    return await _exchange_options(cc, "screener")


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def etf_exchanges(cc: CommandContext) -> list[ParameterOption]:
    """List exchange identifiers accepted by ETF search."""
    return await _exchange_options(cc, "etf")


async def _sector_options(
    cc: CommandContext, scope: Literal["market", "screener"] = "market"
) -> list[ParameterOption]:
    """List sector names or screener sector identifiers."""
    rows = await _reference("sector", _api_key(cc))
    return [
        ParameterOption(
            label=row["sector"],
            value=row["sector"].lower().replace(" ", "_")
            if scope == "screener"
            else row["sector"],
        )
        for row in sorted(rows, key=lambda row: row["sector"])
        if scope != "screener"
        or row["sector"].lower().replace(" ", "_") in Sectors.__args__
    ]


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def sectors(cc: CommandContext) -> list[ParameterOption]:
    """List sector names for market comparisons."""
    return await _sector_options(cc, "market")


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def screener_sectors(cc: CommandContext) -> list[ParameterOption]:
    """List sector identifiers accepted by the equity screener."""
    return await _sector_options(cc, "screener")


async def _industry_options(
    cc: CommandContext, scope: Literal["market", "screener"] = "market"
) -> list[ParameterOption]:
    """List industry names or screener industry identifiers."""
    rows = await _reference("industry", _api_key(cc))
    identifiers = {item["label"]: item["value"] for item in IndustryChoices}
    return [
        ParameterOption(
            label=value, value=identifiers[value] if scope == "screener" else value
        )
        for value in sorted({row["industry"] for row in rows})
        if scope != "screener" or value in identifiers
    ]


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def industries(cc: CommandContext) -> list[ParameterOption]:
    """List industry names for market comparisons."""
    return await _industry_options(cc, "market")


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def screener_industries(cc: CommandContext) -> list[ParameterOption]:
    """List industry identifiers accepted by the equity screener."""
    return await _industry_options(cc, "screener")


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def countries(cc: CommandContext) -> list[ParameterOption]:
    """List country codes accepted by FMP screeners."""
    rows = await _reference("country", _api_key(cc))
    return [
        ParameterOption(label=value, value=value)
        for value in sorted({row["country"] for row in rows})
        if value.lower() in Countries.__args__
    ]


async def _transcript_periods(cc: CommandContext, symbol: str) -> list[dict]:
    query = SingleSymbolQueryParams(symbol=symbol)
    return await _reference("transcript", _api_key(cc), query.symbol)


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def transcript_years(cc: CommandContext, symbol: str) -> list[ParameterOption]:
    """List available transcript fiscal years for one company."""
    rows = await _transcript_periods(cc, symbol)
    return [
        ParameterOption(label=str(year), value=year)
        for year in sorted({int(row["fiscalYear"]) for row in rows}, reverse=True)
    ]


@router.command(widget_config={"exclude": True}, mcp_config={"expose": True})
async def transcript_quarters(
    cc: CommandContext, symbol: str, year: int | None = None
) -> list[ParameterOption]:
    """List available transcript quarters for a company's selected fiscal year."""
    rows = await _transcript_periods(cc, symbol)
    selected_year = (
        year if year is not None else max(int(row["fiscalYear"]) for row in rows)
    )
    return [
        ParameterOption(label=f"Q{quarter}", value=quarter)
        for quarter in sorted(
            {
                int(row["quarter"])
                for row in rows
                if int(row["fiscalYear"]) == selected_year
            },
            reverse=True,
        )
    ]
