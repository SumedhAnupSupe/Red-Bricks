from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from google.auth.exceptions import GoogleAuthError
from googleapiclient.errors import HttpError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models.identity import FormPermission, User
from app.models.photos import PhotoAsset
from app.schemas.photos import PhotoAssetView
from app.services.google_credentials import configured_credentials_json
from app.services.photo_storage import DriveStorage, GoogleDriveStorage

router = APIRouter(prefix="/photos", tags=["photos"])
_REQUIRED_PERMISSIONS = {
    "production": FormPermission.PRODUCTION,
    "sales": FormPermission.SALES,
}
_ALLOWED_MIME = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


def get_drive_storage() -> DriveStorage:
    settings = get_settings()
    service_account_json = configured_credentials_json(settings)
    if not service_account_json or not settings.google_drive_folder_id:
        raise HTTPException(status_code=503, detail="Google Drive photo storage is not configured")
    return GoogleDriveStorage(service_account_json, settings.google_drive_folder_id)


def _matches_signature(content: bytes, mime_type: str) -> bool:
    if mime_type == "image/jpeg":
        return content.startswith(b"\xff\xd8\xff")
    if mime_type == "image/png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if mime_type == "image/webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    return False


@router.post("", response_model=PhotoAssetView, status_code=status.HTTP_201_CREATED)
async def upload_photo(
    response: Response,
    submission_type: str = Form(...),
    idempotency_key: UUID = Form(...),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: DriveStorage = Depends(get_drive_storage),
) -> PhotoAssetView:
    permission = _REQUIRED_PERMISSIONS.get(submission_type)
    if permission is None:
        raise HTTPException(status_code=422, detail="Photos are supported for production and sales submissions only")
    if not user.is_admin and permission not in {item.permission for item in user.permissions}:
        raise HTTPException(status_code=403, detail="Permission not granted")

    existing = db.query(PhotoAsset).filter(PhotoAsset.idempotency_key == idempotency_key).one_or_none()
    if existing is not None:
        if existing.created_by != user.id or existing.submission_type != submission_type:
            raise HTTPException(status_code=409, detail="Photo idempotency key was already used")
        response.status_code = 200
        return existing

    mime_type = file.content_type or ""
    if mime_type not in _ALLOWED_MIME:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG and WebP photographs are supported")
    settings = get_settings()
    content = await file.read(settings.max_photo_bytes + 1)
    if not content:
        raise HTTPException(status_code=422, detail="Photo is empty")
    if len(content) > settings.max_photo_bytes:
        raise HTTPException(status_code=413, detail="Photo exceeds the 3 MB upload limit")
    if not _matches_signature(content, mime_type):
        raise HTTPException(status_code=415, detail="Photo content does not match its file type")

    filename = f"redbricks_{submission_type}_{uuid4().hex}.{_ALLOWED_MIME[mime_type]}"
    try:
        remote = storage.upload(
            content=content,
            mime_type=mime_type,
            filename=filename,
            idempotency_key=f"{user.id}:{submission_type}:{idempotency_key}",
        )
    except (HttpError, GoogleAuthError, OSError, TimeoutError):
        raise HTTPException(status_code=502, detail="Photo could not be stored in Google Drive") from None
    drive_file_id = remote.get("id")
    if not isinstance(drive_file_id, str) or not drive_file_id:
        raise HTTPException(status_code=502, detail="Google Drive did not confirm the uploaded photo")

    asset = PhotoAsset(
        idempotency_key=idempotency_key,
        submission_type=submission_type,
        drive_file_id=drive_file_id,
        mime_type=mime_type,
        file_size=len(content),
        created_by=user.id,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset



@router.get("/{photo_id}/content")
def download_photo(
    photo_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: DriveStorage = Depends(get_drive_storage),
) -> Response:
    asset = db.query(PhotoAsset).filter(PhotoAsset.id == photo_id).one_or_none()
    if asset is None:
        raise HTTPException(status_code=404, detail="Photo not found")
    if not user.is_admin and asset.created_by != user.id:
        raise HTTPException(status_code=403, detail="Photo access denied")
    try:
        content = storage.download(asset.drive_file_id)
    except (HttpError, GoogleAuthError, OSError, TimeoutError):
        raise HTTPException(status_code=502, detail="Photo could not be retrieved from Google Drive") from None
    if not content:
        raise HTTPException(status_code=502, detail="Google Drive returned an empty photo")
    extension = _ALLOWED_MIME.get(asset.mime_type, "jpg")
    return Response(
        content=content,
        media_type=asset.mime_type,
        headers={"Content-Disposition": f'inline; filename="red-bricks-photo.{extension}"'},
    )
