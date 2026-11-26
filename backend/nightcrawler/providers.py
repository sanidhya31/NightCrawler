"""Provider network boundary: fixed destination, bounded timeout, no token logging."""
import httpx


class ProviderError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message


class Apify:
    async def verify(self, token: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=15, follow_redirects=False) as client:
                response = await client.get("https://api.apify.com/v2/users/me",
                                            headers={"Authorization": f"Bearer {token}"})
        except httpx.HTTPError:
            raise ProviderError(503, "Apify is unavailable. Try again later.") from None
        if response.status_code in (401, 403):
            raise ProviderError(422, "Apify rejected this credential. Reconnect the account.")
        if response.status_code != 200:
            raise ProviderError(503, "Apify could not verify the connection. Try again later.")
        try:
            account_id = response.json()["data"]["id"]
            if not isinstance(account_id, str) or not account_id:
                raise ValueError()
            return account_id
        except (ValueError, KeyError, TypeError):
            raise ProviderError(503, "Apify returned an unexpected response.") from None
