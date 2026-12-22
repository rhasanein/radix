"""The results server: what it stores, what it refuses, and sending twice."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", str(tmp_path / "results.db"))
    main.setup()
    return TestClient(main.app)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
