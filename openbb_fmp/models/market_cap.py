"""Latest market capitalizations for a list of securities."""

from datetime import date as dateType
from typing import Any
from urllib.parse import urlencode

from openbb_core.provider.abstract.data import Data
from openbb_core.provider.abstract.fetcher import Fetcher
from openbb_core.provider.abstract.query_params import QueryParams
from pydantic import ConfigDict, Field, field_validator

from openbb_fmp.utils.helpers import get_data_many


class FMPMarketCapQueryParams(QueryParams):
    """Get market capitalizations in one batch."""

    __json_schema_extra__ = {"symbol": {"multiple_items_allowed": True}}

    symbol: str = Field(min_length=1, description="Comma-separated company tickers.")

    @field_validator("symbol")
    @classmethod
    def normalize_symbols(cls, value: str) -> str:
        """Strip whitespace and duplicate tickers."""
        symbols = list(
            dict.fromkeys(
                part.strip().upper() for part in value.split(",") if part.strip()
            )
        )
        if not symbols:
            raise ValueError("Enter at least one ticker symbol.")
        return ",".join(symbols)


class FMPMarketCapData(Data):
    """A listing's market capitalization."""

    model_config = ConfigDict(extra="ignore")

    symbol: str = Field(description="Company ticker.")
    date: dateType = Field(description="Market capitalization date.")
    market_cap: int | float = Field(
        description="Market capitalization in the listing's trading currency; not converted to a common currency."
    )


class FMPMarketCapFetcher(Fetcher[FMPMarketCapQueryParams, list[FMPMarketCapData]]):
    """Get latest company market capitalizations."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPMarketCapQueryParams:
        return FMPMarketCapQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPMarketCapQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        params = urlencode(
            {
                "symbols": query.symbol,
                "apikey": (credentials or {}).get("fmp_api_key", ""),
            }
        )
        return await get_data_many(
            f"https://financialmodelingprep.com/stable/market-capitalization-batch?{params}",
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPMarketCapQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPMarketCapData]:
        return [FMPMarketCapData.model_validate(row) for row in data]
