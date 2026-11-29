"""Live recordings and normalization checks for equity research data."""

from datetime import date

import pytest
from pydantic import ValidationError

from openbb_fmp.models.research import (
    FMPAnalystGradeConsensusFetcher,
    FMPAnalystGradeHistoryFetcher,
    FMPAnalystGradesFetcher,
    FMPDiscountedCashFlowFetcher,
    FMPEnterpriseValuesFetcher,
    FMPFinancialScoresFetcher,
    FMPOwnerEarningsFetcher,
    FMPRatingsFetcher,
)
from openbb_fmp.utils.query_params import SingleSymbolQueryParams
from tests.test_fmp_fetchers import test_credentials
from tests.test_fmp_fetchers import vcr_config as vcr_config


@pytest.mark.record_http
@pytest.mark.parametrize("historical", [False, True])
async def test_research_ratings(historical, credentials=test_credentials):
    rows = await FMPRatingsFetcher.fetch_data(
        {"symbol": "AAPL", "historical": historical, "limit": 2}, credentials
    )
    assert isinstance(rows, list)
    assert len(rows) == (2 if historical else 1)
    assert rows[0].rating
    assert rows[0].overall_score is not None
    assert rows[0].return_on_equity_score is not None
    assert (rows[0].date is not None) is historical


@pytest.mark.record_http
async def test_research_analyst_grades(credentials=test_credentials):
    rows = await FMPAnalystGradesFetcher.fetch_data(
        {"symbol": "AAPL", "limit": 2}, credentials
    )
    assert isinstance(rows, list)
    assert len(rows) == 2
    assert rows[0].grading_company
    assert rows[0].new_grade
    assert rows[0].date >= rows[1].date


@pytest.mark.record_http
async def test_research_grade_history(credentials=test_credentials):
    rows = await FMPAnalystGradeHistoryFetcher.fetch_data(
        {"symbol": "AAPL", "limit": 2}, credentials
    )
    assert isinstance(rows, list)
    assert len(rows) == 2
    assert isinstance(rows[0].date, date)
    assert rows[0].strong_buy is not None
    assert rows[0].buy is not None
    assert rows[0].strong_sell is not None
    assert rows[0].date >= rows[1].date
    assert "analystRatingsBuy" not in rows[0].model_dump()


@pytest.mark.record_http
async def test_research_grade_consensus(credentials=test_credentials):
    rows = await FMPAnalystGradeConsensusFetcher.fetch_data(
        {"symbol": "AAPL"}, credentials
    )
    assert isinstance(rows, list)
    assert len(rows) == 1
    assert rows[0].consensus
    assert rows[0].strong_buy is not None
    assert rows[0].buy is not None


@pytest.mark.record_http
async def test_research_financial_scores(credentials=test_credentials):
    rows = await FMPFinancialScoresFetcher.fetch_data({"symbol": "AAPL"}, credentials)
    assert isinstance(rows, list)
    assert rows[0].currency == "USD"
    assert rows[0].altman_z_score is not None
    assert rows[0].piotroski_score is not None
    assert rows[0].total_assets


@pytest.mark.record_http
@pytest.mark.parametrize("period", ["annual", "quarter"])
async def test_research_enterprise_values(period, credentials=test_credentials):
    rows = await FMPEnterpriseValuesFetcher.fetch_data(
        {"symbol": "AAPL", "limit": 2, "period": period}, credentials
    )
    assert isinstance(rows, list)
    assert len(rows) == 2
    row = rows[0]
    assert row.price
    assert row.shares_outstanding
    assert row.market_cap
    assert row.total_debt is not None
    assert row.cash_and_cash_equivalents is not None
    assert row.enterprise_value == pytest.approx(
        row.market_cap + row.total_debt - row.cash_and_cash_equivalents
    )


@pytest.mark.record_http
@pytest.mark.parametrize("method", ["unlevered", "levered"])
async def test_research_dcf(method, credentials=test_credentials):
    rows = await FMPDiscountedCashFlowFetcher.fetch_data(
        {"symbol": "AAPL", "method": method}, credentials
    )
    assert isinstance(rows, list)
    assert len(rows) == 1
    assert rows[0].dcf
    assert rows[0].price
    assert "Stock Price" not in rows[0].model_dump()


@pytest.mark.record_http
async def test_research_owner_earnings(credentials=test_credentials):
    rows = await FMPOwnerEarningsFetcher.fetch_data(
        {"symbol": "AAPL", "limit": 2}, credentials
    )
    assert isinstance(rows, list)
    assert len(rows) == 2
    assert rows[0].currency == "USD"
    assert rows[0].fiscal_year
    assert rows[0].owner_earnings
    assert rows[0].average_ppe is not None
    assert rows[0].owner_earnings_per_share
    assert "ownersEarnings" not in rows[0].model_dump()


@pytest.mark.parametrize("symbol", ["", "  ", "AAPL,MSFT"])
def test_research_requires_one_symbol(symbol):
    with pytest.raises(ValidationError, match="Provide one ticker"):
        SingleSymbolQueryParams(symbol=symbol)


def test_research_symbol_normalization():
    assert SingleSymbolQueryParams(symbol=" aapl ").symbol == "AAPL"


@pytest.mark.parametrize("limit", [0, -1, 1001])
def test_research_invalid_limit(limit):
    with pytest.raises(ValidationError):
        FMPAnalystGradesFetcher.transform_query({"symbol": "AAPL", "limit": limit})
