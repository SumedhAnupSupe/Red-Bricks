from datetime import date, datetime
from typing import Any
from uuid import UUID

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.auth.exceptions import GoogleAuthError

from app.models.customer import BrickSize, Customer
from app.models.operations import ProductionBrickSize, ProductionRecord, WorkerPaymentRecord, WorkerPaymentType
from app.models.outbox import SpreadsheetOutbox
from app.models.photos import PhotoAsset
from app.models.sales import SaleRecord

_PRODUCTION_SHEET = "तयार मालाचे उत्पादन"
_SALES_SHEET = "विक्री Fy - 25  26"
_PAYMENT_SHEET = "आळेवाले पेमेंट"
_EXPECTED_HEADERS = {
    _PRODUCTION_SHEET: [
        "Timestamp", "चलन नंबर", "Date", "आळेवाले", "वीट",
        'एकूण 6" वीट संख्या ', '6" पींजरे', 'एकूण 4" वीट संख्या ',
        '4" पींजरे', "वीट भटॄटी नंबर", "फोटो टाका",
    ],
    _SALES_SHEET: [
        "Timestamp", "चलन नंबर", "Date", "गाडी नंबर", "ग्राहक ",
        "वीट कोणत्या साईजची आहे ", '6" वीट', ' 4" वीट',
        '6" वीट भटॄटी नंबर', ' 4" वीट भटॄटी नंबर',
        'अजून 4" ची वीट आहे का सोबत ची ?', "फोटो टाका",
    ],
    _PAYMENT_SHEET: [
        "Timestamp", "तारीख", "आळेवाले नाव", "Column 3",
        "ॲडव्हान्स", "आठवड्याचा पगार", "पेमेंट  माहिती",
    ],
}


class SheetsWriteError(RuntimeError):
    def __init__(self, message: str, *, definite: bool):
        super().__init__(message)
        self.definite = definite


class GoogleSheetsAdapter:
    """Append rows using the exact response-tab column order from the audited XLSX."""

    def __init__(self, service_account_json: str, spreadsheet_id: str):
        import json

        credentials = service_account.Credentials.from_service_account_info(
            json.loads(service_account_json),
            scopes=["https://www.googleapis.com/auth/spreadsheets"],
        )
        self._service = build("sheets", "v4", credentials=credentials, cache_discovery=False)
        self._spreadsheet_id = spreadsheet_id

    @staticmethod
    def _photo_url(db, photo_id: UUID | None) -> str:
        if photo_id is None:
            return ""
        asset = db.get(PhotoAsset, photo_id)
        if asset is None:
            raise SheetsWriteError("Referenced photo asset is missing", definite=True)
        return f"https://drive.google.com/open?id={asset.drive_file_id}"

    @staticmethod
    def _date(value: date | datetime) -> str:
        return value.strftime("%Y-%m-%d")

    def row_for_submission(self, db, job: SpreadsheetOutbox) -> tuple[str, list[Any]]:
        if job.submission_type == "production":
            record = db.get(ProductionRecord, job.submission_id)
            if record is None:
                raise SheetsWriteError("Production record not found", definite=True)
            is_six = record.brick_size == ProductionBrickSize.SIX_INCH
            row = [
                record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                record.challan_number,
                self._date(record.production_date),
                record.worker_name,
                '6"' if is_six else '4"',
                record.quantity_bricks if is_six else "",
                record.cage_count if is_six else "",
                "" if is_six else record.quantity_bricks,
                "" if is_six else record.cage_count,
                record.kiln_number,
                self._photo_url(db, record.photo_id),
            ]
            return _PRODUCTION_SHEET, row

        if job.submission_type == "sales":
            record = db.get(SaleRecord, job.submission_id)
            if record is None:
                raise SheetsWriteError("Sales record not found", definite=True)
            customer = db.get(Customer, record.customer_id)
            if customer is None:
                raise SheetsWriteError("Sales customer not found", definite=True)
            row = [
                record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                record.challan_number,
                self._date(record.sale_date),
                record.vehicle_number,
                customer.name,
                '6"' if record.brick_size == BrickSize.SIX_INCH else '4"',
                record.quantity_6_inch if record.quantity_6_inch else "",
                record.quantity_4_inch if record.quantity_4_inch else "",
                record.kiln_6_inch or "",
                record.kiln_4_inch or "",
                "Yes" if record.has_additional_4_inch is True else "No" if record.has_additional_4_inch is False else "",
                self._photo_url(db, record.photo_id),
            ]
            return _SALES_SHEET, row

        if job.submission_type == "worker_payment":
            record = db.get(WorkerPaymentRecord, job.submission_id)
            if record is None:
                raise SheetsWriteError("Worker payment record not found", definite=True)
            is_advance = record.payment_type == WorkerPaymentType.ADVANCE
            row = [
                record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                self._date(record.payment_date),
                record.worker_name,
                "ॲडव्हान्स" if is_advance else "आठवड्याचा पगार",
                str(record.amount) if is_advance else "",
                "" if is_advance else str(record.amount),
                record.payment_info or "",
            ]
            return _PAYMENT_SHEET, row

        raise SheetsWriteError("Unknown spreadsheet submission type", definite=True)

    def append(self, sheet_name: str, row: list[Any]) -> str:
        try:
            expected = _EXPECTED_HEADERS.get(sheet_name)
            if expected is None:
                raise SheetsWriteError("Unrecognized response tab", definite=True)
            header_result = (
                self._service.spreadsheets()
                .values()
                .get(
                    spreadsheetId=self._spreadsheet_id,
                    range=f"'{sheet_name}'!1:1",
                    majorDimension="ROWS",
                )
                .execute(num_retries=0)
            )
            actual = header_result.get("values", [[]])[0]
            if actual[:len(expected)] != expected:
                raise SheetsWriteError(
                    f"Header mismatch in '{sheet_name}'; refusing to write",
                    definite=True,
                )
            result = (
                self._service.spreadsheets()
                .values()
                .append(
                    spreadsheetId=self._spreadsheet_id,
                    range=f"'{sheet_name}'!A:Z",
                    valueInputOption="USER_ENTERED",
                    insertDataOption="INSERT_ROWS",
                    body={"values": [row]},
                )
                .execute(num_retries=0)
            )
        except (HttpError, GoogleAuthError, OSError, TimeoutError) as error:
            # A timeout/5xx can happen after Google accepted the append. Never auto-retry it.
            if isinstance(error, HttpError) and 400 <= error.resp.status < 500 and error.resp.status not in (408, 429):
                raise SheetsWriteError(f"Google Sheets rejected the row: {error}", definite=True) from error
            raise SheetsWriteError(f"Google Sheets append outcome is uncertain: {error}", definite=False) from error

        updated_range = result.get("updates", {}).get("updatedRange")
        if not isinstance(updated_range, str) or not updated_range:
            raise SheetsWriteError("Google Sheets did not return an updated range; append outcome is uncertain", definite=False)
        return updated_range
