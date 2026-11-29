"""FMP Provider Modules."""

from typing import Literal, get_origin

from openbb_core.provider.abstract.provider import Provider

from openbb_fmp.models.analyst_estimates import FMPAnalystEstimatesFetcher
from openbb_fmp.models.available_indices import FMPAvailableIndicesFetcher
from openbb_fmp.models.balance_sheet import FMPBalanceSheetFetcher
from openbb_fmp.models.balance_sheet_growth import FMPBalanceSheetGrowthFetcher
from openbb_fmp.models.calendar_dividend import FMPCalendarDividendFetcher
from openbb_fmp.models.calendar_earnings import FMPCalendarEarningsFetcher
from openbb_fmp.models.calendar_events import FMPCalendarEventsFetcher
from openbb_fmp.models.calendar_ipo import FMPCalendarIpoFetcher
from openbb_fmp.models.calendar_splits import FMPCalendarSplitsFetcher
from openbb_fmp.models.cash_flow import FMPCashFlowStatementFetcher
from openbb_fmp.models.cash_flow_growth import FMPCashFlowStatementGrowthFetcher
from openbb_fmp.models.company_filings import FMPCompanyFilingsFetcher
from openbb_fmp.models.company_news import FMPCompanyNewsFetcher
from openbb_fmp.models.company_notes import FMPCompanyNotesFetcher
from openbb_fmp.models.compare_groups import FMPCompareGroupsFetcher
from openbb_fmp.models.crypto_historical import FMPCryptoHistoricalFetcher
from openbb_fmp.models.crypto_search import FMPCryptoSearchFetcher
from openbb_fmp.models.currency_historical import FMPCurrencyHistoricalFetcher
from openbb_fmp.models.currency_pairs import FMPCurrencyPairsFetcher
from openbb_fmp.models.currency_snapshots import FMPCurrencySnapshotsFetcher
from openbb_fmp.models.delisted_companies import FMPDelistedCompaniesFetcher
from openbb_fmp.models.discovery_filings import FMPDiscoveryFilingsFetcher
from openbb_fmp.models.earnings_call_transcript import FMPEarningsCallTranscriptFetcher
from openbb_fmp.models.economic_calendar import FMPEconomicCalendarFetcher
from openbb_fmp.models.equity_gainers import FMPGainersFetcher
from openbb_fmp.models.equity_historical import FMPEquityHistoricalFetcher
from openbb_fmp.models.equity_losers import FMPLosersFetcher
from openbb_fmp.models.equity_most_active import FMPEquityActiveFetcher
from openbb_fmp.models.equity_ownership import FMPEquityOwnershipFetcher
from openbb_fmp.models.equity_peers import FMPEquityPeersFetcher
from openbb_fmp.models.equity_profile import FMPEquityProfileFetcher
from openbb_fmp.models.equity_quote import FMPEquityQuoteFetcher
from openbb_fmp.models.equity_screener import FMPEquityScreenerFetcher
from openbb_fmp.models.equity_search import FMPEquitySearchFetcher
from openbb_fmp.models.esg_score import FMPEsgScoreFetcher
from openbb_fmp.models.etf_countries import FMPEtfCountriesFetcher
from openbb_fmp.models.etf_equity_exposure import FMPEtfEquityExposureFetcher
from openbb_fmp.models.etf_holdings import FMPEtfHoldingsFetcher
from openbb_fmp.models.etf_info import FMPEtfInfoFetcher
from openbb_fmp.models.etf_search import FMPEtfSearchFetcher
from openbb_fmp.models.etf_sectors import FMPEtfSectorsFetcher
from openbb_fmp.models.exchange_variants import FMPExchangeVariantsFetcher
from openbb_fmp.models.executive_compensation import FMPExecutiveCompensationFetcher
from openbb_fmp.models.financial_ratios import FMPFinancialRatiosFetcher
from openbb_fmp.models.forward_ebitda_estimates import FMPForwardEbitdaEstimatesFetcher
from openbb_fmp.models.forward_eps_estimates import FMPForwardEpsEstimatesFetcher
from openbb_fmp.models.government_trades import FMPGovernmentTradesFetcher
from openbb_fmp.models.historical_dividends import FMPHistoricalDividendsFetcher
from openbb_fmp.models.historical_employees import FMPHistoricalEmployeesFetcher
from openbb_fmp.models.historical_eps import FMPHistoricalEpsFetcher
from openbb_fmp.models.historical_market_cap import FmpHistoricalMarketCapFetcher
from openbb_fmp.models.historical_splits import FMPHistoricalSplitsFetcher
from openbb_fmp.models.income_statement import FMPIncomeStatementFetcher
from openbb_fmp.models.income_statement_growth import FMPIncomeStatementGrowthFetcher
from openbb_fmp.models.index_constituents import FMPIndexConstituentsFetcher
from openbb_fmp.models.index_historical import FMPIndexHistoricalFetcher
from openbb_fmp.models.insider_trading import FMPInsiderTradingFetcher
from openbb_fmp.models.institutional_ownership import FMPInstitutionalOwnershipFetcher
from openbb_fmp.models.key_executives import FMPKeyExecutivesFetcher
from openbb_fmp.models.key_metrics import FMPKeyMetricsFetcher
from openbb_fmp.models.market_cap import FMPMarketCapFetcher
from openbb_fmp.models.market_context import (
    FMPIndustryPeFetcher,
    FMPIndustryPerformanceFetcher,
    FMPSectorPeFetcher,
    FMPSectorPerformanceFetcher,
)
from openbb_fmp.models.market_hours import (
    FMPMarketHolidaysFetcher,
    FMPMarketHoursFetcher,
)
from openbb_fmp.models.market_reference import (
    FMPAvailableExchangesFetcher,
    FMPMarketCategoriesFetcher,
)
from openbb_fmp.models.market_snapshots import FMPMarketSnapshotsFetcher
from openbb_fmp.models.nport_disclosure import FMPNportDisclosureFetcher
from openbb_fmp.models.price_performance import FMPPricePerformanceFetcher
from openbb_fmp.models.price_target import FMPPriceTargetFetcher
from openbb_fmp.models.price_target_consensus import FMPPriceTargetConsensusFetcher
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
from openbb_fmp.models.revenue_business_line import FMPRevenueBusinessLineFetcher
from openbb_fmp.models.revenue_geographic import FMPRevenueGeographicFetcher
from openbb_fmp.models.risk_premium import FMPRiskPremiumFetcher
from openbb_fmp.models.share_statistics import FMPShareStatisticsFetcher
from openbb_fmp.models.symbol_changes import FMPSymbolChangesFetcher
from openbb_fmp.models.technical_indicator import FMPTechnicalIndicatorFetcher
from openbb_fmp.models.treasury_rates import FMPTreasuryRatesFetcher
from openbb_fmp.models.world_news import FMPWorldNewsFetcher
from openbb_fmp.models.yield_curve import FMPYieldCurveFetcher
from openbb_fmp.utils.parameters import symbol_options

FETCHERS = {
    "CompareGroups": FMPCompareGroupsFetcher,
    "EquitySearch": FMPEquitySearchFetcher,
    "ExchangeVariants": FMPExchangeVariantsFetcher,
    "AvailableExchanges": FMPAvailableExchangesFetcher,
    "MarketCategories": FMPMarketCategoriesFetcher,
    "SymbolChanges": FMPSymbolChangesFetcher,
    "DelistedCompanies": FMPDelistedCompaniesFetcher,
    "CompanyNotes": FMPCompanyNotesFetcher,
    "MarketCap": FMPMarketCapFetcher,
    "SectorPerformance": FMPSectorPerformanceFetcher,
    "IndustryPerformance": FMPIndustryPerformanceFetcher,
    "SectorPE": FMPSectorPeFetcher,
    "IndustryPE": FMPIndustryPeFetcher,
    "TechnicalIndicator": FMPTechnicalIndicatorFetcher,
    "MarketHours": FMPMarketHoursFetcher,
    "ExchangeHolidays": FMPMarketHolidaysFetcher,
    "Ratings": FMPRatingsFetcher,
    "AnalystGrades": FMPAnalystGradesFetcher,
    "AnalystGradeHistory": FMPAnalystGradeHistoryFetcher,
    "AnalystGradeConsensus": FMPAnalystGradeConsensusFetcher,
    "FinancialScores": FMPFinancialScoresFetcher,
    "EnterpriseValues": FMPEnterpriseValuesFetcher,
    "DiscountedCashFlow": FMPDiscountedCashFlowFetcher,
    "OwnerEarnings": FMPOwnerEarningsFetcher,
    "AnalystEstimates": FMPAnalystEstimatesFetcher,
    "AvailableIndices": FMPAvailableIndicesFetcher,
    "BalanceSheet": FMPBalanceSheetFetcher,
    "BalanceSheetGrowth": FMPBalanceSheetGrowthFetcher,
    "CalendarDividend": FMPCalendarDividendFetcher,
    "CalendarEarnings": FMPCalendarEarningsFetcher,
    "CalendarEvents": FMPCalendarEventsFetcher,
    "CalendarIpo": FMPCalendarIpoFetcher,
    "CalendarSplits": FMPCalendarSplitsFetcher,
    "CashFlowStatement": FMPCashFlowStatementFetcher,
    "CashFlowStatementGrowth": FMPCashFlowStatementGrowthFetcher,
    "CompanyFilings": FMPCompanyFilingsFetcher,
    "CompanyNews": FMPCompanyNewsFetcher,
    "CryptoHistorical": FMPCryptoHistoricalFetcher,
    "CryptoSearch": FMPCryptoSearchFetcher,
    "CurrencyHistorical": FMPCurrencyHistoricalFetcher,
    "CurrencyPairs": FMPCurrencyPairsFetcher,
    "CurrencySnapshots": FMPCurrencySnapshotsFetcher,
    "DiscoveryFilings": FMPDiscoveryFilingsFetcher,
    "EarningsCallTranscript": FMPEarningsCallTranscriptFetcher,
    "EconomicCalendar": FMPEconomicCalendarFetcher,
    "EquityActive": FMPEquityActiveFetcher,
    "EquityHistorical": FMPEquityHistoricalFetcher,
    "EquityOwnership": FMPEquityOwnershipFetcher,
    "EquityPeers": FMPEquityPeersFetcher,
    "EquityInfo": FMPEquityProfileFetcher,
    "EquityGainers": FMPGainersFetcher,
    "EquityLosers": FMPLosersFetcher,
    "EquityQuote": FMPEquityQuoteFetcher,
    "EquityScreener": FMPEquityScreenerFetcher,
    "EsgScore": FMPEsgScoreFetcher,
    "EtfCountries": FMPEtfCountriesFetcher,
    "EtfEquityExposure": FMPEtfEquityExposureFetcher,
    "EtfHoldings": FMPEtfHoldingsFetcher,
    "EtfInfo": FMPEtfInfoFetcher,
    "EtfPricePerformance": FMPPricePerformanceFetcher,
    "EtfSearch": FMPEtfSearchFetcher,
    "EtfSectors": FMPEtfSectorsFetcher,
    "ExecutiveCompensation": FMPExecutiveCompensationFetcher,
    "FinancialRatios": FMPFinancialRatiosFetcher,
    "ForwardEbitdaEstimates": FMPForwardEbitdaEstimatesFetcher,
    "ForwardEpsEstimates": FMPForwardEpsEstimatesFetcher,
    "HistoricalDividends": FMPHistoricalDividendsFetcher,
    "HistoricalEmployees": FMPHistoricalEmployeesFetcher,
    "HistoricalEps": FMPHistoricalEpsFetcher,
    "HistoricalMarketCap": FmpHistoricalMarketCapFetcher,
    "HistoricalSplits": FMPHistoricalSplitsFetcher,
    "IncomeStatement": FMPIncomeStatementFetcher,
    "IncomeStatementGrowth": FMPIncomeStatementGrowthFetcher,
    "IndexConstituents": FMPIndexConstituentsFetcher,
    "IndexHistorical": FMPIndexHistoricalFetcher,
    "InsiderTrading": FMPInsiderTradingFetcher,
    "InstitutionalOwnership": FMPInstitutionalOwnershipFetcher,
    "KeyExecutives": FMPKeyExecutivesFetcher,
    "KeyMetrics": FMPKeyMetricsFetcher,
    "MarketSnapshots": FMPMarketSnapshotsFetcher,
    "NportDisclosure": FMPNportDisclosureFetcher,
    "PricePerformance": FMPPricePerformanceFetcher,
    "PriceTarget": FMPPriceTargetFetcher,
    "PriceTargetConsensus": FMPPriceTargetConsensusFetcher,
    "RevenueBusinessLine": FMPRevenueBusinessLineFetcher,
    "RevenueGeographic": FMPRevenueGeographicFetcher,
    "RiskPremium": FMPRiskPremiumFetcher,
    "ShareStatistics": FMPShareStatisticsFetcher,
    "TreasuryRates": FMPTreasuryRatesFetcher,
    "WorldNews": FMPWorldNewsFetcher,
    "EtfHistorical": FMPEquityHistoricalFetcher,
    "YieldCurve": FMPYieldCurveFetcher,
    "GovernmentTrades": FMPGovernmentTradesFetcher,
}

for _model, _fetcher in FETCHERS.items():
    _query = _fetcher.query_params_type
    _symbol = _query.model_fields.get("symbol")
    if _symbol is None or get_origin(_symbol.annotation) is Literal:
        continue
    _extra = _query.__json_schema_extra__
    _symbol_extra = _extra.get("symbol", {})
    _endpoint = {
        "CryptoHistorical": "crypto_symbols",
        "CurrencyHistorical": "currency_symbols",
        "IndexHistorical": "index_symbols",
    }.get(_model, "symbols")
    _query.__json_schema_extra__ = {
        **_extra,
        "symbol": {
            **_symbol_extra,
            **symbol_options(
                _endpoint, multiple=_symbol_extra.get("multiple_items_allowed", False)
            ),
        },
    }

fmp_provider = Provider(
    name="fmp",
    website="https://financialmodelingprep.com",
    description="Financial Modeling Prep market data and company research.",
    credentials=["api_key"],
    fetcher_dict={
        **FETCHERS,
        **{f"Fmp{name}": fetcher for name, fetcher in FETCHERS.items()},
    },
    repr_name="Financial Modeling Prep (FMP)",
    deprecated_credentials={"API_KEY_FINANCIALMODELINGPREP": "fmp_api_key"},
    instructions='Go to: https://site.financialmodelingprep.com/developer/docs\n\n![FinancialModelingPrep](https://user-images.githubusercontent.com/46355364/207821920-64553d05-d461-4984-b0fe-be0368c71186.png)\n\nClick on, "Get my API KEY here", and sign up for a free account.\n\n![FinancialModelingPrep](https://user-images.githubusercontent.com/46355364/207822184-a723092e-ef42-4f87-8c55-db150f09741b.png)\n\nWith an account created, sign in and navigate to the Dashboard, which shows the assigned token. by pressing the "Dashboard" button which will show the API key.\n\n![FinancialModelingPrep](https://user-images.githubusercontent.com/46355364/207823170-dd8191db-e125-44e5-b4f3-2df0e115c91d.png)',  # noqa: E501  pylint: disable=line-too-long
)
