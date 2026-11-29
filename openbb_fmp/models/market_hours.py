"""Exchange trading hours and holiday schedules.

Source: https://site.financialmodelingprep.com/developer/docs#market-hours
"""

from datetime import date as dateType
from typing import Any, Self
from urllib.parse import urlencode

from openbb_core.provider.abstract.data import Data
from openbb_core.provider.abstract.fetcher import Fetcher
from openbb_core.provider.abstract.query_params import QueryParams
from pydantic import Field, field_validator, model_validator

from openbb_fmp.utils.helpers import get_data_many
from openbb_fmp.utils.parameters import parameter_options


class FMPMarketHoursQueryParams(QueryParams):
    """Select one exchange or compare all exchanges."""

    __json_schema_extra__ = {"exchange": parameter_options("exchanges")}

    exchange: str | None = Field(
        default=None,
        description="Exchange code, for example NASDAQ. Omit for all exchanges.",
    )
    timestamp: int | None = Field(
        default=None,
        ge=0,
        description="Unix timestamp in seconds to check. Defaults to the current time.",
    )

    @field_validator("exchange")
    @classmethod
    def normalize_exchange(cls, value: str | None) -> str | None:
        return value.strip().upper() if value else value


class FMPMarketHoursData(Data):
    """Exchange hours in local time, with the UTC offset supplied by FMP."""

    __alias_dict__ = {
        "opening_time": "openingHour",
        "closing_time": "closingHour",
        "additional_opening_time": "openingAdditional",
        "additional_closing_time": "closingAdditional",
        "is_open": "isMarketOpen",
    }

    exchange: str = Field(description="Exchange code.")
    name: str = Field(description="Exchange name.")
    opening_time: str | None = Field(
        default=None,
        description="Opening time with UTC offset, or CLOSED when no session is scheduled.",
    )
    closing_time: str | None = Field(
        default=None,
        description="Closing time with UTC offset, or CLOSED when no session is scheduled.",
    )
    additional_opening_time: str | None = Field(
        default=None,
        description="Opening time of a second session after an intraday break.",
    )
    additional_closing_time: str | None = Field(
        default=None,
        description="Closing time of a second session after an intraday break.",
    )
    timezone: str | None = Field(default=None, description="IANA exchange timezone.")
    is_open: bool = Field(
        description="Whether the market is open at the requested time."
    )


class FMPMarketHoursFetcher(
    Fetcher[FMPMarketHoursQueryParams, list[FMPMarketHoursData]]
):
    """Trading hours and open/closed status for one or all exchanges."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPMarketHoursQueryParams:
        return FMPMarketHoursQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPMarketHoursQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        endpoint = (
            "exchange-market-hours" if query.exchange else "all-exchange-market-hours"
        )
        params = query.model_dump(exclude_none=True)
        params["apikey"] = (credentials or {}).get("fmp_api_key", "")
        return await get_data_many(
            f"https://financialmodelingprep.com/stable/{endpoint}?{urlencode(params)}",
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPMarketHoursQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPMarketHoursData]:
        return [FMPMarketHoursData.model_validate(row) for row in data]


class FMPMarketHolidaysQueryParams(QueryParams):
    """Select the exchange holiday calendar and date range."""

    __json_schema_extra__ = {"exchange": parameter_options("exchanges")}

    exchange: str = Field(default="NASDAQ", description="Exchange code.")
    start_date: dateType | None = Field(
        default=None,
        description="First holiday date. Defaults to January 1 of the current year.",
    )
    end_date: dateType | None = Field(
        default=None,
        description="Last holiday date. Defaults to December 31 of the start year.",
    )

    @field_validator("exchange")
    @classmethod
    def normalize_exchange(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Provide an exchange code, for example NASDAQ.")
        return value

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        start = self.start_date or dateType(dateType.today().year, 1, 1)
        end = self.end_date or dateType(start.year, 12, 31)
        if start > end:
            raise ValueError("start_date must be on or before end_date.")
        return self


class FMPMarketHolidaysData(Data):
    """A full or partial exchange closure."""

    __alias_dict__ = {"opening_time": "adjOpenTime", "closing_time": "adjCloseTime"}

    exchange: str = Field(description="Exchange code.")
    date: dateType = Field(description="Holiday date in the exchange's local timezone.")
    name: str = Field(description="Holiday name.")
    is_closed: bool | None = Field(
        default=None, description="Whether the exchange is closed for the whole day."
    )
    opening_time: str | None = Field(
        default=None, description="Adjusted opening time for a partial trading session."
    )
    closing_time: str | None = Field(
        default=None, description="Adjusted closing time for a partial trading session."
    )

    @model_validator(mode="before")
    @classmethod
    def normalize_closure(cls, value: Any) -> Any:
        if isinstance(value, dict):
            value = value.copy()
            fully_closed = value.pop("isFullyClosed", None)
            if value.get("isClosed") is None and fully_closed is not None:
                value["isClosed"] = fully_closed
        return value


class FMPMarketHolidaysFetcher(
    Fetcher[FMPMarketHolidaysQueryParams, list[FMPMarketHolidaysData]]
):
    """Full-day holidays and shortened trading sessions for one exchange."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPMarketHolidaysQueryParams:
        return FMPMarketHolidaysQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPMarketHolidaysQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        start = query.start_date or dateType(dateType.today().year, 1, 1)
        params = {
            "exchange": query.exchange,
            "from": start,
            "to": query.end_date or dateType(start.year, 12, 31),
            "apikey": (credentials or {}).get("fmp_api_key", ""),
        }
        return await get_data_many(
            "https://financialmodelingprep.com/stable/holidays-by-exchange?"
            f"{urlencode(params)}",
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPMarketHolidaysQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPMarketHolidaysData]:
        return [
            FMPMarketHolidaysData.model_validate(row)
            for row in sorted(data, key=lambda row: row["date"])
        ]
