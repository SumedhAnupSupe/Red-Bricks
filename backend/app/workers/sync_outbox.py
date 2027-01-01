from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_session_factory
from app.models.outbox import SpreadsheetOutbox, SyncStatus
from app.services.google_credentials import configured_credentials_json
from app.services.sheets import GoogleSheetsAdapter, SheetsWriteError


def build_adapter() -> GoogleSheetsAdapter:
    settings = get_settings()
    account_json = configured_credentials_json(settings)
    if not account_json or not settings.google_spreadsheet_id:
        raise RuntimeError("Google Sheets credentials and spreadsheet ID are not configured")
    return GoogleSheetsAdapter(
        account_json, settings.google_spreadsheet_id, layout=settings.google_sheets_layout
    )


def process_one(db: Session, adapter: GoogleSheetsAdapter) -> dict:
    now = datetime.now(UTC)
    stale_before = now - timedelta(minutes=10)
    stale = (
        db.query(SpreadsheetOutbox)
        .filter(
            SpreadsheetOutbox.status == SyncStatus.PROCESSING,
            SpreadsheetOutbox.updated_at < stale_before,
        )
        .all()
    )
    for item in stale:
        item.status = SyncStatus.MANUAL_REVIEW
        item.last_error = "A prior worker stopped while syncing; remote append outcome is uncertain. Reconcile the sheet manually."
        item.updated_at = now
    if stale:
        db.commit()

    job = (
        db.query(SpreadsheetOutbox)
        .filter(SpreadsheetOutbox.status == SyncStatus.PENDING)
        .order_by(SpreadsheetOutbox.created_at.asc())
        .with_for_update(skip_locked=True)
        .first()
    )
    if job is None:
        return {"processed": False, "reason": "no_pending_jobs"}

    if job.spreadsheet_row:
        job.status = SyncStatus.MANUAL_REVIEW
        job.last_error = "This record already has a spreadsheet row. Correction sync strategy requires owner approval."
        job.updated_at = now
        db.commit()
        return {"processed": True, "status": job.status.value, "job_id": str(job.id)}

    job.status = SyncStatus.PROCESSING
    job.attempt_count += 1
    job.updated_at = now
    db.commit()

    try:
        sheet_name, row = adapter.row_for_submission(db, job)
        updated_range = adapter.append(sheet_name, row)
    except SheetsWriteError as error:
        job.status = SyncStatus.FAILED if error.definite else SyncStatus.MANUAL_REVIEW
        job.last_error = str(error)[:1000]
        job.updated_at = datetime.now(UTC)
        db.commit()
        return {"processed": True, "status": job.status.value, "job_id": str(job.id)}
    except SQLAlchemyError as error:
        # Database failures after a remote append are ambiguous; never retry blindly.
        job.status = SyncStatus.MANUAL_REVIEW
        job.last_error = f"Database failure during sync; verify the spreadsheet before retrying: {error}"[:1000]
        job.updated_at = datetime.now(UTC)
        db.commit()
        return {"processed": True, "status": job.status.value, "job_id": str(job.id)}

    job.status = SyncStatus.SYNCED
    job.spreadsheet_row = updated_range
    job.last_error = None
    job.updated_at = datetime.now(UTC)
    db.commit()
    return {"processed": True, "status": job.status.value, "job_id": str(job.id), "spreadsheet_row": updated_range}


def run_once() -> dict:
    adapter = build_adapter()
    with get_session_factory()() as db:
        return process_one(db, adapter)


if __name__ == "__main__":
    print(run_once())
