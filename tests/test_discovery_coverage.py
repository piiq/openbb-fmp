"""Security discovery and company reference recordings."""

import pytest
from pydantic import ValidationError

from openbb_fmp.models.company_notes import FMPCompanyNotesFetcher
from openbb_fmp.models.delisted_companies import FMPDelistedCompaniesFetcher
from openbb_fmp.models.equity_screener import FMPEquityScreenerFetcher
from openbb_fmp.models.equity_search import FMPEquitySearchFetcher
from openbb_fmp.models.exchange_variants import FMPExchangeVariantsFetcher
from openbb_fmp.models.market_cap import FMPMarketCapFetcher
from openbb_fmp.models.market_reference import (
    FMPAvailableExchangesFetcher,
    FMPMarketCategoriesFetcher,
)
from openbb_fmp.models.symbol_changes import FMPSymbolChangesFetcher
from tests.test_fmp_fetchers import test_credentials
from tests.test_fmp_fetchers import vcr_config as vcr_config


@pytest.mark.record_http
@pytest.mark.parametrize(
    ("params", "identifier"),
    [
        ({"query": "AAPL", "is_symbol": True}, None),
        ({"query": "Apple", "is_symbol": False}, None),
        ({"query": "320193", "identifier_type": "cik"}, "cik"),
        ({"query": "037833100", "identifier_type": "cusip"}, "cusip"),
        ({"query": "US0378331005", "identifier_type": "isin"}, "isin"),
    ],
    ids=["symbol", "name", "cik", "cusip", "isin"],
)
async def test_security_search(params, identifier):
    rows = await FMPEquitySearchFetcher.fetch_data(
        {**params, "limit": 2}, test_credentials
    )
    assert isinstance(rows, list)
    assert 1 <= len(rows) <= 2
    assert all(row.symbol and row.name for row in rows)
    if identifier:
        assert all(getattr(row, identifier) for row in rows)
    else:
        assert all(row.currency and row.exchange for row in rows)


@pytest.mark.record_http
async def test_security_search_exchange():
    rows = await FMPEquitySearchFetcher.fetch_data(
        {"query": "Apple", "is_symbol": False, "exchange": "NASDAQ", "limit": 2},
        test_credentials,
    )
    assert isinstance(rows, list)
    assert rows
    assert all(row.exchange == "NASDAQ" for row in rows)


@pytest.mark.record_http
async def test_exchange_variants():
    rows = await FMPExchangeVariantsFetcher.fetch_data(
        {"symbol": "AAPL"}, test_credentials
    )
    assert isinstance(rows, list)
    assert len(rows) > 1
    assert all(row.exchange and row.exchange_name for row in rows)
    assert all(row.currency and row.name for row in rows)
    assert {row.currency for row in rows} >= {"USD", "EUR"}
    assert next(row for row in rows if row.symbol == "AAPL").market_cap


@pytest.mark.record_http
async def test_available_exchanges():
    rows = await FMPAvailableExchangesFetcher.fetch_data({}, test_credentials)
    assert isinstance(rows, list)
    assert all(row.exchange and row.name for row in rows)
    assert next(row for row in rows if row.exchange == "NASDAQ").country_code == "US"


@pytest.mark.record_http
@pytest.mark.parametrize("category", ["sector", "industry", "country"])
async def test_market_categories(category):
    rows = await FMPMarketCategoriesFetcher.fetch_data(
        {"category": category}, test_credentials
    )
    assert isinstance(rows, list)
    assert rows
    values = [row.value for row in rows]
    assert values == sorted(set(values))
    if category == "country":
        assert "US" in values
    elif category == "sector":
        assert "Technology" in values
    else:
        assert "Consumer Electronics" in values


@pytest.mark.record_http
async def test_symbol_changes():
    rows = await FMPSymbolChangesFetcher.fetch_data({"limit": 2}, test_credentials)
    assert isinstance(rows, list)
    assert len(rows) == 2
    assert all(row.old_symbol and row.new_symbol for row in rows)


@pytest.mark.record_http
async def test_delisted_companies():
    rows = await FMPDelistedCompaniesFetcher.fetch_data(
        {"page": 0, "limit": 2}, test_credentials
    )
    assert isinstance(rows, list)
    assert len(rows) == 2
    assert all(row.symbol and row.delisted_date for row in rows)


@pytest.mark.record_http
async def test_company_notes():
    rows = await FMPCompanyNotesFetcher.fetch_data({"symbol": "AAPL"}, test_credentials)
    assert isinstance(rows, list)
    assert rows
    assert all(row.symbol == "AAPL" and row.title for row in rows)


@pytest.mark.record_http
async def test_market_cap_batch():
    rows = await FMPMarketCapFetcher.fetch_data(
        {"symbol": "AAPL,MSFT"}, test_credentials
    )
    assert isinstance(rows, list)
    assert {row.symbol for row in rows} == {"AAPL", "MSFT"}
    assert all(row.market_cap > 0 for row in rows)


@pytest.mark.parametrize("query", ["", "   "])
def test_blank_search_rejected(query):
    with pytest.raises(ValidationError):
        FMPEquitySearchFetcher.transform_query({"query": query})


def test_market_cap_symbol_normalization():
    query = FMPMarketCapFetcher.transform_query({"symbol": " aapl, MSFT, AAPL "})
    assert query.symbol == "AAPL,MSFT"
    with pytest.raises(ValidationError):
        FMPMarketCapFetcher.transform_query({"symbol": " , "})


def test_identifier_search_preserves_leading_zeroes():
    query = FMPEquitySearchFetcher.transform_query(
        {"query": "037833100", "identifier_type": "cusip"}
    )
    assert query.query == "037833100"


def test_identifier_exchange_filter_rejected():
    with pytest.raises(ValidationError, match="Clear exchange"):
        FMPEquitySearchFetcher.transform_query(
            {"query": "037833100", "identifier_type": "cusip", "exchange": "NASDAQ"}
        )


@pytest.mark.record_http
async def test_screener_dropdown_filters():
    rows = await FMPEquityScreenerFetcher.fetch_data(
        {
            "sector": "technology",
            "industry": "consumer_electronics",
            "exchange": "NASDAQ",
            "country": "US",
            "limit": 1,
        },
        test_credentials,
    )
    assert isinstance(rows, list)
    assert len(rows) == 1
    assert rows[0].sector == "Technology"
    assert rows[0].industry == "Consumer Electronics"
    assert rows[0].country == "US"
