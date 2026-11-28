"""Ensure echoed credentials are removed from recorded responses."""

from tests.conftest import redact_response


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
