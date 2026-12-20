"""openapi.json is committed so the catalog shows the API without calling the service.
After changing routes or schemas regenerate it: UPDATE_OPENAPI=1 uv run pytest tests/test_openapi.py
"""

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

FILE = Path(__file__).parent.parent / "openapi.json"


def test_openapi_json_matches_the_code(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()
    if os.environ.get("UPDATE_OPENAPI"):
        FILE.write_text(json.dumps(spec, indent=2) + "\n")
    assert json.loads(FILE.read_text()) == spec, "openapi.json is stale, see this file's docstring"
