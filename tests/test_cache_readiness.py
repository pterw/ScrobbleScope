from types import SimpleNamespace

import pytest

from scrobblescope import cache
from scrobblescope.routes import api


@pytest.mark.parametrize("failure", [None, "no-connection", "missing-table"])
def test_cache_readiness_contract(client, monkeypatch, caplog, failure):
    queries = []
    closed = []
    opened = []
    secret = "postgresql://secret-password@private.internal/database"

    async def fetch(query):
        queries.append(query)
        if failure == "missing-table" and "original_release_cache" in query:
            raise RuntimeError(secret)
        return []

    async def connect():
        opened.append(True)
        if failure == "no-connection":
            return None
        return SimpleNamespace(fetch=fetch, terminate=lambda: closed.append(True))

    monkeypatch.setattr(cache, "get_db_connection", connect)
    monkeypatch.setattr(api, "_cache_probe_expires_at", 0.0)
    monkeypatch.setattr(api, "_cache_probe_result", False)
    ready = failure is None
    for _ in range(2):
        response = client.get("/health/cache")
        assert response.status_code == (200 if ready else 503)
        assert response.get_json() == {"ready": ready}
        assert response.headers["Cache-Control"] == "no-store"
        assert secret not in response.get_data(as_text=True)
    assert opened == [True]
    assert secret not in caplog.text
    if failure == "no-connection":
        assert queries == closed == []
    else:
        assert len(queries) == 2 and closed == [True]
        for query, table in zip(
            queries, ("spotify_cache", "original_release_cache"), strict=True
        ):
            assert query.startswith("SELECT ")
            assert f" FROM {table} " in query and query.endswith(" LIMIT 0")
