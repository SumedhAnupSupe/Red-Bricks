from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.db.base import Base
from app.models.customer import BrickSize, Customer
from app.models.identity import User
from app.models.operations import (
    ProductionBrickSize,
    ProductionRecord,
    WorkerPaymentRecord,
    WorkerPaymentType,
)
from app.models.outbox import SpreadsheetOutbox, SyncStatus
from app.models.sales import SaleRecord
from app.services.sheets import _EXPECTED_HEADERS, GoogleSheetsAdapter, SheetsWriteError
from app.workers.sync_outbox import process_one


class FakeSheetsAdapter:
    def __init__(self, error: SheetsWriteError | None = None) -> None:
        self.error = error
        self.calls = 0

    def row_for_submission(self, db, job):
        return "तयार मालाचे उत्पादन", ["timestamp", "challan"]

    def append(self, sheet_name, row):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return f"'{sheet_name}'!A2:K2"


def setup_sync_db():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    db = factory()
    user = User(
        username="sync-worker-test",
        display_name="Sync Worker",
        password_hash=hash_password("sync-worker-test-password-123"),
        is_admin=True,
    )
    db.add(user)
    db.flush()
    record = ProductionRecord(
        idempotency_key=uuid4(),
        challan_number="SYNC-001",
        production_date=date(2026, 12, 31),
        worker_name="गणेश",
        brick_size=ProductionBrickSize.FOUR_INCH,
        quantity_bricks=2000,
        cage_count=4,
        kiln_number="भट्टी-१",
        created_by=user.id,
    )
    db.add(record)
    db.flush()
    job = SpreadsheetOutbox(
        submission_type="production",
        submission_id=record.id,
        idempotency_key=record.idempotency_key,
        status=SyncStatus.PENDING,
    )
    db.add(job)
    db.commit()
    return db, job.id


def test_worker_marks_successful_append_as_synced() -> None:
    db, job_id = setup_sync_db()
    adapter = FakeSheetsAdapter()
    result = process_one(db, adapter)
    job = db.get(SpreadsheetOutbox, job_id)
    assert result["status"] == "synced"
    assert job.status == SyncStatus.SYNCED
    assert job.spreadsheet_row == "'तयार मालाचे उत्पादन'!A2:K2"
    assert job.attempt_count == 1
    assert adapter.calls == 1
    db.close()


def test_worker_never_appends_correction_to_existing_row_without_approval() -> None:
    db, job_id = setup_sync_db()
    job = db.get(SpreadsheetOutbox, job_id)
    job.spreadsheet_row = "'तयार मालाचे उत्पादन'!A2:K2"
    db.commit()
    adapter = FakeSheetsAdapter()
    result = process_one(db, adapter)
    assert result["status"] == "manual_review"
    assert job.status == SyncStatus.MANUAL_REVIEW
    assert adapter.calls == 0
    db.close()


def test_ambiguous_google_failure_requires_manual_reconciliation() -> None:
    db, job_id = setup_sync_db()
    adapter = FakeSheetsAdapter(SheetsWriteError("timeout after request", definite=False))
    result = process_one(db, adapter)
    job = db.get(SpreadsheetOutbox, job_id)
    assert result["status"] == "manual_review"
    assert job.status == SyncStatus.MANUAL_REVIEW
    assert "uncertain" not in job.last_error
    assert adapter.calls == 1
    db.close()


def test_definite_google_rejection_can_be_retried() -> None:
    db, job_id = setup_sync_db()
    adapter = FakeSheetsAdapter(SheetsWriteError("permission denied", definite=True))
    result = process_one(db, adapter)
    job = db.get(SpreadsheetOutbox, job_id)
    assert result["status"] == "failed"
    assert job.status == SyncStatus.FAILED
    assert job.last_error == "permission denied"
    db.close()


class FakeRequest:
    def __init__(self, result):
        self.result = result

    def execute(self, num_retries=0):
        return self.result


class FakeSheetsService:
    def __init__(self, headers):
        self.headers = headers
        self.append_calls = []

    def spreadsheets(self):
        return self

    def values(self):
        return self

    def get(self, **kwargs):
        return FakeRequest({"values": [self.headers]})

    def append(self, **kwargs):
        self.append_calls.append(kwargs)
        return FakeRequest({"updates": {"updatedRange": "'test'!A2:K2"}})



def test_worker_payment_amount_is_numeric_for_existing_summary_formulas() -> None:
    db, _ = setup_sync_db()
    user = db.query(User).filter(User.username == "sync-worker-test").one()
    payment = WorkerPaymentRecord(
        idempotency_key=uuid4(),
        payment_date=date(2026, 12, 31),
        worker_name="गणेश",
        payment_type=WorkerPaymentType.ADVANCE,
        amount=Decimal("1250.50"),
        created_by=user.id,
    )
    db.add(payment)
    db.flush()
    job = SpreadsheetOutbox(
        submission_type="worker_payment",
        submission_id=payment.id,
        idempotency_key=payment.idempotency_key,
        status=SyncStatus.PENDING,
    )
    db.add(job)
    db.commit()

    adapter = object.__new__(GoogleSheetsAdapter)
    sheet_name, row = adapter.row_for_submission(db, job)
    assert sheet_name == "आळेवाले पेमेंट"
    assert row[4] == 1250.5
    assert isinstance(row[4], float)
    db.close()


def test_google_sheets_adapter_checks_exact_headers_before_append() -> None:
    sheet_name, expected = next(iter(_EXPECTED_HEADERS.items()))
    adapter = object.__new__(GoogleSheetsAdapter)
    adapter._spreadsheet_id = "test-spreadsheet"
    service = FakeSheetsService(expected)
    adapter._service = service

    result = adapter.append(sheet_name, ["value"])
    assert result == "'test'!A2:K2"
    assert len(service.append_calls) == 1
    assert service.append_calls[0]["valueInputOption"] == "RAW"


def test_google_sheets_adapter_refuses_header_mismatch_without_writing() -> None:
    sheet_name, expected = next(iter(_EXPECTED_HEADERS.items()))
    adapter = object.__new__(GoogleSheetsAdapter)
    adapter._spreadsheet_id = "test-spreadsheet"
    service = FakeSheetsService([*expected[:-1], "unexpected header"])
    adapter._service = service

    try:
        adapter.append(sheet_name, ["value"])
        raise AssertionError("Expected header mismatch to be rejected")
    except SheetsWriteError as error:
        assert error.definite is True
    assert service.append_calls == []


def test_live_copy_sales_mapping_preserves_unused_second_photo_column() -> None:
    adapter = object.__new__(GoogleSheetsAdapter)
    adapter._layout = "live_copy"
    sale = SaleRecord(
        created_at=datetime(2026, 12, 31, tzinfo=UTC),
        challan_number="TEST-1", sale_date=date(2026, 12, 31),
        vehicle_number="TEST-TRUCK", customer_id=uuid4(),
        brick_size=BrickSize.FOUR_INCH, quantity_4_inch=1000,
        quantity_6_inch=0, kiln_4_inch="TEST-KILN",
    )
    db = Mock()
    db.get.side_effect = [sale, Customer(name="Test customer")]
    name, row = adapter.row_for_submission(
        db, SpreadsheetOutbox(submission_type="sales", submission_id=uuid4())
    )
    assert name == "विक्री Fy - 25 : 26"
    assert row[3] == "TEST-TRUCK"
    assert len(row) == 13
    assert row[11:] == ["", ""]
    expected = adapter.expected_headers()[name]
    assert expected[3] == "Truck no"
    assert expected[11:] == ["फोटो टाका", "फोटो टाका"]
    service = FakeSheetsService(expected)
    adapter._service = service
    adapter._spreadsheet_id = "separate-test-copy"
    adapter.append(name, row)
    assert service.append_calls[0]["body"]["values"] == [row]
    assert service.append_calls[0]["spreadsheetId"] == "separate-test-copy"


def test_live_copy_refuses_legacy_header_and_extra_columns() -> None:
    adapter = object.__new__(GoogleSheetsAdapter)
    adapter._layout = "live_copy"
    adapter._spreadsheet_id = "separate-test-copy"
    name = "विक्री Fy - 25 : 26"
    expected = adapter.expected_headers()[name]
    legacy_vehicle = list(expected)
    legacy_vehicle[3] = "गाडी नंबर"
    for headers in (legacy_vehicle, expected[:-1], [*expected, "unexpected"]):
        service = FakeSheetsService(headers)
        adapter._service = service
        with pytest.raises(SheetsWriteError, match="Header mismatch"):
            adapter.append(name, [""] * 13)
        assert service.append_calls == []
