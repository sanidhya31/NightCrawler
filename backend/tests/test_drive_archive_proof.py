import json
import runpy
from pathlib import Path

import httpx
import pytest

proof = runpy.run_path(str(Path(__file__).resolve().parents[1] / "proof/drive-archive-proof.py"))
run_proof = proof["run_proof"]
verify_retry = proof["verify_retry"]
PDF = b"%PDF-1.4\nSynthetic fixture"


def test_retry_after_lost_upload_response_reuses_the_private_file(tmp_path):
    items = {}
    uploads = []
    owner = "test-owner"
    children = [{"id": "file-id"}]
    state = tmp_path / "drive-state.json"

    def drive(request):
        path = request.url.path
        if path == "/drive/v3/about":
            return httpx.Response(200, json={"user": {"permissionId": owner}})
        if path == "/drive/v3/files/generateIds":
            return httpx.Response(200, json={"ids": ["folder-id", "file-id"]})
        if path == "/drive/v3/files" and request.method == "GET":
            assert request.url.params["q"] == "'folder-id' in parents and trashed = false"
            return httpx.Response(200, json={"files": children})
        if request.method == "GET":
            item_id = path.rsplit("/", 1)[-1]
            if item_id not in items:
                return httpx.Response(404)
            if request.url.params.get("alt") == "media":
                return httpx.Response(200, content=uploads[0])
            return httpx.Response(200, json=items[item_id])
        if path == "/drive/v3/files":
            folder = json.loads(request.content)
            assert folder["id"] == "folder-id"
            items["folder-id"] = dict(folder, ownedByMe=True, shared=False, trashed=False)
            return httpx.Response(201)
        assert path == "/upload/drive/v3/files"
        assert request.url.params["uploadType"] == "multipart"
        assert json.loads(state.read_text())["file_id"] == "file-id"
        parts = request.content.split(b"\r\n\r\n")
        entry = json.loads(parts[1].split(b"\r\n--", 1)[0])
        uploads.append(parts[2].split(b"\r\n--", 1)[0])
        items[entry["id"]] = dict(
            entry, ownedByMe=True, shared=False, trashed=False,
            webContentLink="https://drive.google.com/uc?id=file-id&export=download",
            webViewLink="https://drive.google.com/file/d/file-id/view",
        )
        raise httpx.ReadTimeout("Upload committed but response was lost", request=request)

    with httpx.Client(transport=httpx.MockTransport(drive)) as client:
        with pytest.raises(httpx.ReadTimeout):
            run_proof(client, state, PDF)
        result = verify_retry(client, state, PDF)
        assert run_proof(client, state, PDF) == result
        assert result["folder_id"] == "folder-id"
        assert result["file_id"] == "file-id"
        assert result["link"] == "https://drive.google.com/file/d/file-id/view"
        assert uploads == [PDF]

        children.append({"id": "duplicate-id"})
        with pytest.raises(RuntimeError, match="exactly one"):
            verify_retry(client, state, PDF)

        owner = "other-account"
        with pytest.raises(RuntimeError, match="original account"):
            run_proof(client, state, PDF)
        owner = "test-owner"
        items["file-id"]["shared"] = True
        with pytest.raises(RuntimeError, match="private file"):
            run_proof(client, state, PDF)
