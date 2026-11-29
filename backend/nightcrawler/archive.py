"""Private GitHub archive. Only the authenticated owner's bound repository is used."""

import base64
import re
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

import httpx

from .providers import ProviderError

MAX_FILE_BYTES = 1_000_000
COMMIT_PATTERN = r"[0-9a-f]{40}"
RESERVED_PARTS = {"", ".", "..", ".git", ".github", ".gitmodules"}


class ArchiveRegistry:
    """Persist creation intent before calling GitHub and bind its immutable repo ID."""

    def __init__(self, path: Path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS archives (
                    owner_id INTEGER PRIMARY KEY,
                    creation_nonce TEXT NOT NULL,
                    repository_id INTEGER UNIQUE
                )
            """)

    def lookup(self, owner_id: int, *, reserve: bool):
        with closing(sqlite3.connect(self.path)) as db, db:
            if reserve:
                db.execute(
                    "INSERT OR IGNORE INTO archives VALUES (?, ?, NULL)",
                    (owner_id, secrets.token_urlsafe(24)),
                )
            return db.execute(
                "SELECT creation_nonce, repository_id FROM archives WHERE owner_id = ?",
                (owner_id,),
            ).fetchone()

    def bind(self, owner_id: int, repository_id: int):
        with closing(sqlite3.connect(self.path)) as db, db:
            updated = db.execute(
                "UPDATE archives SET repository_id = ? WHERE owner_id = ? "
                "AND (repository_id IS NULL OR repository_id = ?)",
                (repository_id, owner_id, repository_id),
            )
            if not updated.rowcount:
                raise ProviderError(409, "The archive repository identity changed.")


class GitHubArchive:
    repository_name = "nightcrawler-archive"

    def __init__(self, registry: ArchiveRegistry, transport=None):
        self.registry = registry
        self.transport = transport

    def _client(self, token):
        return httpx.AsyncClient(
            base_url="https://api.github.com",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            timeout=15,
            follow_redirects=False,
            trust_env=False,
            transport=self.transport,
        )

    async def _request(self, client, method, path, **kwargs):
        try:
            response = await client.request(method, path, **kwargs)
        except httpx.HTTPError:
            raise ProviderError(503, "GitHub request failed. Retry the same archive operation.") from None
        if response.status_code == 401:
            raise ProviderError(401, "GitHub access expired or was revoked. Reconnect GitHub in ChatGPT.")
        if response.status_code == 429 or (
            response.status_code == 403 and (
                response.headers.get("x-ratelimit-remaining") == "0" or "retry-after" in response.headers
            )
        ):
            raise ProviderError(503, "GitHub is limiting requests. Try the same operation later.")
        if response.status_code == 403:
            raise ProviderError(403, "GitHub denied this archive operation. Review your GitHub access.")
        return response

    def _json(self, response, allowed=(200,)):
        if response.status_code not in allowed:
            raise ProviderError(502, "GitHub could not complete the archive operation.")
        try:
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError()
            return data
        except ValueError:
            raise ProviderError(502, "GitHub returned an invalid response.") from None

    def _sha(self, value):
        if not isinstance(value, str) or not re.fullmatch(COMMIT_PATTERN, value):
            raise ProviderError(502, "GitHub returned an invalid file or commit identity.")
        return value

    def _contents(self, data):
        try:
            content = data["content"]
            if (data["encoding"] != "base64" or data["type"] != "file"
                    or not isinstance(content, str) or len(content) > 1_400_000):
                raise ValueError()
            decoded = base64.b64decode("".join(content.split()), validate=True)
            if len(decoded) > MAX_FILE_BYTES:
                raise ValueError()
            return decoded
        except (KeyError, TypeError, ValueError):
            raise ProviderError(502, "GitHub returned invalid file contents or a file over 1 MB.") from None

    def _file_path(self, path):
        if (not isinstance(path, str) or not re.fullmatch(r"[A-Za-z0-9_./-]{1,200}", path)
                or any(part.lower() in RESERVED_PARTS for part in path.split("/"))):
            raise ProviderError(422, "Use a relative archive file path without special directories.")
        return "/contents/" + quote(path, safe="/")

    async def verify_oauth_user(self, token: str):
        async with self._client(token) as client:
            response = await self._request(client, "GET", "/user")
            scopes = {scope.strip() for scope in response.headers.get("x-oauth-scopes", "").split(",")}
            if "repo" not in scopes and response.status_code == 200:
                raise ProviderError(403, "GitHub did not grant repository access.")
            return self._identity(self._json(response))[1]

    def _identity(self, user):
        owner, owner_id = user.get("login"), user.get("id")
        if (not isinstance(owner, str) or not re.fullmatch(r"[A-Za-z0-9-]+", owner)
                or type(owner_id) is not int or owner_id <= 0):
            raise ProviderError(502, "GitHub identity verification failed.")
        return owner, owner_id

    async def _repository(self, client, *, create):
        user = self._json(await self._request(client, "GET", "/user"))
        owner, owner_id = self._identity(user)
        reservation = self.registry.lookup(owner_id, reserve=create)
        if reservation is None:
            raise ProviderError(404, "Set up your private NightCrawler archive first.")
        nonce, bound_id = reservation
        repo_path = f"/repos/{owner}/{self.repository_name}"
        description = f"NightCrawler private document archive | {nonce}"
        response = await self._request(client, "GET", repo_path)
        created = False
        if response.status_code == 404 and bound_id is None and create:
            response = await self._request(client, "POST", "/user/repos", json={
                "name": self.repository_name, "private": True, "auto_init": True,
                "description": description,
            })
            created = response.status_code == 201
            if response.status_code == 422:
                response = await self._request(client, "GET", repo_path)
        if response.status_code in (301, 302, 307, 308, 404) and bound_id is not None:
            raise ProviderError(409, "The original archive is unavailable. Restore its private repository and name in GitHub.")
        if response.status_code == 404 and not create:
            raise ProviderError(404, "Set up your private NightCrawler archive first.")
        repo = self._json(response, (200, 201))
        repository_id = self._verify_repo(repo, owner_id)
        if bound_id is None:
            if repo.get("description") != description:
                raise ProviderError(409, "The name nightcrawler-archive belongs to another repository. Rename that repository in GitHub to free the name.")
            if not create:
                raise ProviderError(404, "Finish setting up your private NightCrawler archive first.")
            self.registry.bind(owner_id, repository_id)
        elif repository_id != bound_id:
            raise ProviderError(409, "The repository at nightcrawler-archive is a different repository. Restore the original archive in GitHub.")
        return owner, f"/repositories/{repository_id}", repo, created

    def _verify_repo(self, repo, owner_id):
        repo_owner, repository_id = repo.get("owner"), repo.get("id")
        if (repo.get("private") is not True or not isinstance(repo_owner, dict)
                or type(repo_owner.get("id")) is not int or repo_owner["id"] != owner_id
                or repo.get("name") != self.repository_name
                or type(repository_id) is not int or repository_id <= 0):
            raise ProviderError(409, "The repository name is occupied or archive ownership or privacy could not be verified.")
        return repository_id

    async def _verify_current_repo(self, client, repo_path, repo):
        response = await self._request(client, "GET", repo_path)
        if response.status_code == 404:
            raise ProviderError(409, "The original archive is unavailable. Restore it in GitHub.")
        current_id = self._verify_repo(self._json(response), repo["owner"]["id"])
        if current_id != repo["id"]:
            raise ProviderError(409, "The archive repository identity changed.")

    async def setup(self, token: str):
        async with self._client(token) as client:
            owner, _, repo, created = await self._repository(client, create=True)
            return {**self._repo_result(owner, repo["id"]), "created": created}

    async def save(self, token: str, path: str, content: bytes):
        suffix = self._file_path(path)
        if not isinstance(content, bytes) or len(content) > MAX_FILE_BYTES:
            raise ProviderError(422, "Archive files must be bytes and at most 1 MB.")
        async with self._client(token) as client:
            owner, repo_path, repo, _ = await self._repository(client, create=True)
            branch = repo.get("default_branch")
            if not isinstance(branch, str) or not branch:
                raise ProviderError(502, "GitHub returned no default branch.")
            file_path = repo_path + suffix
            for _ in range(3):
                response = await self._request(client, "GET", repo_path + "/commits/" + quote(branch, safe=""))
                head = None if response.status_code in (404, 409) else self._sha(self._json(response).get("sha"))
                existing = await self._request(client, "GET", file_path, params={"ref": head or branch})
                payload = {
                    "message": f"Save NightCrawler archive file {path}",
                    "branch": branch,
                    "content": base64.b64encode(content).decode("ascii"),
                }
                if existing.status_code == 200:
                    data = self._json(existing)
                    payload["sha"] = self._sha(data.get("sha"))
                    if head and self._contents(data) == content:
                        return {**self._file_result(owner, repo["id"], path, head), "changed": False}
                elif existing.status_code != 404:
                    self._json(existing)
                await self._verify_current_repo(client, repo_path, repo)
                written = await self._request(client, "PUT", file_path, json=payload)
                if written.status_code in (409, 422):
                    continue
                commit_data = self._json(written, (200, 201)).get("commit")
                commit = self._sha(commit_data.get("sha") if isinstance(commit_data, dict) else None)
                if await self._read_contents(client, file_path, commit) != content:
                    raise ProviderError(502, "Saved file did not match the requested bytes.")
                return {**self._file_result(owner, repo["id"], path, commit), "changed": True}
        raise ProviderError(409, "GitHub did not accept the update. Retry the same operation.")

    async def _read_contents(self, client, file_path, commit):
        response = await self._request(client, "GET", file_path, params={"ref": commit})
        if response.status_code == 404:
            raise ProviderError(404, "That file version was not found in your private archive.")
        return self._contents(self._json(response))

    async def read(self, token: str, path: str, commit_sha: str):
        suffix = self._file_path(path)
        if not isinstance(commit_sha, str) or not re.fullmatch(COMMIT_PATTERN, commit_sha):
            raise ProviderError(422, "Provide the full 40-character commit SHA returned by NightCrawler.")
        async with self._client(token) as client:
            owner, repo_path, repo, _ = await self._repository(client, create=False)
            content = await self._read_contents(client, repo_path + suffix, commit_sha)
            await self._verify_current_repo(client, repo_path, repo)
            return self._file_result(owner, repo["id"], path, commit_sha), content

    def _repo_result(self, owner, repository_id):
        return {"repository_id": repository_id, "private": True,
                "repository_url": f"https://github.com/{owner}/{self.repository_name}"}

    def _file_result(self, owner, repository_id, path, commit):
        result = self._repo_result(owner, repository_id)
        return {**result, "path": path, "commit_sha": commit,
                "url": f"{result['repository_url']}/blob/{commit}/{quote(path, safe='/')}"}
