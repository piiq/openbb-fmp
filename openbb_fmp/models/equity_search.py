"""Find securities by name, ticker, or regulatory identifier."""

from typing import Any, Literal, Self
from urllib.parse import urlencode

from openbb_core.provider.abstract.fetcher import Fetcher
from openbb_core.provider.standard_models.equity_search import (
    EquitySearchData,
    EquitySearchQueryParams,
)
from pydantic import AliasChoices, ConfigDict, Field, field_validator, model_validator

from openbb_fmp.utils.helpers import get_data_many
from openbb_fmp.utils.parameters import parameter_options


class FMPEquitySearchQueryParams(EquitySearchQueryParams):
    """Search text, an exact identifier, or the exchange listings for one ticker."""

    __json_schema_extra__ = {"exchange": parameter_options("exchanges")}

    # Custom standard-field descriptions hide other providers' widget inputs in Core 2.
    query: str = Field(
        min_length=1,
        description=EquitySearchQueryParams.model_fields["query"].description,
    )
    identifier_type: Literal["cik", "cusip", "isin"] | None = Field(
        default=None,
        description="Match an exact identifier instead of text. Ignores is_symbol.",
    )
    cross_listings: bool = Field(
        default=False,
        description="Find exchange listings for the exact ticker in query. Ignores is_symbol. Identifier and exchange filters are unavailable for this lookup.",
    )
    exchange: str | None = Field(
        default=None,
        description="Filter text searches by an FMP exchange code, such as NASDAQ.",
    )
    limit: int = Field(
        default=20, ge=1, le=1000, description="Maximum matches to return."
    )

    @field_validator("query")
    @classmethod
    def nonempty_query(cls, value: str) -> str:
        """Reject blank searches before requesting FMP."""
        value = value.strip()
        if not value:
            raise ValueError("Enter a company name, ticker, or identifier.")
        return value

    @model_validator(mode="after")
    def validate_search_mode(self) -> Self:
        """Require compatible filters for the selected lookup."""
        if self.cross_listings:
            if self.identifier_type or self.exchange:
                raise ValueError(
                    "Cross-listing lookup requires a ticker query. Clear identifier_type and exchange."
                )
            if "," in self.query or any(char.isspace() for char in self.query):
                raise ValueError(
                    "Cross-listing lookup requires one ticker, such as AAPL."
                )
        if self.identifier_type and self.exchange:
            raise ValueError(
                "Exchange filtering requires a ticker or name search. "
                "Clear exchange for an identifier lookup."
            )
        return self


class FMPEquitySearchData(EquitySearchData):
    """A security match with its trading venue and identifiers."""

    model_config = ConfigDict(extra="ignore")

    name: str | None = Field(
        default=None,
        validation_alias=AliasChoices("name", "companyName"),
        description="Company or security name.",
    )
    exchange: str | None = Field(default=None, description="FMP exchange code.")
    exchange_name: str | None = Field(
        default=None,
        validation_alias="exchangeFullName",
        description="Full exchange name.",
    )
    currency: str | None = Field(default=None, description="Trading currency.")
    cik: str | None = Field(
        default=None, description="SEC Central Index Key, including leading zeroes."
    )
    cusip: str | None = Field(default=None, description="CUSIP security identifier.")
    isin: str | None = Field(
        default=None, description="International Securities Identification Number."
    )
    market_cap: int | float | None = Field(
        default=None, description="Market capitalization in the listing's currency."
    )

    price: float | None = Field(
        default=None, description="Last reported listing price in its trading currency."
    )
    is_actively_trading: bool | None = Field(
        default=None, description="Whether the exchange listing is actively traded."
    )


class FMPEquitySearchFetcher(
    Fetcher[FMPEquitySearchQueryParams, list[FMPEquitySearchData]]
):
    """Search FMP's security directory."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPEquitySearchQueryParams:
        return FMPEquitySearchQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPEquitySearchQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        if query.cross_listings:
            from openbb_fmp.models.exchange_variants import FMPExchangeVariantsFetcher

            variant_query = FMPExchangeVariantsFetcher.transform_query(
                {"symbol": query.query}
            )
            raw = await FMPExchangeVariantsFetcher.aextract_data(
                variant_query, credentials, **kwargs
            )
            listings = FMPExchangeVariantsFetcher.transform_data(variant_query, raw)
            return [listing.model_dump() for listing in listings]
        kind = query.identifier_type or ("symbol" if query.is_symbol else "name")
        params: dict[str, Any] = {
            kind if query.identifier_type else "query": query.query
        }
        if not query.identifier_type:
            params["limit"] = query.limit
            if query.exchange:
                params["exchange"] = query.exchange.upper()
        params["apikey"] = (credentials or {}).get("fmp_api_key", "")
        return await get_data_many(
            f"https://financialmodelingprep.com/stable/search-{kind}?{urlencode(params)}",
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPEquitySearchQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPEquitySearchData]:
        return [FMPEquitySearchData.model_validate(row) for row in data[: query.limit]]
