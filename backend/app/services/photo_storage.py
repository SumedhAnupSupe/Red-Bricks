import io
import json
from typing import Protocol

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload


class DriveStorage(Protocol):
    def upload(self, *, content: bytes, mime_type: str, filename: str) -> dict:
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

    def upload(self, *, content: bytes, mime_type: str, filename: str) -> dict:
        media = MediaIoBaseUpload(io.BytesIO(content), mimetype=mime_type, resumable=True)
        return (
            self._service.files()
            .create(
                body={"name": filename, "parents": [self._folder_id]},
                media_body=media,
                fields="id,name,mimeType,size,webViewLink,parents",
                supportsAllDrives=True,
            )
            .execute(num_retries=2)
        )

    def download(self, file_id: str) -> bytes:
        return self._service.files().get_media(fileId=file_id).execute(num_retries=0)
