"""FMP moving averages, momentum and volatility indicators.

Source: https://site.financialmodelingprep.com/developer/docs#technical-indicators
"""

from datetime import date as dateType
from datetime import datetime, timedelta
from typing import Any, Literal, Self
from urllib.parse import urlencode

from openbb_core.provider.abstract.data import Data
from openbb_core.provider.abstract.fetcher import Fetcher
from pydantic import Field, model_validator

from openbb_fmp.utils.helpers import get_data_many, get_interval
from openbb_fmp.utils.query_params import SingleSymbolQueryParams

Indicator = Literal[
    "sma", "ema", "wma", "dema", "tema", "rsi", "standarddeviation", "williams", "adx"
]


class FMPTechnicalIndicatorQueryParams(SingleSymbolQueryParams):
    """Select an indicator and the price bars used to calculate it."""

    indicator: Indicator = Field(
        default="rsi",
        description="Moving average (SMA, EMA, WMA, DEMA, TEMA), RSI, standard deviation, Williams %R, or ADX.",
    )
    period_length: int = Field(
        default=14,
        ge=1,
        description="Number of price bars in the indicator calculation.",
    )
    interval: Literal["1m", "5m", "15m", "30m", "1h", "4h", "1d"] = Field(
        default="1d", description="Duration of each price bar."
    )
    start_date: dateType | None = Field(
        default=None,
        description="First date to return. Defaults to 30 days before end_date.",
    )
    end_date: dateType | None = Field(
        default=None, description="Last date to return. Defaults to today."
    )

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        end = self.end_date or dateType.today()
        start = self.start_date or end - timedelta(days=30)
        if start > end:
            raise ValueError("start_date must be on or before end_date.")
        return self


class FMPTechnicalIndicatorData(Data):
    """An indicator value and its source price bar."""

    symbol: str = Field(description="Ticker symbol.")
    date: datetime = Field(description="Price bar timestamp as supplied by FMP.")
    indicator: Indicator = Field(description="Indicator identifier.")
    value: float | None = Field(
        default=None,
        title="Indicator value",
        description="Price units for averages and standard deviation; RSI/ADX use 0–100, Williams %R uses -100–0.",
    )
    unit: Literal["price", "index"] = Field(
        description="Price units or an oscillator index; index values are not fractional returns."
    )
    open: float = Field(description="Opening price of the source bar.")
    high: float = Field(description="Highest price of the source bar.")
    low: float = Field(description="Lowest price of the source bar.")
    close: float = Field(description="Closing price of the source bar.")
    volume: int | None = Field(default=None, description="Volume of the source bar.")


class FMPTechnicalIndicatorFetcher(
    Fetcher[FMPTechnicalIndicatorQueryParams, list[FMPTechnicalIndicatorData]]
):
    """Calculate one FMP indicator over daily or intraday price bars."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPTechnicalIndicatorQueryParams:
        return FMPTechnicalIndicatorQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPTechnicalIndicatorQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        end = query.end_date or dateType.today()
        params = {
            "symbol": query.symbol,
            "periodLength": query.period_length,
            "timeframe": get_interval(query.interval),
            "from": query.start_date or end - timedelta(days=30),
            "to": end,
            "apikey": (credentials or {}).get("fmp_api_key", ""),
        }
        return await get_data_many(
            "https://financialmodelingprep.com/stable/technical-indicators/"
            f"{query.indicator}?{urlencode(params)}",
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPTechnicalIndicatorQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPTechnicalIndicatorData]:
        field = (
            "standardDeviation"
            if query.indicator == "standarddeviation"
            else query.indicator
        )
        unit = "index" if query.indicator in {"rsi", "williams", "adx"} else "price"
        return [
            FMPTechnicalIndicatorData.model_validate(
                {
                    **{key: value for key, value in row.items() if key != field},
                    "symbol": query.symbol,
                    "indicator": query.indicator,
                    "value": row[field],
                    "unit": unit,
                }
            )
            for row in sorted(data, key=lambda row: row["date"])
        ]
