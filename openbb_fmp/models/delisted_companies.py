"""Companies delisted from exchanges."""

from datetime import date as dateType
from typing import Any
from urllib.parse import urlencode

from openbb_core.provider.abstract.data import Data
from openbb_core.provider.abstract.fetcher import Fetcher
from openbb_core.provider.abstract.query_params import QueryParams
from pydantic import ConfigDict, Field

from openbb_fmp.utils.helpers import get_data_many


class FMPDelistedCompaniesQueryParams(QueryParams):
    """Get one page of delisted companies."""

    page: int = Field(default=0, ge=0, description="Zero-based FMP page number.")
    limit: int = Field(
        default=100, ge=1, le=1000, description="Maximum companies per page."
    )


class FMPDelistedCompaniesData(Data):
    """A delisted company and its listing dates."""

    model_config = ConfigDict(extra="ignore")

    symbol: str = Field(description="Delisted ticker.")
    name: str | None = Field(
        default=None, validation_alias="companyName", description="Company name."
    )
    exchange: str | None = Field(default=None, description="FMP exchange code.")
    ipo_date: dateType | None = Field(
        default=None, description="Initial public offering date."
    )
    delisted_date: dateType = Field(
        description="Delisting date reported by FMP, including scheduled dates."
    )


class FMPDelistedCompaniesFetcher(
    Fetcher[FMPDelistedCompaniesQueryParams, list[FMPDelistedCompaniesData]]
):
    """Get delisted company records."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPDelistedCompaniesQueryParams:
        return FMPDelistedCompaniesQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPDelistedCompaniesQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        params = urlencode(
            {
                "page": query.page,
                "limit": query.limit,
                "apikey": (credentials or {}).get("fmp_api_key", ""),
            }
        )
        return await get_data_many(
            f"https://financialmodelingprep.com/stable/delisted-companies?{params}",
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPDelistedCompaniesQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPDelistedCompaniesData]:
        return [
            FMPDelistedCompaniesData.model_validate(row) for row in data[: query.limit]
        ]
