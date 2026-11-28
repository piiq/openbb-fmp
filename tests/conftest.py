"""Replay HTTP recordings, or explicitly refresh them with local credentials."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest
import vcr

_test_directory = TemporaryDirectory(prefix="openbb-fmp-tests-")
_home_patch = patch("pathlib.Path.home", return_value=Path(_test_directory.name))
_credential_patch = None
_recording_key = ""


def pytest_addoption(parser):
    """Require an explicit option before making live FMP requests."""
    parser.addoption(
        "--record-http",
        action="store_true",
        help="Refresh FMP cassettes with live requests.",
    )


def pytest_configure(config):
    """Read recording credentials before isolating OpenBB settings."""
    global _credential_patch, _recording_key
    if config.getoption("--record-http"):
        settings = Path.home() / ".openbb_platform/user_settings.json"
        data = json.loads(settings.read_text()) if settings.exists() else {}
        _recording_key = os.getenv("FMP_API_KEY") or data.get("credentials", {}).get(
            "fmp_api_key", ""
        )
        if not _recording_key:
            raise pytest.UsageError(
                "Recording requires FMP_API_KEY or fmp_api_key in OpenBB user_settings.json."
            )
    _credential_patch = patch.dict(
        os.environ, {"FMP_API_KEY": _recording_key or "MOCK_API_KEY"}
    )
    _home_patch.start()
    _credential_patch.start()


def pytest_unconfigure():
    """Restore paths and credentials after the test session."""
    if _credential_patch is not None:
        _credential_patch.stop()
    _home_patch.stop()
    _test_directory.cleanup()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Expose test success to the recording fixture."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call":
        item.call_passed = report.passed


def redact_response(value, secret):
    """Remove a credential echoed in response headers or payloads."""
    if isinstance(value, str):
        return value.replace(secret, "MOCK_API_KEY")
    if isinstance(value, bytes):
        return value.replace(secret.encode(), b"MOCK_API_KEY")
    if isinstance(value, dict):
        return {key: redact_response(item, secret) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_response(item, secret) for item in value]
    return value


def recording_vcr(config, secret):
    """Decode compressed responses before filtering echoed credentials."""
    config = config.copy()
    original_filter = config.pop("before_record_response", lambda response: response)

    def filter_response(response):
        response = original_filter(response)
        if response is None:
            return None
        response = redact_response(response, secret)
        body = response["body"]["string"]
        length = len(body.encode() if isinstance(body, str) else body)
        for header in response["headers"]:
            if header.lower() == "content-length":
                response["headers"][header] = [str(length)]
        return response

    return vcr.VCR(
        record_mode="all",
        decode_compressed_response=True,
        before_record_response=filter_response,
        **config,
    )


@pytest.fixture(autouse=True)
def replay_http(request, monkeypatch):
    """Refresh successful recordings; replay by default."""
    if request.node.get_closest_marker("record_http") is None:
        yield
        return
    cassette = (
        Path(__file__).parent
        / "record/http/test_fmp_fetchers"
        / f"{request.node.name}_urllib3_v2.yaml"
    )
    recording = request.config.getoption("--record-http")
    config = request.getfixturevalue("vcr_config").copy()
    target = cassette
    if recording:
        monkeypatch.setitem(
            request.module.test_credentials, "fmp_api_key", _recording_key
        )
        target = request.getfixturevalue("tmp_path") / cassette.name
    recorder = (
        recording_vcr(config, _recording_key)
        if recording
        else vcr.VCR(record_mode="none", **config)
    )
    with recorder.use_cassette(str(target)):
        yield
    if recording and getattr(request.node, "call_passed", False):
        cassette.write_bytes(target.read_bytes())


@pytest.fixture
def quote_recording():
    cassette = (
        Path(__file__).parent
        / "record/http/test_fmp_fetchers"
        / "test_fmp_equity_quote_fetcher_urllib3_v2.yaml"
    )
    with vcr.VCR(
        record_mode="none",
        ignore_hosts=["fastapi", "testserver"],
        filter_query_parameters=[("apikey", "MOCK_API_KEY")],
    ).use_cassette(str(cassette)):
        yield
