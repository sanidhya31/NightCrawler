import asyncio
import httpx
import pytest
from nightcrawler.providers import Apify, ProviderError


@pytest.mark.parametrize('status,body,expected', [
    (200, {"data": {"id": "account-1"}}, "account-1"),
    (401, {}, 422), (403, {}, 422), (429, {}, 503),
    (500, {}, 503), (302, {}, 503), (200, {}, 503),
])
def test_apify_boundary(monkeypatch, status, body, expected):
    real_client = httpx.AsyncClient
    def handler(request):
        assert str(request.url) == "https://api.apify.com/v2/users/me"
        assert request.headers["Authorization"] == "Bearer secret"
        assert "secret" not in str(request.url)
        return httpx.Response(status, json=body)
    def client(**kwargs):
        assert kwargs["follow_redirects"] is False
        assert kwargs["timeout"] == 15
        return real_client(transport=httpx.MockTransport(handler), **kwargs)
    monkeypatch.setattr(httpx, "AsyncClient", client)
    if isinstance(expected, str):
        assert asyncio.run(Apify().verify("secret")) == expected
    else:
        with pytest.raises(ProviderError) as exc:
            asyncio.run(Apify().verify("secret"))
        assert exc.value.status == expected
