"""Real local FastMCP OAuth/MCP HTTP handlers with simulated GitHub services."""

import asyncio
import base64
import hashlib
import re
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import httpx
import httpx2
from cryptography.fernet import Fernet
from starlette.testclient import TestClient

from nightcrawler.connector import CHATGPT_CALLBACK, MAX_MCP_BODY, Settings, create_app
from test_archive import GitHubFake

ORIGIN = "https://archive.example.test"
RESOURCE = ORIGIN + "/mcp"
VERIFIER = "n" * 43
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).decode().rstrip("=")
TOKEN_ALICE, TOKEN_BOB = "simulated-github-private-alice", "simulated-github-private-bob"
ALICE_MARKER = "NightCrawler simulated acceptance proof.\n"
PROTOCOL_HEADERS = {"Accept": "application/json, text/event-stream"}


class SimulatedGitHub:
    def __init__(self):
        self.users = {TOKEN_ALICE: GitHubFake(), TOKEN_BOB: GitHubFake()}
        self.users[TOKEN_ALICE].login = "alice"
        self.users[TOKEN_BOB].login = "bob"
        self.users[TOKEN_BOB].owner_id = 8
        self.users[TOKEN_BOB].repository_id = 43
        self.scopes = {TOKEN_ALICE: "repo", TOKEN_BOB: "repo"}
        self.codes = {}

    def api(self, request):
        assert request.url.host == "api.github.com"
        token = request.headers.get("authorization", "").removeprefix("Bearer ")
        if token not in self.scopes:
            return httpx.Response(401)
        response = self.users[token].respond(request)
        if request.url.path == "/user":
            response.headers["X-OAuth-Scopes"] = self.scopes[token]
        return response

    def exchange(self, request):
        assert request.method == "POST"
        assert str(request.url) == "https://github.com/login/oauth/access_token"
        data = parse_qs(request.content.decode())
        assert data["client_id"] == ["simulated-app"]
        assert data["client_secret"] == ["simulated-client-secret"]
        assert data["redirect_uri"] == [ORIGIN + "/auth/callback"]
        code = data["code"][0]
        token, expected_challenge = self.codes.pop(code)
        actual = base64.urlsafe_b64encode(
            hashlib.sha256(data["code_verifier"][0].encode()).digest()
        ).decode().rstrip("=")
        assert actual == expected_challenge
        return httpx2.Response(200, json={
            "access_token": token, "scope": self.scopes[token], "token_type": "bearer",
        })


def settings(tmp_path):
    return Settings(ORIGIN, tmp_path, "simulated-app", "simulated-client-secret",
                    b"s" * 32, Fernet.generate_key(), "challenge-123")


def client_for(configuration, github):
    return TestClient(create_app(configuration, github_transport=httpx.MockTransport(github.api)),
                      base_url=ORIGIN, follow_redirects=False)


def parameters(url):
    return {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}


def register(client, redirect=CHATGPT_CALLBACK):
    return client.post("/register", json={
        "redirect_uris": [redirect], "application_type": "web",
        "token_endpoint_auth_method": "none",
        "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
    })


def start_auth(client, client_id, **overrides):
    data = {"response_type": "code", "client_id": client_id, "redirect_uri": CHATGPT_CALLBACK,
            "code_challenge": CHALLENGE, "code_challenge_method": "S256", "scope": "archive",
            "state": "client-state", "resource": RESOURCE}
    return client.get("/authorize", params=data | overrides)


def consent(client, client_id):
    begun = start_auth(client, client_id)
    assert begun.status_code == 302, begun.text
    page = client.get(begun.headers["location"])
    assert page.status_code == 200, page.text
    hidden = dict(re.findall(r'name="([^"]+)"\s+value="([^"]+)"', page.text))
    accepted = client.post("/consent", data=hidden | {"action": "approve"})
    assert accepted.status_code in (302, 303), accepted.text
    upstream = accepted.headers["location"]
    assert upstream.startswith("https://github.com/login/oauth/authorize?")
    query = parameters(upstream)
    assert query["code_challenge_method"] == "S256"
    assert query["code_challenge"] != CHALLENGE
    assert query["scope"] == "repo"
    assert query["redirect_uri"] == ORIGIN + "/auth/callback"
    assert "resource" not in query
    return query


def token_request(client, client_id, code, **overrides):
    data = {"grant_type": "authorization_code", "client_id": client_id,
            "redirect_uri": CHATGPT_CALLBACK, "code": code,
            "code_verifier": VERIFIER, "resource": RESOURCE}
    return client.post("/token", data=data | overrides)


def authorize(client, github, upstream_token, suffix, client_id=None):
    if client_id is None:
        registration = register(client)
        assert registration.status_code == 201, registration.text
        client_id = registration.json()["client_id"]
    upstream = consent(client, client_id)
    code = "simulated-provider-code-" + suffix
    github.codes[code] = (upstream_token, upstream["code_challenge"])
    returned = client.get("/auth/callback", params={"state": upstream["state"], "code": code})
    assert returned.status_code == 302, returned.text
    callback = parameters(returned.headers["location"])
    assert callback["state"] == "client-state"
    assert callback["iss"] == client.get("/.well-known/oauth-authorization-server").json()["issuer"]
    wrong_verifier = token_request(client, client_id, callback["code"], code_verifier="m" * 43)
    assert wrong_verifier.json()["error"] == "invalid_grant"
    wrong_resource = token_request(client, client_id, callback["code"], resource="https://other.example/mcp")
    assert wrong_resource.status_code == 400 and wrong_resource.json()["error"] == "invalid_target"
    exchange = token_request(client, client_id, callback["code"])
    assert exchange.status_code == 200, exchange.text
    assert exchange.json()["scope"] == "archive"
    assert upstream_token not in exchange.text
    assert token_request(client, client_id, callback["code"]).json()["error"] == "invalid_grant"
    assert client.get("/auth/callback", params={
        "state": upstream["state"], "code": code,
    }).status_code >= 400
    return client_id, exchange.json()["access_token"]


def rpc(client, token, method, params=None):
    headers = PROTOCOL_HEADERS | ({"Authorization": f"Bearer {token}"} if token else {})
    return client.post("/mcp", headers=headers, json={
        "jsonrpc": "2.0", "id": 1, "method": method, "params": params or {},
    })


def call(client, token, name, **arguments):
    response = rpc(client, token, "tools/call", {"name": name, "arguments": arguments})
    assert response.status_code == 200, response.text
    assert TOKEN_ALICE not in response.text and TOKEN_BOB not in response.text
    return response.json()["result"]


def test_discovery_and_oauth_rejections(tmp_path):
    github = SimulatedGitHub()
    with client_for(settings(tmp_path), github) as client:
        assert client.get("/health").text == "ok"
        assert client.get("/.well-known/openai-apps-challenge").text == "challenge-123"
        assert all(client.get(page).status_code == 200 for page in ("/", "/privacy", "/support", "/terms"))
        assert "30 days" in client.get("/privacy").text
        anonymous = rpc(client, None, "tools/list")
        assert anonymous.status_code == 401
        assert "/.well-known/oauth-protected-resource/mcp" in anonymous.headers["www-authenticate"]
        metadata = client.get("/.well-known/oauth-protected-resource/mcp").json()
        assert metadata["resource"] == RESOURCE
        discovery = client.get("/.well-known/oauth-authorization-server").json()
        assert discovery["issuer"] == metadata["authorization_servers"][0]
        assert discovery["registration_endpoint"] == ORIGIN + "/register"
        assert discovery["code_challenge_methods_supported"] == ["S256"]
        assert discovery["authorization_response_iss_parameter_supported"] is True
        assert discovery["scopes_supported"] == ["archive"]
        assert register(client, "https://untrusted.example/callback").status_code == 400
        good_id = register(client).json()["client_id"]
        wrong_resource = start_auth(client, good_id, resource="https://other.example/mcp")
        assert parameters(wrong_resource.headers["location"])["error"] == "invalid_target"
        wrong_redirect = start_auth(client, good_id, redirect_uri="https://untrusted.example/callback")
        assert wrong_redirect.status_code == 400
        weak_pkce = start_auth(client, good_id, code_challenge_method="plain")
        assert weak_pkce.status_code == 400 or "error" in parameters(weak_pkce.headers["location"])
        assert client.get("/auth/callback", params={"state": "forged", "code": "forged"}).status_code >= 400
        assert rpc(client, TOKEN_ALICE, "tools/list").status_code == 401
        oversize = client.post("/mcp", headers=PROTOCOL_HEADERS, content=b"x" * (MAX_MCP_BODY + 1))
        assert oversize.status_code == 413


def test_two_grants_roundtrip_restart_deny_and_revoke(tmp_path, monkeypatch):
    github = SimulatedGitHub()
    configuration = settings(tmp_path)
    real_upstream_client = httpx2.AsyncClient

    def upstream_client(**kwargs):
        return real_upstream_client(transport=httpx2.MockTransport(github.exchange), **kwargs)

    with monkeypatch.context() as patches:
        patches.setattr("fastmcp.server.auth.oauth_proxy.upstream.httpx2.AsyncClient", upstream_client)
        with client_for(configuration, github) as client:
            alice_client, alice = authorize(client, github, TOKEN_ALICE, "alice")
            _, bob = authorize(client, github, TOKEN_BOB, "bob", client_id=alice_client)
            tools = rpc(client, alice, "tools/list").json()["result"]["tools"]
            assert {tool["name"] for tool in tools} == {"archive_setup", "archive_save", "archive_read"}
            assert all(tool["_meta"]["securitySchemes"] == [{"type": "oauth2", "scopes": ["archive"]}]
                       for tool in tools)
            setup = call(client, alice, "archive_setup")["structuredContent"]
            first = call(client, alice, "archive_save", path="proof.txt", content=ALICE_MARKER)["structuredContent"]
            assert setup["private"] and setup["created"] and first["changed"]
            assert setup["repository_url"] == "https://github.com/alice/nightcrawler-archive"
            assert first["repository_id"] == setup["repository_id"]
            bob_saved = call(client, bob, "archive_save", path="proof.txt", content="Bob's own file")["structuredContent"]
            assert bob_saved["repository_id"] != first["repository_id"]
            assert bob_saved["repository_url"] == "https://github.com/bob/nightcrawler-archive"
            assert call(client, bob, "archive_read", path="proof.txt",
                        commit_sha=first["commit_sha"])["isError"]
            assert call(client, bob, "archive_read", path="proof.txt",
                        commit_sha=first["commit_sha"], owner="alice")["isError"]

            denied = consent(client, alice_client)
            denied_callback = client.get("/auth/callback", params={
                "state": denied["state"], "error": "access_denied",
            })
            assert "access_denied" in denied_callback.text or "access_denied" in denied_callback.headers.get("location", "")
            assert github.users[TOKEN_BOB].creates == 1
            replay = client.get("/auth/callback", params={"state": denied["state"], "error": "access_denied"})
            assert replay.status_code == 400
            with monkeypatch.context() as clock:
                expired_at = time.time() + 31 * 24 * 60 * 60
                clock.setattr("fastmcp.server.auth.jwt_issuer.time", SimpleNamespace(time=lambda: expired_at))
                assert rpc(client, alice, "tools/list").status_code == 401

    persisted = b"".join(path.read_bytes() for path in tmp_path.rglob("*") if path.is_file())
    assert TOKEN_ALICE.encode() not in persisted and TOKEN_BOB.encode() not in persisted

    with client_for(configuration, github) as restarted:
        result = call(restarted, alice, "archive_read", path="proof.txt", commit_sha=first["commit_sha"])
        assert result["structuredContent"]["content"] == ALICE_MARKER
        repeated_setup = call(restarted, alice, "archive_setup")["structuredContent"]
        repeated_save = call(restarted, alice, "archive_save", path="proof.txt", content=ALICE_MARKER)["structuredContent"]
        assert not repeated_setup["created"] and not repeated_save["changed"]
        assert repeated_save["commit_sha"] == first["commit_sha"]
        assert github.users[TOKEN_ALICE].creates == github.users[TOKEN_ALICE].writes == 1
        another_client = register(restarted).json()["client_id"]
        cross_revoke = restarted.post("/revoke", data={"client_id": another_client, "token": bob})
        assert cross_revoke.status_code == 200 and rpc(restarted, bob, "tools/list").status_code == 200
        revoked = restarted.post("/revoke", data={"client_id": alice_client, "token": alice})
        assert revoked.status_code in (200, 204), revoked.text
        assert rpc(restarted, alice, "tools/list").status_code == 401
        assert rpc(restarted, bob, "tools/list").status_code == 200
        del github.scopes[TOKEN_BOB]
        assert rpc(restarted, bob, "tools/list").status_code == 401



def test_parallel_callbacks_only_issue_one_code(tmp_path, monkeypatch):
    github = SimulatedGitHub()
    real_upstream_client = httpx2.AsyncClient

    async def delayed_exchange(request):
        await asyncio.sleep(0.03)
        return github.exchange(request)

    def upstream_client(**kwargs):
        return real_upstream_client(transport=httpx2.MockTransport(delayed_exchange), **kwargs)

    monkeypatch.setattr("fastmcp.server.auth.oauth_proxy.upstream.httpx2.AsyncClient", upstream_client)
    with client_for(settings(tmp_path), github) as client:
        client_id = register(client).json()["client_id"]
        upstream = consent(client, client_id)
        first, second = "provider-code-1", "provider-code-2"
        github.codes[first] = (TOKEN_ALICE, upstream["code_challenge"])
        github.codes[second] = (TOKEN_BOB, upstream["code_challenge"])
        cookie_header = "; ".join(f"{key}={value}" for key, value in client.cookies.items())

        def callback(code):
            return client.get("/auth/callback", headers={"Cookie": cookie_header},
                              params={"state": upstream["state"], "code": code})

        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(callback, (first, second)))
        assert sorted(reply.status_code for reply in replies) == [302, 400]
        assert len(github.codes) == 1


def test_github_grant_without_repo_scope_cannot_be_exchanged(tmp_path, monkeypatch):
    github = SimulatedGitHub()
    github.scopes[TOKEN_ALICE] = "read:user"
    real_upstream_client = httpx2.AsyncClient

    def upstream_client(**kwargs):
        return real_upstream_client(transport=httpx2.MockTransport(github.exchange), **kwargs)

    monkeypatch.setattr("fastmcp.server.auth.oauth_proxy.upstream.httpx2.AsyncClient", upstream_client)
    with client_for(settings(tmp_path), github) as client:
        client_id = register(client).json()["client_id"]
        upstream = consent(client, client_id)
        github.codes["without-repo"] = (TOKEN_ALICE, upstream["code_challenge"])
        response = client.get("/auth/callback", params={"state": upstream["state"], "code": "without-repo"})
        code = parameters(response.headers["location"])["code"]
        exchange = token_request(client, client_id, code)
        assert exchange.json()["error"] == "invalid_grant"
        assert "access_token" not in exchange.json()
