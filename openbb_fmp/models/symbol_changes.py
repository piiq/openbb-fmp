"""Ticker changes reported by FMP."""

from datetime import date as dateType
from typing import Any
from urllib.parse import urlencode

from openbb_core.provider.abstract.data import Data
from openbb_core.provider.abstract.fetcher import Fetcher
from openbb_core.provider.abstract.query_params import QueryParams
from pydantic import ConfigDict, Field

from openbb_fmp.utils.helpers import get_data_many


class FMPSymbolChangesQueryParams(QueryParams):
    """Get recent ticker changes."""

    limit: int = Field(
        default=100, ge=1, le=1000, description="Maximum recent changes to return."
    )


class FMPSymbolChangesData(Data):
    """A company's previous and replacement ticker."""

    model_config = ConfigDict(extra="ignore")

    date: dateType = Field(description="Effective date reported by FMP.")
    name: str | None = Field(
        default=None, validation_alias="companyName", description="Company name."
    )
    old_symbol: str = Field(description="Previous ticker.")
    new_symbol: str = Field(description="Replacement ticker.")


class FMPSymbolChangesFetcher(
    Fetcher[FMPSymbolChangesQueryParams, list[FMPSymbolChangesData]]
):
    """Get ticker changes."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPSymbolChangesQueryParams:
        return FMPSymbolChangesQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPSymbolChangesQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        params = urlencode(
            {"limit": query.limit, "apikey": (credentials or {}).get("fmp_api_key", "")}
        )
        return await get_data_many(
            f"https://financialmodelingprep.com/stable/symbol-change?{params}", **kwargs
        )

    @staticmethod
    def transform_data(
        query: FMPSymbolChangesQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPSymbolChangesData]:
        return [FMPSymbolChangesData.model_validate(row) for row in data[: query.limit]]
