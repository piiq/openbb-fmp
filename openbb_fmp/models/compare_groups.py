"""Sector and industry comparisons through OpenBB's standard groups command."""

from datetime import date as dateType
from typing import Any, Literal, Self, cast

from openbb_core.provider.abstract.fetcher import Fetcher
from openbb_core.provider.standard_models.compare_groups import (
    CompareGroupsData,
    CompareGroupsQueryParams,
)
from pydantic import ConfigDict, Field, model_validator

from openbb_fmp.models.market_context import (
    FMPIndustryPeFetcher,
    FMPIndustryPerformanceFetcher,
    FMPSectorPeFetcher,
    FMPSectorPerformanceFetcher,
    _MarketContextQuery,
)
from openbb_fmp.utils.parameters import parameter_options


class FMPCompareGroupsQueryParams(_MarketContextQuery, CompareGroupsQueryParams):
    """Select a classification, metric, exchange, and observation dates."""

    __json_schema_extra__ = {
        "exchange": parameter_options("exchanges"),
        "sector": parameter_options("sectors"),
        "industry": parameter_options("industries"),
    }

    group: Literal["sector", "industry"] = Field(
        default="sector", description="Company classification to compare."
    )
    metric: Literal["performance", "pe"] = Field(
        default="performance",
        description="Daily price performance or price-to-earnings multiples.",
    )
    sector: str | None = Field(
        default=None,
        description="Sector filter for group=sector, such as Technology. Required for history.",
    )
    industry: str | None = Field(
        default=None,
        description="Industry filter for group=industry, such as Biotechnology. Required for history.",
    )

    @model_validator(mode="after")
    def validate_group_filter(self) -> Self:
        """Reject filters that belong to the other classification."""
        other = "industry" if self.group == "sector" else "sector"
        if getattr(self, other) is not None:
            raise ValueError(f"Clear {other} or select group='{other}'.")
        return self


class FMPCompareGroupsData(CompareGroupsData):
    """An exchange-level classification observation."""

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "x-widget_config": {"$.runButton": True, "$.refetchInterval": False}
        },
    )

    date: dateType = Field(description="Trading date.")
    exchange: str = Field(description="FMP exchange code.")
    group: Literal["sector", "industry"] = Field(description="Company classification.")
    name: str = Field(description="Sector or industry name.")
    pe_ratio: float | None = Field(
        default=None, title="P/E", description="Price-to-earnings ratio, in multiples."
    )
    change_percent: float | None = Field(
        default=None,
        title="Daily change",
        description="Average daily price change as a fraction: 0.01 represents 1%.",
        json_schema_extra={"x-unit_measurement": "percent", "x-frontend_multiply": 100},
    )


_CONTEXT_FETCHERS: dict[tuple[str, str], Any] = {
    ("sector", "performance"): FMPSectorPerformanceFetcher,
    ("industry", "performance"): FMPIndustryPerformanceFetcher,
    ("sector", "pe"): FMPSectorPeFetcher,
    ("industry", "pe"): FMPIndustryPeFetcher,
}


def _context_query(query: FMPCompareGroupsQueryParams) -> Any:
    fetcher = _CONTEXT_FETCHERS[query.group, query.metric]
    other = "industry" if query.group == "sector" else "sector"
    return fetcher.transform_query(query.model_dump(exclude={"group", "metric", other}))


class FMPCompareGroupsFetcher(
    Fetcher[FMPCompareGroupsQueryParams, list[FMPCompareGroupsData]]
):
    """Compare sector or industry daily returns and P/E multiples by exchange."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPCompareGroupsQueryParams:
        return FMPCompareGroupsQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPCompareGroupsQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        fetcher = _CONTEXT_FETCHERS[query.group, query.metric]
        return cast(
            list[dict],
            await fetcher.aextract_data(_context_query(query), credentials, **kwargs),
        )

    @staticmethod
    def transform_data(
        query: FMPCompareGroupsQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPCompareGroupsData]:
        fetcher = _CONTEXT_FETCHERS[query.group, query.metric]
        rows = fetcher.transform_data(_context_query(query), data, **kwargs)
        return [
            FMPCompareGroupsData.model_validate(
                {
                    **row.model_dump(),
                    "group": query.group,
                    "name": getattr(row, query.group),
                }
            )
            for row in rows
        ]
