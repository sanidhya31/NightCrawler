import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from nightcrawler.app import create_app
from nightcrawler.providers import ProviderError
from nightcrawler.store import Store, digest

ADMIN = "test-admin-" + "a" * 40


class FakeApify:
    async def verify(self, token):
        if token == "invalid-token":
            raise ProviderError(422, "Apify rejected this credential. Reconnect the account.")
        if token == "unavailable-token":
            raise ProviderError(503, "Apify is unavailable. Try again later.")
        return "account-" + digest(token)


@pytest.fixture
def setup(tmp_path):
    key = Fernet.generate_key().decode()
    store = Store(tmp_path / "state.sqlite3", key)
    client = TestClient(create_app(store, ADMIN, FakeApify()))
    return store, client, key


def headers(token):
    return {"Authorization": "Bearer " + token}


def new_user(client):
    invite = client.post("/v1/admin/invitations", headers=headers(ADMIN)).json()["invitation"]
    response = client.post("/v1/onboarding/activate", json={"invitation": invite})
    assert response.status_code == 201
    return response.json()


def connect(client, user, token="valid-token"):
    return client.post(f'/v1/admin/users/{user["user_id"]}/connections/apify',
                       headers=headers(ADMIN), json={"token": token})


def test_admin_and_user_routes_reject_anonymous(setup):
    _, client, _ = setup
    assert client.post("/v1/admin/invitations").status_code == 401
    assert client.get("/v1/onboarding").status_code == 401
    assert client.get("/v1/onboarding", headers=headers(ADMIN)).status_code == 401
    assert client.post("/v1/admin/invitations", headers=headers("wrong")).status_code == 403


def test_invitation_is_single_use_and_expires(setup):
    store, client, _ = setup
    invitation = store.invite()
    assert client.post("/v1/onboarding/activate", json={"invitation": invitation}).status_code == 201
    assert client.post("/v1/onboarding/activate", json={"invitation": invitation}).status_code == 400
    assert client.post("/v1/onboarding/activate", json={"invitation": store.invite(-1)}).status_code == 400


def test_concurrent_invitation_claim_has_one_winner(setup):
    store, _, _ = setup
    invitation = store.invite()
    def activate(_):
        try:
            store.activate(invitation)
            return True
        except ValueError:
            return False
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(activate, range(4))) == 1


def test_progress_survives_restart_and_is_tenant_scoped(setup):
    store, client, key = setup
    alice, bob = new_user(client), new_user(client)
    assert connect(client, alice).status_code == 200
    reopened = TestClient(create_app(Store(store.path, key), ADMIN, FakeApify()))
    a = reopened.get("/v1/onboarding", headers=headers(alice["access_token"])).json()
    b = reopened.get("/v1/onboarding", headers=headers(bob["access_token"])).json()
    assert a["steps"][0]["status"] == "verified"
    assert b["steps"][0]["status"] == "connection_required"
    assert a["ready"] is False  # A verified credential isn't a completed installation.
    assert "valid-token" not in str(a)
    assert store.secret(alice["user_id"], "apify") == "valid-token"
    assert store.secret(bob["user_id"], "apify") is None


def test_credentials_and_sessions_are_not_plaintext(setup):
    store, client, _ = setup
    user = new_user(client)
    connect(client, user, "unique-private-secret")
    data = store.path.read_bytes()
    assert b"unique-private-secret" not in data
    assert user["access_token"].encode() not in data
    assert (store.path.stat().st_mode & 0o777) == 0o600


def test_user_cannot_assign_credentials_or_disconnect_other_user(setup):
    store, client, _ = setup
    alice, bob = new_user(client), new_user(client)
    connect(client, alice)
    response = client.post(f'/v1/admin/users/{alice["user_id"]}/connections/apify',
                          headers=headers(bob["access_token"]), json={"token": "stolen-token"})
    assert response.status_code == 403
    assert client.delete("/v1/connections/apify", headers=headers(bob["access_token"])).status_code == 204
    assert store.secret(alice["user_id"], "apify") == "valid-token"


def test_same_apify_account_cannot_be_assigned_to_two_users(setup):
    _, client, _ = setup
    a, b = new_user(client), new_user(client)
    assert connect(client, a).status_code == 200
    assert connect(client, b).status_code == 409


@pytest.mark.parametrize("token,code", [("invalid-token", 422), ("unavailable-token", 503)])
def test_provider_failure_preserves_previous_connection(setup, token, code):
    store, client, _ = setup
    user = new_user(client)
    connect(client, user)
    assert connect(client, user, token).status_code == code
    assert store.secret(user["user_id"], "apify") == "valid-token"


def test_secret_validation_never_echoes_input(setup):
    _, client, _ = setup
    user = new_user(client)
    secret = "sensitive-value" * 400
    response = connect(client, user, secret)
    assert response.status_code == 422
    assert "sensitive-value" not in response.text
    assert response.headers["cache-control"] == "no-store"


def test_disconnect_and_logout(setup):
    store, client, _ = setup
    user = new_user(client)
    connect(client, user)
    auth = headers(user["access_token"])
    assert client.delete("/v1/connections/apify", headers=auth).status_code == 204
    assert store.secret(user["user_id"], "apify") is None
    assert client.post("/v1/logout", headers=auth).status_code == 204
    assert client.get("/v1/onboarding", headers=auth).status_code == 401


def test_expired_session(setup):
    store, client, _ = setup
    user = new_user(client)
    with store.db() as db:
        db.execute("UPDATE sessions SET expires=0 WHERE hash=?", (digest(user["access_token"]),))
    assert client.get("/v1/onboarding", headers=headers(user["access_token"])).status_code == 401


def test_swapped_ciphertext_is_rejected(setup):
    store, client, _ = setup
    a, b = new_user(client), new_user(client)
    connect(client, a, "alice-secret")
    connect(client, b, "bob-secret")
    with store.db() as db:
        blob = db.execute("SELECT secret FROM connections WHERE user_id=?", (a["user_id"],)).fetchone()[0]
        db.execute("UPDATE connections SET secret=? WHERE user_id=?", (blob, b["user_id"]))
    with pytest.raises(ValueError, match="owner mismatch"):
        store.secret(b["user_id"], "apify")


def test_startup_requires_secrets(tmp_path, monkeypatch):
    monkeypatch.delenv("NIGHTCRAWLER_ADMIN_TOKEN", raising=False)
    monkeypatch.delenv("NIGHTCRAWLER_ENCRYPTION_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ADMIN_TOKEN"):
        create_app()
    with pytest.raises(RuntimeError, match="ENCRYPTION_KEY"):
        create_app(admin_token=ADMIN)
