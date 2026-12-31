import io
import json
from typing import Protocol

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload


class DriveStorage(Protocol):
    def upload(
        self, *, content: bytes, mime_type: str, filename: str, idempotency_key: str
    ) -> dict:
        ...

    def download(self, file_id: str) -> bytes:
        ...


class GoogleDriveStorage:
    def __init__(self, service_account_json: str, folder_id: str):
        info = json.loads(service_account_json)
        credentials = service_account.Credentials.from_service_account_info(
            info,
            scopes=["https://www.googleapis.com/auth/drive.file"],
        )
        self._service = build("drive", "v3", credentials=credentials, cache_discovery=False)
        self._folder_id = folder_id

    def upload(
        self, *, content: bytes, mime_type: str, filename: str, idempotency_key: str
    ) -> dict:
        # Drive does not expose a native idempotency header. Persist the key in
        # appProperties and look it up before creating a file. If Drive accepted
        # an earlier upload but the API response/DB commit was lost, a retry
        # recovers the existing file instead of creating another one.
        query_key = idempotency_key.replace("\\", "\\\\").replace("'", "\\'")
        files = self._service.files()
        existing = (
            files.list(
                q=(
                    f"'{self._folder_id}' in parents and "
                    "appProperties has { "
                    "key='redBricksIdempotencyKey' and "
                    f"value='{query_key}' }} and trashed = false"
                ),
                spaces="drive",
                pageSize=1,
                fields="files(id,name,mimeType,size,webViewLink,parents)",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            )
            .execute(num_retries=1)
            .get("files", [])
        )
        if existing:
            return existing[0]

        media = MediaIoBaseUpload(io.BytesIO(content), mimetype=mime_type, resumable=True)
        return (
            files.create(
                body={
                    "name": filename,
                    "parents": [self._folder_id],
                    "appProperties": {"redBricksIdempotencyKey": idempotency_key},
                },
                media_body=media,
                fields="id,name,mimeType,size,webViewLink,parents,appProperties",
                supportsAllDrives=True,
            )
            # Do not automatically retry a non-idempotent create. If the
            # outcome is ambiguous, the next request first searches appProperties.
            .execute(num_retries=0)
        )

    def download(self, file_id: str) -> bytes:
        return self._service.files().get_media(fileId=file_id).execute(num_retries=0)
