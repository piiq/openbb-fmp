"""Company-issued debt notes."""

from typing import Any
from urllib.parse import urlencode

from openbb_core.provider.abstract.data import Data
from openbb_core.provider.abstract.fetcher import Fetcher
from pydantic import ConfigDict, Field

from openbb_fmp.utils.helpers import get_data_many
from openbb_fmp.utils.query_params import SingleSymbolQueryParams


class FMPCompanyNotesQueryParams(SingleSymbolQueryParams):
    """Get debt securities issued by a company."""


class FMPCompanyNotesData(Data):
    """A listed company note."""

    model_config = ConfigDict(extra="ignore")

    symbol: str = Field(description="Issuer ticker.")
    cik: str | None = Field(default=None, description="Issuer SEC Central Index Key.")
    title: str = Field(
        description="Note description, including coupon and maturity when supplied."
    )
    exchange: str | None = Field(
        default=None, description="Exchange where the note is listed."
    )


class FMPCompanyNotesFetcher(
    Fetcher[FMPCompanyNotesQueryParams, list[FMPCompanyNotesData]]
):
    """Get a company's listed debt notes."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPCompanyNotesQueryParams:
        return FMPCompanyNotesQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPCompanyNotesQueryParams,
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
            f"https://financialmodelingprep.com/stable/company-notes?{params}", **kwargs
        )

    @staticmethod
    def transform_data(
        query: FMPCompanyNotesQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPCompanyNotesData]:
        return [FMPCompanyNotesData.model_validate(row) for row in data]
