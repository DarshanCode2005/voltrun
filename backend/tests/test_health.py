from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.db import get_session
from app.main import app


@pytest.mark.asyncio
async def test_health_ok():
    async def fake_session():
        mock = MagicMock()
        mock.execute = AsyncMock(return_value=MagicMock())
        yield mock

    app.dependency_overrides[get_session] = fake_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/health")
    app.dependency_overrides.clear()
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
