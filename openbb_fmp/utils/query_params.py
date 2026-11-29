"""Shared FMP query parameters."""

from openbb_core.provider.abstract.query_params import QueryParams
from pydantic import Field, field_validator


class SingleSymbolQueryParams(QueryParams):
    """Identify one company."""

    symbol: str = Field(description="Company ticker symbol, such as AAPL.")

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        """Require one nonempty ticker."""
        value = value.strip().upper()
        if not value or "," in value:
            raise ValueError("Provide one ticker symbol, such as AAPL.")
        return value
