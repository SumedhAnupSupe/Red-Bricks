import json

from app.services import google_credentials, photo_storage


class FakeRequest:
    def __init__(self, result: dict):
        self.result = result
        self.num_retries: int | None = None

    def execute(self, num_retries: int = 0) -> dict:
        self.num_retries = num_retries
        return self.result


class FakeDriveFiles:
    def __init__(self, matches: list[dict]):
        self.matches = matches
        self.list_arguments: dict | None = None
        self.create_arguments: dict | None = None
        self.list_request: FakeRequest | None = None
        self.create_request: FakeRequest | None = None

    def list(self, **kwargs):
        self.list_arguments = kwargs
        self.list_request = FakeRequest({"files": self.matches})
        return self.list_request

    def create(self, **kwargs):
        self.create_arguments = kwargs
        self.create_request = FakeRequest({
            "id": "created-drive-file",
            "name": kwargs["body"]["name"],
            "appProperties": kwargs["body"]["appProperties"],
        })
        return self.create_request


class FakeDriveService:
    def __init__(self, matches: list[dict]):
        self.files_api = FakeDriveFiles(matches)

    def files(self):
        return self.files_api


def make_storage(monkeypatch, matches: list[dict]):
    service = FakeDriveService(matches)
    monkeypatch.setattr(
        google_credentials.service_account.Credentials,
        "from_service_account_info",
        lambda info, scopes: object(),
    )
    monkeypatch.setattr(
        photo_storage,
        "build",
        lambda *args, **kwargs: service,
    )
    storage = photo_storage.GoogleDriveStorage(
        json.dumps({"type": "service_account"}),
        "red-bricks-test-folder",
    )
    return storage, service.files_api


def test_drive_upload_recovers_existing_file_by_idempotency_key(monkeypatch):
    existing = {
        "id": "previously-uploaded-file",
        "name": "redbricks_production_photo.jpg",
        "mimeType": "image/jpeg",
    }
    storage, files = make_storage(monkeypatch, [existing])

    result = storage.upload(
        content=b"photo-bytes",
        mime_type="image/jpeg",
        filename="new-random-name.jpg",
        idempotency_key="123e4567-e89b-12d3-a456-426614174000",
    )

    assert result == existing
    assert files.create_arguments is None
    assert "123e4567-e89b-12d3-a456-426614174000" in files.list_arguments["q"]
    assert files.list_arguments["includeItemsFromAllDrives"] is True
    assert files.list_request.num_retries == 1


def test_drive_upload_stores_idempotency_key_on_new_file(monkeypatch):
    storage, files = make_storage(monkeypatch, [])
    key = "123e4567-e89b-12d3-a456-426614174000"

    result = storage.upload(
        content=b"photo-bytes",
        mime_type="image/jpeg",
        filename="redbricks_production_photo.jpg",
        idempotency_key=key,
    )

    assert result["id"] == "created-drive-file"
    assert files.create_arguments["body"]["appProperties"] == {
        "redBricksIdempotencyKey": key
    }
    assert files.create_arguments["supportsAllDrives"] is True
    assert files.create_request.num_retries == 0
