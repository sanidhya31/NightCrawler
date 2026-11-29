"""Mocked GitHub API contract tests. These do not prove live OAuth or ChatGPT access."""

import asyncio
import base64
import hashlib
import json

import httpx
import pytest

from nightcrawler.archive import ArchiveRegistry, GitHubArchive
from nightcrawler.providers import ProviderError


class GitHubFake:
    def __init__(self):
        self.repo = None
        self.head = "a" * 40
        self.versions = {self.head: {}}
        self.creates = 0
        self.writes = 0
        self.conflict = False
        self.public_before_write = False
        self.create_race = False
        self.lost_reply = False
        self.lost_write_reply = False
        self.corrupt = False
        self.refs = []
        self.contents_calls = 0
        self.owner_id = 7
        self.repository_id = 42
        self.login = "tester"

    def respond(self, request):
        path = request.url.path
        if path == "/user":
            return httpx.Response(200, json={"id": self.owner_id, "login": self.login})
        if path == "/user/repos":
            payload = json.loads(request.content)
            assert payload["private"] is True and payload["auto_init"] is True
            self.creates += 1
            self.repo = {"id": self.repository_id, "owner": {"id": self.owner_id}, "private": True,
                         "name": "nightcrawler-archive", "default_branch": "main",
                         "description": payload["description"]}
            if self.lost_reply:
                raise httpx.ReadTimeout("ambiguous create with private-test-token")
            return httpx.Response(422) if self.create_race else httpx.Response(201, json=self.repo)
        if path == f"/repos/{self.login}/nightcrawler-archive":
            return httpx.Response(200, json=self.repo) if self.repo else httpx.Response(404)
        assert self.repo
        if path == f"/repositories/{self.repository_id}":
            if self.public_before_write:
                self.repo["private"] = False
            return httpx.Response(200, json=self.repo)
        assert path.startswith(f"/repositories/{self.repository_id}/")
        if "/commits/" in path:
            return httpx.Response(200, json={"sha": self.head})
        if "/contents/" in path:
            self.contents_calls += 1
            name = path.split("/contents/", 1)[1]
            if request.method == "PUT":
                if self.conflict:
                    self.conflict = False
                    return httpx.Response(409)
                self.writes += 1
                data = self.versions[self.head] | {name: json.loads(request.content)["content"]}
                self.head = hashlib.sha1(f"{self.repository_id}:{self.writes}".encode()).hexdigest()
                self.versions[self.head] = data
                if self.lost_write_reply:
                    raise httpx.ReadTimeout("lost write response")
                return httpx.Response(201, json={"commit": {"sha": self.head}})
            ref = request.url.params["ref"]
            self.refs.append(ref)
            data = self.versions.get(ref, {})
            if name not in data:
                return httpx.Response(404)
            return httpx.Response(200, json={"sha": hashlib.sha1(data[name].encode()).hexdigest(),
                                            "type": "file", "encoding": "base64",
                                            "content": "YmFk" if self.corrupt else data[name]})
        raise AssertionError(f"Unexpected GitHub request: {request.method} {path}")


@pytest.fixture
def registry(tmp_path):
    return tmp_path / "archives.sqlite3"


def archive(registry, fake):
    return GitHubArchive(ArchiveRegistry(registry), httpx.MockTransport(fake.respond))


def save(registry, fake, path="proof.txt", content=b"NightCrawler proof\n"):
    return asyncio.run(archive(registry, fake).save("private-test-token", path, content))


def test_mocked_create_exact_read_and_duplicate_safe_retry(registry):
    fake = GitHubFake()
    first_setup = asyncio.run(archive(registry, fake).setup("private-test-token"))
    first = save(registry, fake)
    second_setup = asyncio.run(archive(registry, fake).setup("private-test-token"))
    second = save(registry, fake)
    receipt, content = asyncio.run(archive(registry, fake).read("private-test-token", "proof.txt", fake.head))
    assert first_setup["created"] is True and second_setup["created"] is False
    assert first["changed"] is True and second["changed"] is False
    assert first["commit_sha"] == second["commit_sha"] == receipt["commit_sha"] == fake.head
    assert first["repository_id"] == second["repository_id"] == receipt["repository_id"] == 42
    assert content == b"NightCrawler proof\n"
    assert fake.creates == fake.writes == 1
    assert fake.refs[-1] == fake.head
    assert "private-test-token" not in json.dumps(first)


def test_mocked_reads_historical_version_after_update(registry):
    fake = GitHubFake()
    first = save(registry, fake)
    second = save(registry, fake, content=b"updated")
    _, original = asyncio.run(archive(registry, fake).read("private-test-token", "proof.txt", first["commit_sha"]))
    assert original == b"NightCrawler proof\n"
    assert second["commit_sha"] != first["commit_sha"]


def test_mocked_conflict_retries_same_file(registry):
    fake = GitHubFake()
    fake.conflict = True
    assert save(registry, fake)["changed"]
    assert fake.creates == fake.writes == 1


@pytest.mark.parametrize("field,value", [("private", False), ("owner", {"id": 99}), ("owner", []), ("id", 43)])
def test_mocked_rejects_public_other_owner_or_replaced_repository(registry, field, value):
    fake = GitHubFake()
    first = save(registry, fake)
    fake.repo[field] = value
    contents_calls = fake.contents_calls
    with pytest.raises(ProviderError, match="repository|ownership"):
        save(registry, fake)
    with pytest.raises(ProviderError, match="repository|ownership"):
        asyncio.run(archive(registry, fake).read("private-test-token", "proof.txt", first["commit_sha"]))
    assert fake.contents_calls == contents_calls
    assert fake.writes == 1


def test_mocked_unrelated_same_name_is_untouched(registry):
    fake = GitHubFake()
    fake.repo = {"id": 42, "owner": {"id": 7}, "private": True,
                 "name": "nightcrawler-archive", "default_branch": "main",
                 "description": "NightCrawler private document archive"}
    with pytest.raises(ProviderError, match="belongs to another repository"):
        save(registry, fake)
    assert fake.creates == fake.contents_calls == 0


def test_mocked_removed_archive_is_not_recreated(registry):
    fake = GitHubFake()
    save(registry, fake)
    fake.repo = None
    with pytest.raises(ProviderError, match="original archive"):
        save(registry, fake)
    assert fake.creates == 1


def test_mocked_concurrent_creation_reconciles_same_reservation(registry):
    fake = GitHubFake()
    fake.create_race = True
    assert save(registry, fake)["repository_id"] == 42
    assert fake.creates == fake.writes == 1


def test_mocked_lost_create_response_recovers_after_restart(registry):
    fake = GitHubFake()
    fake.lost_reply = True
    with pytest.raises(ProviderError, match="GitHub request failed") as failure:
        save(registry, fake)
    assert "private-test-token" not in str(failure.value)
    assert save(registry, fake)["repository_id"] == 42
    assert fake.creates == fake.writes == 1


def test_mocked_binding_survives_description_and_login_changes(registry):
    fake = GitHubFake()
    first = save(registry, fake)
    fake.repo["description"] = "Edited by the owner"
    fake.login = "new-owner-name"
    second = save(registry, fake)
    assert second["repository_id"] == first["repository_id"]
    assert "/new-owner-name/" in second["url"]
    assert fake.creates == fake.writes == 1


def test_mocked_readback_mismatch_fails(registry):
    fake = GitHubFake()
    fake.corrupt = True
    with pytest.raises(ProviderError, match="match"):
        save(registry, fake)


@pytest.mark.parametrize("path", ["../secret", "/absolute", "a//b", ".GitHub/workflows/test.yml", ".git/config"])
def test_rejects_unsafe_paths_before_network(registry, path):
    fake = GitHubFake()
    with pytest.raises(ProviderError):
        save(registry, fake, path)
    assert fake.creates == 0


def test_mocked_binary_and_empty_file_roundtrip(registry):
    fake = GitHubFake()
    for content in (b"%PDF-\x00\xff", b""):
        saved = save(registry, fake, "resume.pdf", content)
        _, returned = asyncio.run(archive(registry, fake).read("private-test-token", "resume.pdf", saved["commit_sha"]))
        assert returned == content
        assert base64.b64decode(fake.versions[fake.head]["resume.pdf"]) == content


def test_read_without_setup_and_invalid_sha_do_not_create(registry):
    fake = GitHubFake()
    handler = archive(registry, fake)
    with pytest.raises(ProviderError, match="40-character"):
        asyncio.run(handler.read("private-test-token", "proof.txt", "main"))
    with pytest.raises(ProviderError, match="Set up"):
        asyncio.run(handler.read("private-test-token", "proof.txt", "a" * 40))
    assert fake.creates == fake.contents_calls == 0



def test_mocked_final_privacy_check_stops_write(registry):
    fake = GitHubFake()
    fake.public_before_write = True
    with pytest.raises(ProviderError, match="privacy"):
        save(registry, fake)
    assert fake.creates == 1 and fake.writes == 0



def test_mocked_lost_write_response_does_not_create_second_commit(registry):
    fake = GitHubFake()
    fake.lost_write_reply = True
    with pytest.raises(ProviderError, match="GitHub request failed"):
        save(registry, fake)
    head = fake.head
    repeated = save(registry, fake)
    assert not repeated["changed"] and repeated["commit_sha"] == head
    assert fake.creates == fake.writes == 1
