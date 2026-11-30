"""Operator proof: keep one synthetic PDF private in a test user's My Drive."""

import argparse
import json
import re
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

API = "https://www.googleapis.com/drive/v3"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
SCOPE = "https://www.googleapis.com/auth/drive.file"
FOLDER = "application/vnd.google-apps.folder"
FIELDS = "id,mimeType,parents,ownedByMe,shared,trashed,webContentLink,webViewLink"


def checked(response, expected=(200,)):
    if response.status_code not in expected:
        raise RuntimeError(f"Drive API returned HTTP {response.status_code}")
    return response


def drive_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise RuntimeError("Invalid Drive file ID")
    return value


def metadata(client, item_id):
    return checked(client.get(f"{API}/files/{item_id}", params={"fields": FIELDS})).json()


def verify_item(item, item_id, mime):
    if (
        item.get("id") != item_id
        or item.get("mimeType") != mime
        or item.get("ownedByMe") is not True
        or item.get("shared") is not False
        or item.get("trashed") is not False
    ):
        raise RuntimeError("Drive item is not an active, private file owned by this account")


def create_or_verify(client, url, item_id, mime, **kwargs):
    probe = client.get(f"{API}/files/{item_id}", params={"fields": FIELDS})
    if probe.status_code == 404:
        checked(client.post(url, **kwargs), expected=(200, 201, 409))
        item = metadata(client, item_id)
    else:
        item = checked(probe).json()
    verify_item(item, item_id, mime)
    return item


def run_proof(client, state_path, pdf):
    """Use the same generated IDs on every call with this proof's state file."""
    if not pdf.startswith(b"%PDF-") or len(pdf) > 1_000_000:
        raise RuntimeError("Expected a small synthetic PDF")
    digest = sha256(pdf).hexdigest()
    owner = checked(client.get(f"{API}/about", params={"fields": "user(permissionId)"})).json()["user"]["permissionId"]
    if not owner:
        raise RuntimeError("Drive did not return an account ID")
    if state_path.exists():
        state = json.loads(state_path.read_text())
        if (state["owner"], state["sha256"]) != (owner, digest):
            raise RuntimeError("Use the original account and PDF to retry this proof")
    else:
        ids = checked(client.get(f"{API}/files/generateIds", params={"count": 2})).json()["ids"]
        folder_id, file_id = map(drive_id, ids)
        if folder_id == file_id:
            raise RuntimeError("Drive did not return distinct file IDs")
        state = {"owner": owner, "sha256": digest, "folder_id": folder_id, "file_id": file_id}
        # Exclusive creation keeps two simultaneous attempts from overwriting the binding.
        with state_path.open("x") as output:
            json.dump(state, output)

    folder_id = drive_id(state["folder_id"])
    file_id = drive_id(state["file_id"])
    create_or_verify(client, f"{API}/files", folder_id, FOLDER, json={
        "id": folder_id, "name": "NightCrawler synthetic proof", "mimeType": FOLDER,
    })
    boundary = uuid4().hex
    file_metadata = {"id": file_id, "name": "synthetic-resume.pdf", "mimeType": "application/pdf", "parents": [folder_id]}
    multipart = (
        f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n"
        f"{json.dumps(file_metadata)}\r\n--{boundary}\r\nContent-Type: application/pdf\r\n\r\n"
    ).encode() + pdf + f"\r\n--{boundary}--\r\n".encode()
    item = create_or_verify(
        client, UPLOAD, file_id, "application/pdf", params={"uploadType": "multipart"},
        headers={"Content-Type": f"multipart/related; boundary={boundary}"}, content=multipart,
    )
    if item.get("parents") != [folder_id]:
        raise RuntimeError("The PDF is outside the proof folder")
    content = checked(client.get(f"{API}/files/{file_id}", params={"alt": "media"})).content
    if content != pdf:
        raise RuntimeError("The stored file differs from the original PDF")

    link = item.get("webContentLink") or item.get("webViewLink") or ""
    parsed = urlsplit(link)
    if parsed.scheme != "https" or parsed.netloc not in {"drive.google.com", "drive.usercontent.google.com"}:
        raise RuntimeError("Drive returned no recognized browser link")
    return {"folder_id": folder_id, "file_id": file_id, "sha256": digest, "link": link}


def verify_retry(client, state_path, pdf):
    result = run_proof(client, state_path, pdf)
    retry = run_proof(client, state_path, pdf)
    if any(retry[key] != result[key] for key in ("folder_id", "file_id", "sha256")):
        raise RuntimeError("The retry did not reuse the original folder and PDF")

    folder_id = result["folder_id"]
    children = checked(client.get(f"{API}/files", params={
        "q": f"'{folder_id}' in parents and trashed = false",
        "fields": "nextPageToken,files(id)",
        "pageSize": 2,
    })).json()
    if children.get("nextPageToken") or children.get("files") != [{"id": result["file_id"]}]:
        raise RuntimeError("The proof folder must contain exactly one app-visible file")
    return retry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client_json", type=Path, help="Operator's test Desktop OAuth client file")
    parser.add_argument("pdf", type=Path, help="Synthetic proof PDF")
    parser.add_argument("output", type=Path, help="Local directory for proof state and link")
    args = parser.parse_args()
    client_config = json.loads(args.client_json.read_text())
    installed = client_config.get("installed", {})
    if (
        installed.get("auth_uri") not in {
            "https://accounts.google.com/o/oauth2/auth",
            "https://accounts.google.com/o/oauth2/v2/auth",
        }
        or installed.get("token_uri") != "https://oauth2.googleapis.com/token"
    ):
        parser.error("Expected a Google Desktop OAuth client JSON file")

    from google_auth_oauthlib.flow import InstalledAppFlow

    args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
    flow = InstalledAppFlow.from_client_config(client_config, [SCOPE], autogenerate_code_verifier=True)
    credentials = flow.run_local_server(
        host="127.0.0.1", port=0, authorization_prompt_message=None, timeout_seconds=180,
        access_type="online",
    )
    scopes = credentials.granted_scopes or credentials.scopes or ()
    if not credentials.token or set(scopes) != {SCOPE}:
        parser.error("Expected only the per-file Drive grant")
    with httpx.Client(headers={"Authorization": f"Bearer {credentials.token}"}, timeout=20) as client:
        result = verify_retry(client, args.output / "drive-state.json", args.pdf.read_bytes())
    (args.output / "drive-result.json").write_text(json.dumps(result, indent=2) + "\n")
    print("Drive verified private ownership, matching PDF bytes and one app-visible file after retry.")


if __name__ == "__main__":
    main()
