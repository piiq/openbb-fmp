"""Interpret FMP authentication, subscription, quota, and request failures."""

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
    """Validate JSON responses and FMP error envelopes, including HTTP 200 errors."""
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
        raise OpenBBError("FMP returned an invalid JSON response. Try again later.")

    detail = str(message or (data if isinstance(data, str) else "")).strip()
    key = parse_qs(urlsplit(url).query).get("apikey", [""])[0]
    if key:
        detail = detail.replace(key, "REDACTED")
    detail = re.sub(r"(?i)(apikey=)[^&\s\"<>]+", r"\1REDACTED", detail)
    lower = detail.lower()
    prefix = f"FMP request failed (HTTP {status})."
    retry_after = next(
        (str(v) for k, v in headers.items() if k.lower() == "retry-after"), None
    )

    if status >= 500:
        action = "FMP is temporarily unavailable. Try again later."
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
            action = "FMP bandwidth allowance exhausted. Check your plan's rolling allowance."
        elif "daily" in lower:
            action = "FMP daily request allowance exhausted. Wait for the daily reset or change your plan."
        else:
            action = "FMP request limit reached. Wait for your allowance to reset or check your plan's limits."
        if retry_after:
            action += f" Retry after {retry_after}{' seconds' if retry_after.isdigit() else ''}."
    elif status == 401 or "invalid api key" in lower:
        raise UnauthorizedError(
            f"{prefix} Set a valid FMP_API_KEY or fmp_api_key in OpenBB credentials."
        )
    elif status in (402, 403) or any(
        phrase in lower
        for phrase in (
            "subscription",
            "upgrade",
            "premium",
            "exclusive endpoint",
            "special endpoint",
            "unauthorized",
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
    elif status == 404:
        action = "FMP endpoint not found. Check the endpoint and update openbb-fmp."
    elif status == 400:
        action = "Check the request parameters."
    else:
        action = "Check the FMP response and request parameters."

    # HTML gateway responses are not useful error details.
    if detail and not detail.startswith("<"):
        action += f" FMP: {detail[:1000]}"
    raise OpenBBError(f"{prefix} {action}")
