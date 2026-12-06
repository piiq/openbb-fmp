"""Ownership percentage normalization."""

import json
from pathlib import Path

import pytest
import yaml

from openbb_fmp.models.equity_ownership import FMPEquityOwnershipFetcher


@pytest.mark.parametrize("value,expected", [(0, 0), (5, 0.05), (-5, -0.05)])
def test_ownership_percentage_normalization(value, expected):
    path = (
        Path(__file__).parent
        / "record/http/test_fmp_fetchers"
        / "test_fmp_equity_ownership_fetcher_urllib3_v2.yaml"
    )
    cassette = yaml.safe_load(path.read_text())
    data = json.loads(cassette["interactions"][0]["response"]["body"]["string"])
    fields = {
        "weight": "weight",
        "weight_previous": "lastWeight",
        "weight_change": "changeInWeight",
        "weight_change_percent": "changeInWeightPercentage",
        "market_value_change_percent": "changeInMarketValuePercentage",
        "shares_change_percent": "changeInSharesNumberPercentage",
        "ownership": "ownership",
        "ownership_previous": "lastOwnership",
        "ownership_change": "changeInOwnership",
        "ownership_change_percent": "changeInOwnershipPercentage",
        "performance_percent": "performancePercentage",
    }
    data[0].update(dict.fromkeys(fields.values(), value))
    query = FMPEquityOwnershipFetcher.transform_query({"symbol": "SPY"})
    row = FMPEquityOwnershipFetcher.transform_data(query, data)[0]
    for field in fields:
        assert getattr(row, field) == expected
