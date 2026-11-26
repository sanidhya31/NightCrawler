"""Onboarding API only. Does not claim pipeline or OAuth readiness."""
import os
import secrets
import sqlite3
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from .providers import Apify, ProviderError
from .store import Store

Provider = Literal["apify", "github", "google"]


class Activation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    invitation: SecretStr = Field(min_length=20, max_length=200)


class Credential(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: SecretStr = Field(min_length=8, max_length=4096)


def create_app(store=None, admin_token=None, apify=None):
    admin_token = admin_token or os.environ.get("NIGHTCRAWLER_ADMIN_TOKEN", "")
    if len(admin_token) < 32:
        raise RuntimeError("Set NIGHTCRAWLER_ADMIN_TOKEN to a random secret of at least 32 characters.")
    if store is None:
        key = os.environ.get("NIGHTCRAWLER_ENCRYPTION_KEY")
        if not key:
            raise RuntimeError("NIGHTCRAWLER_ENCRYPTION_KEY is required; no ephemeral key is generated.")
        store = Store(Path(os.environ.get("NIGHTCRAWLER_DB", "data/onboarding.sqlite3")), key)
    apify = apify or Apify()
    app = FastAPI(title="NightCrawler onboarding", version="0.1.0")
    bearer = HTTPBearer(auto_error=False)

    @app.middleware("http")
    async def private_responses(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        # Default validation errors can echo submitted secrets in their 'input'.
        return JSONResponse(status_code=422, content={"detail": "Invalid request fields."})

    def access(auth: HTTPAuthorizationCredentials = Depends(bearer)):
        if auth is None:
            raise HTTPException(401, "Sign in to NightCrawler.")
        return auth.credentials

    def user(token: str = Depends(access)):
        user_id = store.authenticate(token)
        if user_id is None:
            raise HTTPException(401, "Session expired or revoked. Sign in again.")
        return user_id

    def admin(token: str = Depends(access)):
        if not secrets.compare_digest(token, admin_token):
            raise HTTPException(403, "Administrator access required.")

    @app.get("/healthz")
    def health():
        return {"status": "ok", "stage": "onboarding-foundation", "launch_ready": False}

    @app.post("/v1/admin/invitations", dependencies=[Depends(admin)], status_code=201)
    def invite():
        return {"invitation": store.invite(), "expires_in": 86400}

    @app.post("/v1/onboarding/activate", status_code=201)
    def activate(body: Activation):
        try:
            return store.activate(body.invitation.get_secret_value())
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None

    @app.get("/v1/onboarding")
    def status(user_id: str = Depends(user)):
        connected = store.connections(user_id)
        steps = []
        for provider in ("apify", "github", "google"):
            verified = connected.get(provider)
            steps.append({"id": provider,
                          "status": "verified" if verified else
                                    ("connection_required" if provider == "apify" else "not_implemented"),
                          "verified_at": verified})
        steps.extend({"id": step, "status": "not_implemented"} for step in
                     ("profile", "template", "first_run"))
        return {"user_id": user_id, "ready": False, "steps": steps,
                "next_action": "Connect job search" if "apify" not in connected else
                               "GitHub authorization is not available in this build."}

    @app.post("/v1/admin/users/{user_id}/connections/apify", dependencies=[Depends(admin)])
    async def connect_apify(user_id: str, body: Credential):
        if not store.exists(user_id):
            raise HTTPException(404, "User not found.")
        try:
            token = body.token.get_secret_value()
            account_id = await apify.verify(token)
            store.connect(user_id, "apify", account_id, token)
        except ProviderError as exc:
            raise HTTPException(exc.status, exc.message) from None
        except sqlite3.IntegrityError:
            raise HTTPException(409, "This Apify account is already assigned to another user.") from None
        return {"provider": "apify", "status": "verified"}

    @app.delete("/v1/connections/{provider}", status_code=204)
    def disconnect(provider: Provider, user_id: str = Depends(user)):
        store.disconnect(user_id, provider)

    @app.delete("/v1/admin/users/{user_id}/connections/{provider}",
                dependencies=[Depends(admin)], status_code=204)
    def admin_disconnect(user_id: str, provider: Provider):
        if not store.exists(user_id):
            raise HTTPException(404, "User not found.")
        store.disconnect(user_id, provider)

    @app.post("/v1/logout", status_code=204)
    def logout(token: str = Depends(access), user_id: str = Depends(user)):
        store.logout(token)

    return app
