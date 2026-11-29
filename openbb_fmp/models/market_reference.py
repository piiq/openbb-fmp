"""Exchange codes and market classification values."""

from typing import Any, Literal
from urllib.parse import urlencode

from openbb_core.provider.abstract.data import Data
from openbb_core.provider.abstract.fetcher import Fetcher
from openbb_core.provider.abstract.query_params import QueryParams
from pydantic import ConfigDict, Field

from openbb_fmp.utils.helpers import get_data_many


class FMPAvailableExchangesQueryParams(QueryParams):
    """List FMP exchange codes."""


class FMPAvailableExchangesData(Data):
    """An exchange and its quote delay."""

    model_config = ConfigDict(extra="ignore")

    exchange: str = Field(description="FMP exchange code.")
    name: str = Field(description="Exchange name.")
    country_name: str | None = Field(default=None, description="Country name.")
    country_code: str | None = Field(
        default=None, description="Two-letter country code."
    )
    symbol_suffix: str | None = Field(
        default=None, description="Exchange suffix used in FMP tickers."
    )
    delay: str | None = Field(
        default=None,
        description="Provider-reported quote delay; not an account entitlement guarantee.",
    )


class FMPAvailableExchangesFetcher(
    Fetcher[FMPAvailableExchangesQueryParams, list[FMPAvailableExchangesData]]
):
    """Get the exchange directory."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPAvailableExchangesQueryParams:
        return FMPAvailableExchangesQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPAvailableExchangesQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        params = urlencode({"apikey": (credentials or {}).get("fmp_api_key", "")})
        return await get_data_many(
            f"https://financialmodelingprep.com/stable/available-exchanges?{params}",
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPAvailableExchangesQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPAvailableExchangesData]:
        return [
            FMPAvailableExchangesData.model_validate(row)
            for row in sorted(data, key=lambda row: row["exchange"])
        ]


class FMPMarketCategoriesQueryParams(QueryParams):
    """Get valid values for company and market filters."""

    category: Literal["sector", "industry", "country"] = Field(
        default="sector",
        description="List sector names, industry names, or two-letter country codes.",
    )


class FMPMarketCategoriesData(Data):
    """A value accepted by FMP classification filters."""

    model_config = ConfigDict(extra="ignore")

    value: str = Field(
        description="Sector or industry name, or two-letter country code."
    )


class FMPMarketCategoriesFetcher(
    Fetcher[FMPMarketCategoriesQueryParams, list[FMPMarketCategoriesData]]
):
    """Get market classification values."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPMarketCategoriesQueryParams:
        return FMPMarketCategoriesQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPMarketCategoriesQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        resource = {
            "sector": "sectors",
            "industry": "industries",
            "country": "countries",
        }[query.category]
        params = urlencode({"apikey": (credentials or {}).get("fmp_api_key", "")})
        return await get_data_many(
            f"https://financialmodelingprep.com/stable/available-{resource}?{params}",
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPMarketCategoriesQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPMarketCategoriesData]:
        return [
            FMPMarketCategoriesData(value=value)
            for value in sorted({row[query.category] for row in data})
        ]
