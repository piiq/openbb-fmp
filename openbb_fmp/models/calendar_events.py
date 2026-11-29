"""FMP earnings events calendar."""

from datetime import date as dateType
from typing import Any

from openbb_core.provider.abstract.fetcher import Fetcher
from openbb_core.provider.standard_models.calendar_events import (
    CalendarEventsData,
    CalendarEventsQueryParams,
)
from openbb_core.provider.utils.errors import EmptyDataError
from pydantic import Field, model_validator

from openbb_fmp.models.calendar_earnings import (
    FMPCalendarEarningsFetcher,
    FMPCalendarEarningsQueryParams,
)


class FmpCalendarEventsQueryParams(CalendarEventsQueryParams):
    """Earnings events, including estimated reporting dates.

    Source: https://site.financialmodelingprep.com/developer/docs/stable/earnings-calendar
    """

    __alias_dict__ = {"start_date": "from", "end_date": "to"}

    @model_validator(mode="after")
    def _validate_date_range(self):
        """Reject reversed date ranges before requesting data."""
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date must be on or before end_date.")
        return self


class FmpCalendarEventsData(CalendarEventsData):
    """Earnings event dates and reported or estimated financial results."""

    __alias_dict__ = {
        "eps_actual": "epsActual",
        "eps_consensus": "epsEstimated",
        "revenue_actual": "revenueActual",
        "revenue_consensus": "revenueEstimated",
        "last_updated": "lastUpdated",
    }

    eps_actual: float | None = Field(
        default=None, description="The actual earnings per share announced."
    )
    eps_consensus: float | None = Field(
        default=None, description="The estimated earnings per share."
    )
    revenue_actual: float | None = Field(
        default=None, description="The actual reported revenue."
    )
    revenue_consensus: float | None = Field(
        default=None, description="The estimated revenue."
    )
    last_updated: dateType | None = Field(
        default=None, description="The date the earnings data was last updated."
    )


class FMPCalendarEventsFetcher(
    Fetcher[FmpCalendarEventsQueryParams, list[FmpCalendarEventsData]]
):
    """Fetch earnings events with estimated or announced reporting dates."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FmpCalendarEventsQueryParams:
        """Apply the earnings calendar's default date range."""
        query = FmpCalendarEventsQueryParams(**params)
        earnings_query = FMPCalendarEarningsFetcher.transform_query(
            {"start_date": query.start_date, "end_date": query.end_date}
        )
        return FmpCalendarEventsQueryParams(
            start_date=earnings_query.start_date, end_date=earnings_query.end_date
        )

    @staticmethod
    async def aextract_data(
        query: FmpCalendarEventsQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        """Use the stable earnings calendar and its date-range chunking."""
        earnings_query = FMPCalendarEarningsQueryParams(
            start_date=query.start_date, end_date=query.end_date
        )
        data = await FMPCalendarEarningsFetcher.aextract_data(
            earnings_query, credentials, **kwargs
        )
        if not data:
            raise EmptyDataError()
        return sorted(data, key=lambda item: item["date"])

    @staticmethod
    def transform_data(
        query: FmpCalendarEventsQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FmpCalendarEventsData]:
        """Normalize the stable earnings event fields."""
        return [FmpCalendarEventsData.model_validate(item) for item in data]
