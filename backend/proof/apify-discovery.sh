#!/bin/sh
# Operator preflight. Reads public issuer capabilities without account access.
set -eu
cd "$(dirname "$0")"
metadata=$(curl --proto '=https' --tlsv1.2 --fail --silent --show-error --max-time 15 \
    'https://console-backend.apify.com/.well-known/oauth-authorization-server')
printf '%s' "$metadata" | python3 -c '
import json, sys
from urllib.parse import urlsplit
data = json.load(sys.stdin)
issuer = "https://console-backend.apify.com"
if data.get("issuer") != issuer:
    sys.exit("Unexpected Apify issuer")
for key in ("authorization_endpoint", "token_endpoint", "registration_endpoint"):
    url = urlsplit(data.get(key, ""))
    if url.scheme != "https" or url.netloc not in ("console.apify.com", "console-backend.apify.com"):
        sys.exit(f"Unexpected or missing {key}")
for key, expected in {
    "code_challenge_methods_supported": {"S256"},
    "grant_types_supported": {"authorization_code", "refresh_token"},
    "scopes_supported": {"profile", "full_api_access"},
}.items():
    if not expected.issubset(data.get(key, [])):
        sys.exit(f"Review changed provider metadata: {key}")
print("Apify advertises registration, code exchange with S256, refresh and API scope.")
print("Account consent, REST access and Actor execution still require a live user test.")
'
