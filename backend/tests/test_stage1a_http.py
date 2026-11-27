"""Exercise an ordinary HTTP client's session after restarting NightCrawler."""
from types import SimpleNamespace

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from nightcrawler import store
from nightcrawler.app import create_app


def test_restart_and_expiry_keep_connections_scoped(tmp_path, monkeypatch):
    admin = "test-administrator-" + "x" * 32
    started = 2_000_000_000
    now = started
    monkeypatch.setattr(store, "time", SimpleNamespace(time=lambda: now))
    monkeypatch.setenv("NIGHTCRAWLER_DB", str(tmp_path / "onboarding.db"))
    monkeypatch.setenv("NIGHTCRAWLER_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("NIGHTCRAWLER_ADMIN_TOKEN", admin)

    def activate(client):
        issued = client.post("/v1/admin/invitations", headers={"Authorization": f"Bearer {admin}"})
        assert issued.status_code == 201
        assert issued.headers["cache-control"] == "no-store"
        invitation = issued.json()["invitation"]
        response = client.post("/v1/onboarding/activate", json={"invitation": invitation})
        assert response.status_code == 201
        assert response.headers["cache-control"] == "no-store"
        assert invitation not in response.text
        return response.json()

    with TestClient(create_app()) as client:
        first = activate(client)
        now += 60
        second = activate(client)

    now = started + first["expires_in"]
    with TestClient(create_app()) as resumed:
        expired = {"Authorization": "Bearer " + first["access_token"]}
        denied = resumed.delete("/v1/connections/apify", headers=expired)
        assert denied.status_code == 401
        assert first["access_token"] not in denied.text
        active = {"Authorization": "Bearer " + second["access_token"]}
        status = resumed.get("/v1/onboarding", headers=active)
        assert status.status_code == 200
        assert status.json()["user_id"] == second["user_id"]
        assert first["user_id"] not in status.text
        assert second["access_token"] not in status.text
