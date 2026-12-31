import json
from unittest.mock import patch

import pytest

from coveragent.data_sources import (
    APIDataSource,
    DataSourceManager,
    SourceContext,
    SourceIntegration,
)


class _Response:
    def __init__(self, payload):
        self.payload = payload
        self.headers = {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self, size=-1):
        return self.payload if size < 0 else self.payload[:size]


def test_api_source_extracts_redacted_json(monkeypatch):
    payload = json.dumps(
        {
            "request": {"status": "failed"},
            "response": {"token": "secret-token-value", "code": 503},
        }
    ).encode()
    monkeypatch.setenv("TEST_API_TOKEN", "Bearer abcdef")

    with patch(
        "coveragent.data_sources.urlopen",
        return_value=_Response(payload),
    ) as mocked_urlopen:
        source = APIDataSource(
            name="example",
            url="https://example.test/status",
            headers={"Authorization": "${TEST_API_TOKEN}"},
        )
        result = source.extract(SourceContext(source_file_name="app.py"))

    assert '"status": "failed"' in result
    assert '"token": "[REDACTED]"' in result
    assert '"code": 503' in result
    request = mocked_urlopen.call_args.args[0]
    assert request.headers["Authorization"] == "Bearer abcdef"


def test_data_source_manager_supports_custom_extension():
    class CustomSource(SourceIntegration):
        def extract(self, context):
            return '{"example": "ok"}'

    DataSourceManager.register_type("custom_test", CustomSource)
    source = DataSourceManager.create(
        {"name": "custom", "type": "custom_test"}
    )

    assert isinstance(source, CustomSource)
    assert source.extract(SourceContext()) == '{"example": "ok"}'


def test_collect_reports_failure_and_continues():
    result = DataSourceManager.collect(
        [{"name": "missing", "type": "unknown"}],
        SourceContext(source_file_name="app.py"),
    )

    assert "## External I/O Context" in result
    assert "missing" in result
    assert "Source unavailable" in result
    assert "Unknown data source type" in result
