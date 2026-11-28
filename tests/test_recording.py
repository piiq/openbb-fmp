"""Ensure echoed credentials are removed from recorded responses."""

import gzip

import requests
import vcr
import yaml
from vcr.request import Request

from tests.conftest import recording_vcr, redact_response


def test_redact_response():
    response = {
        "headers": {"Location": ["https://example.com?apikey=test-credential"]},
        "body": {"string": b'{"url": "?apikey=test-credential"}'},
        "status": {"code": 200},
    }
    redacted = redact_response(response, "test-credential")
    assert redacted["headers"]["Location"] == [
        "https://example.com?apikey=MOCK_API_KEY"
    ]
    assert redacted["body"]["string"] == b'{"url": "?apikey=MOCK_API_KEY"}'
    assert redacted["status"]["code"] == 200


def test_compressed_recording_redacts_key_and_replays(tmp_path):
    secret = "test-credential"
    url = f"https://example.com/quote?apikey={secret}"
    body = gzip.compress(f'{{"echo": "{secret}"}}'.encode())
    config = {"filter_query_parameters": [("apikey", "MOCK_API_KEY")]}
    path = str(tmp_path / "response.yaml")
    with recording_vcr(config, secret).use_cassette(path) as cassette:
        cassette.append(
            Request("GET", url, None, {}),
            {
                "body": {"string": body},
                "headers": {
                    "Content-Encoding": ["gzip"],
                    "Content-Length": [str(len(body))],
                },
                "status": {"code": 200, "message": "OK"},
            },
        )
    recorded = yaml.safe_load((tmp_path / "response.yaml").read_text())
    assert secret not in str(recorded)
    with vcr.VCR(record_mode="none", **config).use_cassette(path):
        response = requests.get(url, timeout=1)
    assert response.json() == {"echo": "MOCK_API_KEY"}
    assert int(response.headers["Content-Length"]) == len(response.content)
