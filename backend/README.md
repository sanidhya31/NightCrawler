# Onboarding backend · development increment 1

**Not ready for public launch.** This is a tested onboarding foundation, separate
from the existing single-user scripts. No search pipeline, OAuth flow, MCP adapter,
user-facing setup screen, or installer is connected yet.

## What works

- Administrator issues a one-use invitation (24-hour expiry).
- Activation creates an isolated user and a seven-day bearer session.
- Setup status persists across restarts and never claims unfinished steps are ready.
- An administrator can assign an existing, authorized Apify credential; the service
  verifies it with Apify before encrypting it. One Apify account maps to one user.
- Users can disconnect their own connections and log out; administrators can
  disconnect assigned credentials. No endpoint exports provider tokens.
- Google/GitHub/profile/template/first-run stages explicitly report not implemented.

The admin credential route is a staging/operator bridge, **not the final end-user
onboarding flow**. Do not ask applicants to paste tokens into a chat. Provider
passwords are never accepted. Apify verification checks identity, not remaining
credit or whether any particular Actor can run.

## Developer setup

Python 3.12, resolved dependencies in `uv.lock`; keep this runtime separate from
legacy pipeline requirements. From this directory with uv installed:

```sh
uv sync --frozen
uv run python -m nightcrawler.init_config
set -a
. ./.env
set +a
uv run uvicorn nightcrawler.app:create_app --factory --host 127.0.0.1 --no-access-log
```

Developer API documentation: `http://127.0.0.1:8000/docs`. Load the admin credential
from the protected local environment, not from repository files or shared logs.
The API is available to any compatible client; an OpenAPI schema alone does not
make this an MCP server or a universally installable LLM skill.

## API contract

| Method | Path | Authorization / behavior |
|---|---|---|
| GET | `/healthz` | Process health; explicitly `launch_ready: false` |
| POST | `/v1/admin/invitations` | Admin; returns invitation once |
| POST | `/v1/onboarding/activate` | Invitation in JSON; returns session once |
| GET | `/v1/onboarding` | User session; only that user's setup status |
| POST | `/v1/admin/users/{id}/connections/apify` | Admin; verifies and encrypts token |
| DELETE | `/v1/connections/{provider}` | User; disconnect own connection |
| DELETE | `/v1/admin/users/{id}/connections/{provider}` | Admin; disconnect assigned connection |
| POST | `/v1/logout` | Revokes current session |

All authenticated routes use `Authorization: Bearer …`. Provider credentials and
admin credentials must never be handed to an LLM host. A future host adapter gets
only its own user-scoped authorization. Deleting a connection deletes our stored
copy; it does not revoke the credential at Apify. Sessions currently expire after
seven days; user reauthentication/recovery is not implemented yet.

## Ubuntu staging preparation

`Dockerfile` and `compose.yaml` bind the service only to localhost and persist SQLite
in a named volume. Generate `.env` before `docker compose up --build -d`.
The container recipe is prepared but not yet built/tested on Ubuntu. This computer
has no Docker installation. Do not expose it publicly yet.

Before exposure: configure domain/TLS, request-size and rate limits, admin network
restrictions, backups and restoration of both database and encryption key, session
recovery, OAuth callback protections, and monitoring that excludes credentials.
Do not regenerate the encryption key on restart. There is no key-rotation command
in this increment. SQLite is suitable for a small single-instance pilot; reassess
before horizontal scaling. Backup files must receive the same protection as the DB.

## Tests

```sh
uv run pytest -q
```

Tests use temporary databases and mocked provider responses: no real accounts,
paid Actor runs, repository writes, or spreadsheet writes. They cover isolation,
restarts, concurrent invitation claims, encryption, revocation, provider errors,
and validation redaction. Live Apify authorization/search remains unverified.
