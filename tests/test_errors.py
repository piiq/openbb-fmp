"""Tests for FMP errors and error propagation."""

import json
from datetime import date
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock

import pytest
from aiohttp import ClientResponseError, RequestInfo
from openbb_core.app.model.abstract.error import OpenBBError
from openbb_core.provider.utils.errors import UnauthorizedError

from openbb_fmp.utils.errors import validate_response
from openbb_fmp.utils.helpers import (
    get_available_transcript_symbols,
    get_data_urls,
    get_transcript_dates_for_symbol,
    response_callback,
)

URL = "https://financialmodelingprep.com/stable/quote?apikey=test-credential"


@pytest.mark.parametrize(
    ("status", "body", "message"),
    [
        (401, {"Error Message": "Invalid API KEY."}, "Set a valid FMP_API_KEY"),
        (
            402,
            "Restricted Endpoint: This endpoint is not available under your current subscription.",
            "subscription does not grant access",
        ),
        (403, {"Error Message": "Premium query parameter."}, "endpoint access"),
        (200, {"error": "Invalid API KEY."}, "Set a valid FMP_API_KEY"),
        (
            200,
            {"Error Message": "Special Endpoint. Upgrade your plan."},
            "endpoint access",
        ),
    ],
)
def test_authentication_and_subscription_failures(status, body, message):
    """Check access errors from HTTP statuses and response bodies."""
    text = body if isinstance(body, str) else json.dumps(body)
    with pytest.raises(UnauthorizedError, match=message):
        validate_response(status, text, {}, URL)


@pytest.mark.parametrize(
    ("status", "body", "message"),
    [
        (429, "Too Many Requests", "request limit reached"),
        (429, {"Error Message": "Too Many Requests"}, "request limit reached"),
        (
            200,
            {"Error Message": "Limit Reach. Please upgrade your plan."},
            "request limit reached",
        ),
        (
            200,
            {"error": "Bandwidth Limit Reached. Please upgrade your plan."},
            "bandwidth allowance exhausted",
        ),
        (
            403,
            {"Error Message": "Daily limit reached. Please upgrade your plan."},
            "daily request allowance exhausted",
        ),
    ],
)
def test_quota_failures_are_not_authentication_failures(status, body, message):
    """Classify quota errors before subscription errors."""
    text = body if isinstance(body, str) else json.dumps(body)
    with pytest.raises(OpenBBError, match=message) as error:
        validate_response(status, text, {}, URL)
    assert not isinstance(error.value, UnauthorizedError)


@pytest.mark.parametrize(
    ("retry_after", "message"),
    [
        ("30", "Retry after 30 seconds."),
        (
            "Wed, 02 Dec 2026 12:00:00 GMT",
            "Retry after Wed, 02 Dec 2026 12:00:00 GMT.",
        ),
    ],
)
def test_rate_limit_retry_after(retry_after, message):
    with pytest.raises(OpenBBError) as error:
        validate_response(429, "Too Many Requests", {"rEtRy-AfTeR": retry_after}, URL)
    assert message in str(error.value)


@pytest.mark.parametrize(
    ("status", "text", "message"),
    [
        (
            400,
            "Query Error: Invalid or missing query parameter - symbol",
            "Check the request parameters",
        ),
        (404, "[]", "endpoint not found"),
        (500, "Internal Server Error", "temporarily unavailable"),
        (502, "<html>Bad Gateway</html>", "temporarily unavailable"),
        (504, "", "temporarily unavailable"),
        (200, "not JSON", "invalid JSON response"),
        (200, '"not a dataset"', "invalid JSON response"),
    ],
)
def test_query_endpoint_and_service_failures(status, text, message):
    with pytest.raises(OpenBBError, match=message) as error:
        validate_response(status, text, {}, URL)
    assert not isinstance(error.value, UnauthorizedError)
    assert "<html>" not in str(error.value)


@pytest.mark.parametrize(
    ("status", "text", "expected"),
    [
        (200, "[]", []),
        (200, "{}", {}),
        (200, '[{"symbol":"AAPL"}]', [{"symbol": "AAPL"}]),
        (200, '{"historical":[]}', {"historical": []}),
        (204, "", []),
    ],
)
def test_success_and_empty_responses(status, text, expected):
    assert validate_response(status, text, {}, URL) == expected


@pytest.mark.parametrize("status", [400, 402, 429, 500])
def test_echoed_credentials_are_redacted(status):
    text = json.dumps(
        {"Error Message": f"Request for {URL} failed; credential test-credential."}
    )
    with pytest.raises(OpenBBError) as error:
        validate_response(status, text, {}, URL)
    assert "test-credential" not in str(error.value)
    assert URL not in str(error.value)


async def test_callback_accepts_plaintext_despite_json_content_type():
    """FMP advertises application/json even for unquoted query-error text."""
    response = SimpleNamespace(
        status=400,
        text=AsyncMock(return_value="Query Error: missing symbol"),
        headers={"Content-Type": "application/json"},
        url=URL,
    )
    with pytest.raises(OpenBBError, match="Query Error: missing symbol"):
        await response_callback(response, None)


@pytest.fixture
def upstream_session(monkeypatch):
    """Mock aiohttp responses and status handling."""
    session = SimpleNamespace(close=AsyncMock())

    async def request(method, url, **kwargs):
        assert method == "GET"
        failed = "failure" in url
        status = 429 if failed else 200
        if failed and kwargs.get("raise_for_status"):
            raise ClientResponseError(
                request_info=cast(RequestInfo, SimpleNamespace(real_url=url)),
                history=(),
                status=status,
                message="Too Many Requests",
            )
        return SimpleNamespace(
            status=status,
            text=AsyncMock(
                return_value="Too Many Requests" if failed else '[{"symbol":"AAPL"}]'
            ),
            headers={},
            url=url,
        )

    session.request = AsyncMock(side_effect=request)
    monkeypatch.setattr(
        "openbb_core.provider.utils.helpers.get_async_requests_session",
        AsyncMock(return_value=session),
    )
    return session


async def test_batch_failure_is_not_partial_success(upstream_session):
    """Propagate batch failures and redact keys."""
    urls = [URL, URL.replace("/quote", "/failure")]
    with pytest.raises(OpenBBError, match="request limit reached") as error:
        await get_data_urls(urls)
    assert "test-credential" not in str(error.value)
    assert upstream_session.request.await_count == 2


@pytest.mark.parametrize("lookup", ["symbols", "dates"])
def test_transcript_lookups_classify_invalid_credentials(monkeypatch, lookup):
    response = SimpleNamespace(
        status_code=401,
        text='{"Error Message":"Invalid API KEY."}',
        headers={},
    )
    monkeypatch.setattr(
        "openbb_core.provider.utils.helpers.make_request",
        lambda *args, **kwargs: response,
    )
    get_available_transcript_symbols.cache_clear()
    get_transcript_dates_for_symbol.cache_clear()
    try:
        with pytest.raises(UnauthorizedError, match="Set a valid FMP_API_KEY"):
            if lookup == "symbols":
                get_available_transcript_symbols("test-credential")
            else:
                get_transcript_dates_for_symbol("AAPL", "test-credential")
    finally:
        get_available_transcript_symbols.cache_clear()
        get_transcript_dates_for_symbol.cache_clear()


@pytest.mark.parametrize("model", ["government", "economy"])
async def test_paginated_fetchers_propagate_quota_failures(upstream_session, model):
    """Propagate failures across chambers and date ranges."""
    from openbb_fmp.models.economic_calendar import FMPEconomicCalendarFetcher
    from openbb_fmp.models.government_trades import FMPGovernmentTradesFetcher

    original_request = upstream_session.request.side_effect

    async def request(method, url, **kwargs):
        failed = "senate-latest" in url or "from=2025-04" in url
        if failed:
            url = url.replace("/stable/", "/stable/failure/")
        return await original_request(method, url, **kwargs)

    upstream_session.request.side_effect = request
    if model == "government":
        fetcher = FMPGovernmentTradesFetcher
        params = {"chamber": "all", "limit": 1}
    else:
        fetcher = FMPEconomicCalendarFetcher
        params = {"start_date": date(2025, 1, 1), "end_date": date(2025, 5, 1)}
    with pytest.raises(OpenBBError, match="request limit reached"):
        await fetcher.fetch_data(params, {"fmp_api_key": "test-credential"})


@pytest.mark.parametrize(
    ("status", "body", "actions"),
    [
        (429, "Too Many Requests", ["Pause requests", "reduce concurrency"]),
        (
            403,
            "Daily limit reached",
            ["daily usage", "wait for calls", "fixed reset time"],
        ),
        (
            200,
            '{"error":"Bandwidth Limit Reached"}',
            ["shorter date ranges", "rolling 30-day"],
        ),
        (
            500,
            "Internal Server Error",
            ["https://status.financialmodelingprep.com", "contact FMP support"],
        ),
        (403, "Forbidden", ["Verify the active key", "Market Data"]),
        (
            403,
            '{"Error Message":"Unauthorized"}',
            ["Verify the active key", "Market Data"],
        ),
        (200, "not JSON", ["invalid JSON response", "Try again later"]),
    ],
)
def test_errors_identify_endpoint_and_recovery_action(status, body, actions):
    with pytest.raises(OpenBBError) as caught:
        validate_response(status, body, {}, URL)
    message = str(caught.value)
    assert "/stable/quote" in message
    assert "test-credential" not in message
    for action in actions:
        assert action in message
    if body in ("Forbidden", '{"Error Message":"Unauthorized"}'):
        assert "subscription does not grant" not in message
