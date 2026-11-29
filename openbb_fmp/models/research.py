"""Company ratings, analyst opinions, and valuation data."""

from datetime import date as dateType
from typing import Any, Literal
from urllib.parse import urlencode

from openbb_core.provider.abstract.data import Data
from openbb_core.provider.abstract.fetcher import Fetcher
from pydantic import Field

from openbb_fmp.utils.helpers import get_data_many
from openbb_fmp.utils.query_params import SingleSymbolQueryParams


class ResearchHistoryQueryParams(SingleSymbolQueryParams):
    """Limit company history to the most recent observations."""

    limit: int = Field(
        default=20,
        ge=1,
        le=1000,
        description="Maximum number of recent observations to return.",
    )


async def _fetch_research(
    endpoint: str,
    query: SingleSymbolQueryParams,
    credentials: dict[str, str] | None,
    *,
    exclude: set[str] | None = None,
    **kwargs: Any,
) -> list[dict]:
    """Fetch stable research data and enforce the requested output limit."""
    params = query.model_dump(exclude=exclude or set(), exclude_none=True)
    params["apikey"] = credentials.get("fmp_api_key", "") if credentials else ""
    rows = await get_data_many(
        f"https://financialmodelingprep.com/stable/{endpoint}?{urlencode(params)}",
        **kwargs,
    )
    # Some endpoints, including grades, ignore the upstream limit parameter.
    if isinstance(query, ResearchHistoryQueryParams):
        rows = sorted(rows, key=lambda row: row.get("date", ""), reverse=True)
        return rows[: query.limit]
    return rows


class FMPRatingsQueryParams(ResearchHistoryQueryParams):
    """FMP financial ratings, distinct from analyst buy/sell recommendations."""

    historical: bool = Field(
        default=False,
        description="Return rating history instead of the current snapshot. Limit applies to history.",
    )


class FMPRatingsData(Data):
    """FMP's financial rating and component scores."""

    symbol: str = Field(description="Company ticker symbol.")
    date: dateType | None = Field(
        default=None, description="Rating date; absent from the current snapshot."
    )
    rating: str = Field(description="FMP financial rating, such as B+.")
    overall_score: int | None = Field(
        default=None, description="Overall FMP financial score."
    )
    discounted_cash_flow_score: int | None = Field(
        default=None,
        title="DCF score",
        description="Discounted cash flow component score.",
    )
    return_on_equity_score: int | None = Field(
        default=None, title="ROE score", description="Return on equity component score."
    )
    return_on_assets_score: int | None = Field(
        default=None, title="ROA score", description="Return on assets component score."
    )
    debt_to_equity_score: int | None = Field(
        default=None, description="Debt to equity component score."
    )
    price_to_earnings_score: int | None = Field(
        default=None,
        title="P/E score",
        description="Price to earnings component score.",
    )
    price_to_book_score: int | None = Field(
        default=None, title="P/B score", description="Price to book component score."
    )


class FMPAnalystGradesQueryParams(ResearchHistoryQueryParams):
    """Recent analyst upgrades, downgrades, and maintained recommendations."""


class FMPAnalystGradesData(Data):
    """An individual analyst grading action."""

    symbol: str = Field(description="Company ticker symbol.")
    date: dateType = Field(description="Date of the analyst action.")
    grading_company: str = Field(description="Institution issuing the recommendation.")
    previous_grade: str | None = Field(
        default=None, description="Previous recommendation."
    )
    new_grade: str | None = Field(default=None, description="New recommendation.")
    action: str | None = Field(
        default=None, description="Upgrade, downgrade, or other grading action."
    )


class FMPAnalystGradeHistoryQueryParams(ResearchHistoryQueryParams):
    """Historical analyst recommendation counts."""


class FMPAnalystGradeHistoryData(Data):
    """Analyst recommendation distribution for one date."""

    __alias_dict__ = {
        "strong_buy": "analystRatingsStrongBuy",
        "buy": "analystRatingsBuy",
        "hold": "analystRatingsHold",
        "sell": "analystRatingsSell",
        "strong_sell": "analystRatingsStrongSell",
    }

    symbol: str = Field(description="Company ticker symbol.")
    date: dateType = Field(description="Recommendation observation date.")
    strong_buy: int | None = Field(
        default=None, description="Number of strong-buy recommendations."
    )
    buy: int | None = Field(default=None, description="Number of buy recommendations.")
    hold: int | None = Field(
        default=None, description="Number of hold recommendations."
    )
    sell: int | None = Field(
        default=None, description="Number of sell recommendations."
    )
    strong_sell: int | None = Field(
        default=None, description="Number of strong-sell recommendations."
    )


class FMPAnalystGradeConsensusQueryParams(SingleSymbolQueryParams):
    """Current analyst recommendation distribution and consensus."""


class FMPAnalystGradeConsensusData(Data):
    """Current analyst recommendation counts and consensus label."""

    symbol: str = Field(description="Company ticker symbol.")
    strong_buy: int | None = Field(
        default=None, description="Number of strong-buy recommendations."
    )
    buy: int | None = Field(default=None, description="Number of buy recommendations.")
    hold: int | None = Field(
        default=None, description="Number of hold recommendations."
    )
    sell: int | None = Field(
        default=None, description="Number of sell recommendations."
    )
    strong_sell: int | None = Field(
        default=None, description="Number of strong-sell recommendations."
    )
    consensus: str | None = Field(
        default=None, description="FMP consensus recommendation."
    )


class FMPFinancialScoresQueryParams(SingleSymbolQueryParams):
    """Company financial health scores."""


class FMPFinancialScoresData(Data):
    """Altman and Piotroski scores with their financial inputs."""

    __alias_dict__ = {"currency": "reportedCurrency"}

    symbol: str = Field(description="Company ticker symbol.")
    currency: str | None = Field(
        default=None, description="Currency of monetary financial inputs."
    )
    altman_z_score: float | None = Field(
        default=None,
        title="Altman Z-score",
        description="Altman financial distress score.",
    )
    piotroski_score: int | None = Field(
        default=None, description="Piotroski financial strength score, from 0 to 9."
    )
    working_capital: float | None = Field(
        default=None, description="Working capital in the reported currency."
    )
    total_assets: float | None = Field(
        default=None, description="Total assets in the reported currency."
    )
    retained_earnings: float | None = Field(
        default=None, description="Retained earnings in the reported currency."
    )
    ebit: float | None = Field(
        default=None,
        title="EBIT",
        description="Earnings before interest and taxes in the reported currency.",
    )
    market_cap: float | None = Field(
        default=None, description="Market capitalization in the reported currency."
    )
    total_liabilities: float | None = Field(
        default=None, description="Total liabilities in the reported currency."
    )
    revenue: float | None = Field(
        default=None, description="Revenue in the reported currency."
    )


class FMPEnterpriseValuesQueryParams(ResearchHistoryQueryParams):
    """Enterprise valuation history by fiscal period."""

    period: Literal["annual", "quarter"] = Field(
        default="annual", description="Annual or quarterly observations."
    )


class FMPEnterpriseValuesData(Data):
    """Enterprise value and its equity, debt, and cash components."""

    __alias_dict__ = {
        "price": "stockPrice",
        "shares_outstanding": "numberOfShares",
        "market_cap": "marketCapitalization",
        "cash_and_cash_equivalents": "minusCashAndCashEquivalents",
        "total_debt": "addTotalDebt",
    }

    symbol: str = Field(description="Company ticker symbol.")
    date: dateType = Field(description="Valuation observation date.")
    price: float | None = Field(
        default=None, description="Stock price used in the valuation."
    )
    shares_outstanding: float | None = Field(
        default=None, description="Shares used to calculate market capitalization."
    )
    market_cap: float | None = Field(
        default=None, description="Equity market capitalization."
    )
    cash_and_cash_equivalents: float | None = Field(
        default=None, description="Cash deducted when calculating enterprise value."
    )
    total_debt: float | None = Field(
        default=None, description="Debt added when calculating enterprise value."
    )
    enterprise_value: float | None = Field(
        default=None, description="Market capitalization plus debt minus cash."
    )


class FMPDiscountedCashFlowQueryParams(SingleSymbolQueryParams):
    """FMP's precomputed discounted cash flow valuation."""

    method: Literal["unlevered", "levered"] = Field(
        default="unlevered",
        description="Unlevered or levered discounted cash flow estimate.",
    )


class FMPDiscountedCashFlowData(Data):
    """DCF value per share and comparison stock price."""

    __alias_dict__ = {"price": "Stock Price"}

    symbol: str = Field(description="Company ticker symbol.")
    date: dateType = Field(description="Valuation date.")
    dcf: float | None = Field(
        default=None,
        title="DCF per share",
        description="FMP discounted cash flow value per share.",
    )
    price: float | None = Field(
        default=None, description="Stock price supplied with the valuation."
    )


class FMPOwnerEarningsQueryParams(ResearchHistoryQueryParams):
    """Owner earnings and capital expenditure history."""


class FMPOwnerEarningsData(Data):
    """FMP owner earnings estimates by fiscal period."""

    __alias_dict__ = {
        "currency": "reportedCurrency",
        "owner_earnings": "ownersEarnings",
        "owner_earnings_per_share": "ownersEarningsPerShare",
        "average_ppe": "averagePPE",
    }

    symbol: str = Field(description="Company ticker symbol.")
    date: dateType = Field(description="Fiscal period ending date.")
    fiscal_year: int | None = Field(default=None, description="Fiscal year.")
    period: str | None = Field(default=None, description="Fiscal period, such as Q4.")
    currency: str | None = Field(default=None, description="Reported currency.")
    average_ppe: float | None = Field(
        default=None,
        title="Average PPE/sales",
        description="Net property, plant, and equipment divided by revenue, averaged over seven annual statements.",
        json_schema_extra={"x-unit_measurement": "percent", "x-frontend_multiply": 100},
    )
    maintenance_capex: float | None = Field(
        default=None,
        description="Maintenance capital expenditure in the reported currency.",
    )
    growth_capex: float | None = Field(
        default=None, description="Growth capital expenditure in the reported currency."
    )
    owner_earnings: float | None = Field(
        default=None, description="Owner earnings in the reported currency."
    )
    owner_earnings_per_share: float | None = Field(
        default=None, description="Owner earnings per share in the reported currency."
    )


class FMPRatingsFetcher(Fetcher[FMPRatingsQueryParams, list[FMPRatingsData]]):
    """Get FMP financial health ratings and component scores for a company."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPRatingsQueryParams:
        """Validate query parameters."""
        return FMPRatingsQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPRatingsQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        """Fetch stable FMP research data."""
        return await _fetch_research(
            "ratings-historical" if query.historical else "ratings-snapshot",
            query,
            credentials,
            exclude={"historical"},
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPRatingsQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPRatingsData]:
        """Normalize response fields."""
        return [FMPRatingsData.model_validate(row) for row in data]


class FMPAnalystGradesFetcher(
    Fetcher[FMPAnalystGradesQueryParams, list[FMPAnalystGradesData]]
):
    """Get analyst upgrades, downgrades, and maintained recommendations for a company."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPAnalystGradesQueryParams:
        """Validate query parameters."""
        return FMPAnalystGradesQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPAnalystGradesQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        """Fetch stable FMP research data."""
        return await _fetch_research("grades", query, credentials, **kwargs)

    @staticmethod
    def transform_data(
        query: FMPAnalystGradesQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPAnalystGradesData]:
        """Normalize response fields."""
        return [FMPAnalystGradesData.model_validate(row) for row in data]


class FMPAnalystGradeHistoryFetcher(
    Fetcher[FMPAnalystGradeHistoryQueryParams, list[FMPAnalystGradeHistoryData]]
):
    """Get historical counts of analyst buy, hold, and sell recommendations."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPAnalystGradeHistoryQueryParams:
        """Validate query parameters."""
        return FMPAnalystGradeHistoryQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPAnalystGradeHistoryQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        """Fetch stable FMP research data."""
        return await _fetch_research("grades-historical", query, credentials, **kwargs)

    @staticmethod
    def transform_data(
        query: FMPAnalystGradeHistoryQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPAnalystGradeHistoryData]:
        """Normalize response fields."""
        return [FMPAnalystGradeHistoryData.model_validate(row) for row in data]


class FMPAnalystGradeConsensusFetcher(
    Fetcher[FMPAnalystGradeConsensusQueryParams, list[FMPAnalystGradeConsensusData]]
):
    """Get current analyst recommendation counts and the consensus recommendation."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPAnalystGradeConsensusQueryParams:
        """Validate query parameters."""
        return FMPAnalystGradeConsensusQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPAnalystGradeConsensusQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        """Fetch stable FMP research data."""
        return await _fetch_research("grades-consensus", query, credentials, **kwargs)

    @staticmethod
    def transform_data(
        query: FMPAnalystGradeConsensusQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPAnalystGradeConsensusData]:
        """Normalize response fields."""
        return [FMPAnalystGradeConsensusData.model_validate(row) for row in data]


class FMPFinancialScoresFetcher(
    Fetcher[FMPFinancialScoresQueryParams, list[FMPFinancialScoresData]]
):
    """Get Altman Z-scores, Piotroski scores, and their financial inputs for a company."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPFinancialScoresQueryParams:
        """Validate query parameters."""
        return FMPFinancialScoresQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPFinancialScoresQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        """Fetch stable FMP research data."""
        return await _fetch_research("financial-scores", query, credentials, **kwargs)

    @staticmethod
    def transform_data(
        query: FMPFinancialScoresQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPFinancialScoresData]:
        """Normalize response fields."""
        return [FMPFinancialScoresData.model_validate(row) for row in data]


class FMPEnterpriseValuesFetcher(
    Fetcher[FMPEnterpriseValuesQueryParams, list[FMPEnterpriseValuesData]]
):
    """Get enterprise value history with market capitalization, debt, and cash components."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPEnterpriseValuesQueryParams:
        """Validate query parameters."""
        return FMPEnterpriseValuesQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPEnterpriseValuesQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        """Fetch stable FMP research data."""
        return await _fetch_research("enterprise-values", query, credentials, **kwargs)

    @staticmethod
    def transform_data(
        query: FMPEnterpriseValuesQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPEnterpriseValuesData]:
        """Normalize response fields."""
        return [FMPEnterpriseValuesData.model_validate(row) for row in data]


class FMPDiscountedCashFlowFetcher(
    Fetcher[FMPDiscountedCashFlowQueryParams, list[FMPDiscountedCashFlowData]]
):
    """Get FMP levered or unlevered discounted cash flow value per share and stock price."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPDiscountedCashFlowQueryParams:
        """Validate query parameters."""
        return FMPDiscountedCashFlowQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPDiscountedCashFlowQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        """Fetch stable FMP research data."""
        return await _fetch_research(
            "levered-discounted-cash-flow"
            if query.method == "levered"
            else "discounted-cash-flow",
            query,
            credentials,
            exclude={"method"},
            **kwargs,
        )

    @staticmethod
    def transform_data(
        query: FMPDiscountedCashFlowQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPDiscountedCashFlowData]:
        """Normalize response fields."""
        return [FMPDiscountedCashFlowData.model_validate(row) for row in data]


class FMPOwnerEarningsFetcher(
    Fetcher[FMPOwnerEarningsQueryParams, list[FMPOwnerEarningsData]]
):
    """Get owner earnings history with maintenance and growth capital expenditures."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FMPOwnerEarningsQueryParams:
        """Validate query parameters."""
        return FMPOwnerEarningsQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: FMPOwnerEarningsQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dict]:
        """Fetch stable FMP research data."""
        return await _fetch_research("owner-earnings", query, credentials, **kwargs)

    @staticmethod
    def transform_data(
        query: FMPOwnerEarningsQueryParams, data: list[dict], **kwargs: Any
    ) -> list[FMPOwnerEarningsData]:
        """Normalize response fields."""
        return [FMPOwnerEarningsData.model_validate(row) for row in data]
