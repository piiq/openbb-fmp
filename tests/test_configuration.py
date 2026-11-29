"""Extension lookups under nondefault OpenBB API settings."""

import subprocess
import sys
from textwrap import dedent


def test_lookup_routes_follow_api_version(tmp_path):
    script = dedent("""
        import sys
        from copy import deepcopy
        from pathlib import Path
        from unittest.mock import AsyncMock, patch

        with patch("pathlib.Path.home", return_value=Path(sys.argv[1])):
            from openbb_core.app.service.system_service import SystemService
            SystemService(api_settings={"version": "2"})

            from fastapi.testclient import TestClient
            from openbb_core.api.rest_api import app
            from openbb_platform_api.utils.widgets import build_json
            from openbb_fmp import parameters

            schema = app.openapi()
            widgets = build_json(deepcopy(schema), [])
            lookups = [
                param["optionsEndpoint"]
                for widget in widgets.values()
                for param in widget.get("params", [])
                if "/fmp/options/" in param.get("optionsEndpoint", "")
            ]
            assert lookups
            for endpoint in lookups:
                assert endpoint.startswith("/api/v2/fmp/options/"), endpoint
                assert endpoint in schema["paths"], endpoint

            with patch.object(parameters, "_reference", AsyncMock(
                return_value=[{"sector": "Technology"}]
            )), TestClient(app) as client:
                response = client.get("/api/v2/fmp/options/sectors")
            assert response.status_code == 200, response.text
            assert response.json() == [{"label": "Technology", "value": "Technology"}]
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
