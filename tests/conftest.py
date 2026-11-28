"""Replay the upstream HTTP cassettes without using personal credentials."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest
import vcr

_test_directory = TemporaryDirectory(prefix="openbb-fmp-tests-")
_credential_patch = patch.dict(os.environ, {"FMP_API_KEY": "MOCK_API_KEY"})
_home_patch = patch("pathlib.Path.home", return_value=Path(_test_directory.name))


def pytest_configure():
    """Keep OpenBB settings and generated files inside a temporary directory."""
    _home_patch.start()
    _credential_patch.start()


def pytest_unconfigure():
    """Restore the normal home path after the test session."""
    _credential_patch.stop()
    _home_patch.stop()
    _test_directory.cleanup()


@pytest.fixture(autouse=True)
def replay_http(request):
    """Replay existing recordings and prohibit recording new HTTP requests."""
    if request.node.get_closest_marker("record_http") is None:
        yield
        return
    cassette = (
        Path(__file__).parent
        / "record/http/test_fmp_fetchers"
        / f"{request.node.name}_urllib3_v2.yaml"
    )
    config = request.getfixturevalue("vcr_config")
    with vcr.VCR(record_mode="none", **config).use_cassette(str(cassette)):
        yield
