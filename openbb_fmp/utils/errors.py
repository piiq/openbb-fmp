"""FMP response and error parsing."""

import json
import re
from collections.abc import Mapping
from typing import Any
from urllib.parse import parse_qs, urlsplit

from openbb_core.app.model.abstract.error import OpenBBError
from openbb_core.provider.utils.errors import UnauthorizedError


def validate_response(
    status: int, text: str, headers: Mapping[str, Any], url: str
) -> list | dict:
    """Parse FMP data or raise an OpenBB error."""
    endpoint = urlsplit(url).path
    prefix = f"FMP request failed (HTTP {status}, {endpoint})."
    try:
        data = json.loads(text)
    except ValueError:
        data = text

    message = (
        data.get("Error Message") or data.get("error")
        if isinstance(data, dict)
        else None
    )
    if status == 204:
        return []
    if 200 <= status < 300 and not message:
        if isinstance(data, (list, dict)):
            return data
        raise OpenBBError(
            f"{prefix} FMP returned an invalid JSON response. Try again later."
        )

    detail = str(message or (data if isinstance(data, str) else "")).strip()
    key = parse_qs(urlsplit(url).query).get("apikey", [""])[0]
    if key:
        detail = detail.replace(key, "REDACTED")
    detail = re.sub(r"(?i)(apikey=)[^&\s\"<>]+", r"\1REDACTED", detail)
    lower = detail.lower()
    retry_after = next(
        (str(v) for k, v in headers.items() if k.lower() == "retry-after"), None
    )

    if status >= 500:
        action = (
            "FMP is temporarily unavailable. Check https://status.financialmodelingprep.com "
            "and try again later. If the failure persists, contact FMP support with "
            "the endpoint and HTTP status."
        )
    elif status == 429 or any(
        phrase in lower
        for phrase in (
            "limit reach",
            "rate limit",
            "too many requests",
            "bandwidth",
            "daily limit",
            "call limit",
        )
    ):
        if "bandwidth" in lower:
            action = (
                "FMP bandwidth allowance exhausted. Check 30-day bandwidth usage in the FMP Dashboard. "
                "Request shorter date ranges and refresh less often; capacity returns as older usage "
                "leaves the rolling 30-day window. Additional bandwidth is available through FMP."
            )
        elif "daily" in lower:
            action = (
                "FMP daily request allowance exhausted. Check daily usage in the FMP Dashboard "
                "and wait for calls to become available. Reduce repeated requests; "
                "FMP does not publish a fixed reset time for every account."
            )
        elif status == 429 or "rate limit" in lower or "too many requests" in lower:
            action = (
                "FMP request limit reached: requests are arriving too quickly. "
                "Pause requests, reduce concurrency and refresh frequency, then retry."
            )
        else:
            action = (
                "FMP request limit reached. Check daily calls and 30-day bandwidth usage "
                "in the FMP Dashboard to identify the exhausted allowance."
            )
        if retry_after:
            action += f" Retry after {retry_after}{' seconds' if retry_after.isdigit() else ''}."
    elif status == 401 or "invalid api key" in lower:
        raise UnauthorizedError(
            f"{prefix} Set a valid FMP_API_KEY or fmp_api_key in OpenBB credentials."
            + (
                f" FMP: {detail[:1000]}"
                if detail and not detail.startswith("<")
                else ""
            )
        )
    elif status == 402 or any(
        phrase in lower
        for phrase in (
            "subscription",
            "upgrade",
            "premium",
            "exclusive endpoint",
            "special endpoint",
        )
    ):
        raise UnauthorizedError(
            f"{prefix} Your FMP subscription does not grant access to this endpoint or parameter."
            " Check your plan's endpoint access."
            + (
                f" FMP: {detail[:1000]}"
                if detail and not detail.startswith("<")
                else ""
            )
        )
    elif status == 403 or "unauthorized" in lower:
        raise UnauthorizedError(
            f"{prefix} FMP denied access. Verify the active key in the FMP Dashboard "
            "and check the Market Data tab for endpoint access."
            + (
                f" FMP: {detail[:1000]}"
                if detail and not detail.startswith("<")
                else ""
            )
        )
    elif status == 404:
        action = (
            "FMP endpoint not found. Update openbb-fmp; if it persists, "
            "report the failing command and endpoint."
        )
    elif status == 400:
        action = "Check the request parameters."
    else:
        action = (
            "Check the reported FMP error. If it persists, contact FMP support "
            "with the endpoint, HTTP status, and error message."
        )

    # HTML gateway responses are not useful error details.
    if detail and not detail.startswith("<"):
        action += f" FMP: {detail[:1000]}"
    raise OpenBBError(f"{prefix} {action}")
