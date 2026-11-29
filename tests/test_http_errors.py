"""Replay live FMP error responses without triggering account limits."""

import pytest
from openbb_core.app.model.abstract.error import OpenBBError
from openbb_core.provider.utils.errors import UnauthorizedError

from openbb_fmp.utils.helpers import get_data
from tests.test_fmp_fetchers import test_credentials
from tests.test_fmp_fetchers import vcr_config as vcr_config


@pytest.mark.record_http
@pytest.mark.parametrize(
    ("endpoint", "credential", "error", "message"),
    [
        (
            "quote?symbol=AAPL",
            "invalid-test-key",
            UnauthorizedError,
            "valid FMP_API_KEY",
        ),
        ("quote?", None, OpenBBError, "request parameters"),
        ("openbb-missing-endpoint?", None, OpenBBError, "endpoint not found"),
        (
            "tipranks-symbol-summary?symbol=AAPL",
            None,
            UnauthorizedError,
            "subscription",
        ),
    ],
    ids=["invalid-key", "invalid-query", "missing-endpoint", "subscription"],
)
async def test_fmp_http_error(
    endpoint, credential, error, message, credentials=test_credentials
):
    key = credential or credentials["fmp_api_key"]
    url = f"https://financialmodelingprep.com/stable/{endpoint}&apikey={key}"
    with pytest.raises(error, match=message) as caught:
        await get_data(url)
    assert key not in str(caught.value)
