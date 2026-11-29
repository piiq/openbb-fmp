"""Sector and industry performance and valuation.

Source: https://site.financialmodelingprep.com/developer/docs#market-performance
"""

from datetime import date as dateType
from datetime import timedelta
from typing import Any, Literal, Self
from urllib.parse import urlencode

from openbb_core.provider.abstract.data import Data
from openbb_core.provider.abstract.fetcher import Fetcher
from openbb_core.provider.abstract.query_params import QueryParams
from openbb_core.provider.utils.errors import EmptyDataError
from pydantic import Field, field_validator, model_validator

from openbb_fmp.utils.helpers import get_data_many
from openbb_fmp.utils.parameters import parameter_options


class _MarketContextQuery(QueryParams):
    """Exchange and date selection for sector or industry data."""

    __json_schema_extra__ = {"exchange": parameter_options("exchanges")}

    historical: bool = Field(
        default=False,
        description="Return a daily series for one sector or industry instead of a snapshot.",
    )
    date: dateType | None = Field(
        default=None,
        description="Snapshot trading date. Defaults to the latest weekday. For holidays, choose an earlier trading date.",
    )
    exchange: str | None = Field(
        default=None,
        description="Exchange code, for example NASDAQ. Omit for all exchanges.",
    )
    start_date: dateType | None = Field(
        default=None,
        description="Historical series start date. Defaults to 30 days before end_date.",
    )
    end_date: dateType | None = Field(
        default=None, description="Historical series end date. Defaults to today."
    )

    @field_validator("exchange")
    @classmethod
    def normalize_exchange(cls, value: str | None) -> str | None:
        return value.strip().upper() if value else value

    @model_validator(mode="after")
    def validate_selection(self) -> Self:
        if self.historical:
            if self.date is not None:
                raise ValueError("Use start_date and end_date for historical data.")
            dimension = getattr(self, "sector", None) or getattr(self, "industry", None)
            if not dimension:
                raise ValueError("Historical data requires a sector or industry name.")
            end = self.end_date or dateType.today()
            start = self.start_date or end - timedelta(days=30)
            if start > end:
                raise ValueError("start_date must be on or before end_date.")
        elif self.start_date is not None or self.end_date is not None:
            raise ValueError("Set historical=True to use start_date and end_date.")
        return self


class FMPSectorContextQueryParams(_MarketContextQuery):
    """Select sectors for a snapshot or one sector for history."""

    __json_schema_extra__ = {
        **_MarketContextQuery.__json_schema_extra__,
        "sector": parameter_options("sectors"),
    }

    sector: str | None = Field(
        default=None,
        description="Sector name, for example Technology. Required for historical data.",
    )


class FMPIndustryContextQueryParams(_MarketContextQuery):
    """Select industries for a snapshot or one industry for history."""

    __json_schema_extra__ = {
        **_MarketContextQuery.__json_schema_extra__,
        "industry": parameter_options("industries"),
    }

    industry: str | None = Field(
        default=None,
        description="Industry name, for example Biotechnology. Required for historical data.",
    )


class _ContextData(Data):
    """Daily exchange-level sector or industry observation."""

    date: dateType = Field(description="Trading date.")
    exchange: str = Field(description="Exchange code.")


class _PerformanceData(_ContextData):
    """Average daily price change expressed as a fraction."""

    __alias_dict__ = {"change_percent": "averageChange"}

    change_percent: float | None = Field(
        default=None,
        title="Daily change",
        description="Average daily price change as a fraction: 0.01 represents 1%.",
        json_schema_extra={"x-unit_measurement": "percent", "x-frontend_multiply": 100},
    )

    @field_validator("change_percent", mode="before")
    @classmethod
    def normalize_percent(cls, value: Any) -> float | None:
        return float(value) / 100 if value is not None else None


class FMPSectorPerformanceData(_PerformanceData):
    """Average stock price change for a sector on one exchange."""

    sector: str = Field(description="Sector name.")


class FMPIndustryPerformanceData(_PerformanceData):
    """Average stock price change for an industry on one exchange."""

    industry: str = Field(description="Industry name.")


class _PeData(_ContextData):
    """Price-to-earnings ratio in multiples of earnings."""

    __alias_dict__ = {"pe_ratio": "pe"}

    pe_ratio: float | None = Field(
        default=None, title="P/E", description="Price-to-earnings ratio, in multiples."
    )


class FMPSectorPeData(_PeData):
    """Sector price-to-earnings ratio on one exchange."""

    sector: str = Field(description="Sector name.")


class FMPIndustryPeData(_PeData):
    """Industry price-to-earnings ratio on one exchange."""

    industry: str = Field(description="Industry name.")


def _snapshot_date() -> dateType:
    today = dateType.today()
    return today - timedelta(days=max(today.weekday() - 4, 0))


async def _extract_context(
    query: _MarketContextQuery,
    credentials: dict[str, str] | None,
    dimension: Literal["sector", "industry"],
    metric: Literal["performance", "pe"],
    **kwargs: Any,
) -> list[dict]:
    params: dict[str, Any] = {}
    name = getattr(query, dimension)
    if name:
        params[dimension] = name
    if query.exchange:
        params["exchange"] = query.exchange
    if query.historical:
        endpoint = f"historical-{dimension}-{metric}"
        end = query.end_date or dateType.today()
        params["from"] = query.start_date or end - timedelta(days=30)
        params["to"] = end
    else:
        endpoint = f"{dimension}-{metric}-snapshot"
        params["date"] = query.date or _snapshot_date()
    params["apikey"] = (credentials or {}).get("fmp_api_key", "")
    try:
        return await get_data_many(
            f"https://financialmodelingprep.com/stable/{endpoint}?{urlencode(params)}",
            **kwargs,
        )
    except EmptyDataError as exc:
        if not query.historical:
            raise EmptyDataError(
                f"No FMP {dimension} {metric} data for {params['date']}. "
                "Choose an earlier trading date or check the exchange and classification filters."
            ) from exc
        raise


class FMPSectorPerformanceFetcher(
    Fetcher[FMPSectorContextQueryParams, list[FMPSectorPerformanceData]]
):
    """Sector daily returns, by exchange, as a snapshot or historical series."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPSectorContextQueryParams:
        return FMPSectorContextQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPSectorContextQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        return await _extract_context(
            query, credentials, "sector", "performance", **kwargs
        )

    @staticmethod
    def transform_data(
        query: FMPSectorContextQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPSectorPerformanceData]:
        return [FMPSectorPerformanceData.model_validate(row) for row in data]


class FMPIndustryPerformanceFetcher(
    Fetcher[FMPIndustryContextQueryParams, list[FMPIndustryPerformanceData]]
):
    """Industry daily returns, by exchange, as a snapshot or historical series."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPIndustryContextQueryParams:
        return FMPIndustryContextQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPIndustryContextQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        return await _extract_context(
            query, credentials, "industry", "performance", **kwargs
        )

    @staticmethod
    def transform_data(
        query: FMPIndustryContextQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPIndustryPerformanceData]:
        return [FMPIndustryPerformanceData.model_validate(row) for row in data]


class FMPSectorPeFetcher(Fetcher[FMPSectorContextQueryParams, list[FMPSectorPeData]]):
    """Sector P/E multiples, by exchange, as a snapshot or historical series."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPSectorContextQueryParams:
        return FMPSectorContextQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPSectorContextQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        return await _extract_context(query, credentials, "sector", "pe", **kwargs)

    @staticmethod
    def transform_data(
        query: FMPSectorContextQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPSectorPeData]:
        return [FMPSectorPeData.model_validate(row) for row in data]


class FMPIndustryPeFetcher(
    Fetcher[FMPIndustryContextQueryParams, list[FMPIndustryPeData]]
):
    """Industry P/E multiples, by exchange, as a snapshot or historical series."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPIndustryContextQueryParams:
        return FMPIndustryContextQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPIndustryContextQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        return await _extract_context(query, credentials, "industry", "pe", **kwargs)

    @staticmethod
    def transform_data(
        query: FMPIndustryContextQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPIndustryPeData]:
        return [FMPIndustryPeData.model_validate(row) for row in data]
