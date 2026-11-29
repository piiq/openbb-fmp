"""Cross-listed securities."""

from typing import Any
from urllib.parse import urlencode

from openbb_core.provider.abstract.fetcher import Fetcher
from pydantic import AliasChoices, Field

from openbb_fmp.models.equity_search import FMPEquitySearchData
from openbb_fmp.utils.helpers import get_data_many
from openbb_fmp.utils.query_params import SingleSymbolQueryParams


class FMPExchangeVariantsQueryParams(SingleSymbolQueryParams):
    """Find exchange listings for a security."""


class FMPExchangeVariantsData(FMPEquitySearchData):
    """An exchange listing with its currency and trading status."""

    exchange: str | None = Field(
        default=None,
        validation_alias="exchangeShortName",
        description="FMP exchange code.",
    )
    exchange_name: str | None = Field(
        default=None, validation_alias="exchange", description="Full exchange name."
    )
    market_cap: int | float | None = Field(
        default=None,
        validation_alias=AliasChoices("market_cap", "mktCap"),
        description="Market capitalization in the listing's currency.",
    )
    price: float | None = Field(
        default=None, description="Last reported price in the trading currency."
    )
    is_actively_trading: bool | None = Field(
        default=None, description="Whether the listing is actively traded."
    )
    country: str | None = Field(default=None, description="Company country code.")
    sector: str | None = Field(default=None, description="Company sector.")
    industry: str | None = Field(default=None, description="Company industry.")


class FMPExchangeVariantsFetcher(
    Fetcher[FMPExchangeVariantsQueryParams, list[FMPExchangeVariantsData]]
):
    """Get cross-listings without combining currencies or prices."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPExchangeVariantsQueryParams:
        return FMPExchangeVariantsQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPExchangeVariantsQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        params = urlencode(
            {
                "symbol": query.symbol,
                "apikey": (credentials or {}).get("fmp_api_key", ""),
            }
        )
        return await get_data_many(
            f"https://financialmodelingprep.com/stable/search-exchange-variants?{params}",
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPExchangeVariantsQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPExchangeVariantsData]:
        return [FMPExchangeVariantsData.model_validate(row) for row in data]
