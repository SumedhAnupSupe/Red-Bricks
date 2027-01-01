"""End-to-end API verification against the running local Red Bricks backend.

Uses unique test records only. Never prints credentials or tokens.
Run with ADMIN_USERNAME and ADMIN_PASSWORD supplied via a hidden shell prompt.
"""
import getpass
import os
import secrets
import sys
import uuid
from datetime import date
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "")
if not ADMIN_USERNAME and sys.stdin.isatty():
    ADMIN_USERNAME = input("Administrator username: ").strip()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

if not ADMIN_PASSWORD:
    if not sys.stdin.isatty():
        print("Run this script in an interactive terminal for the hidden password prompt.", file=sys.stderr)
        sys.exit(2)
    ADMIN_PASSWORD = getpass.getpass(f"Password for {ADMIN_USERNAME}: ")

# This runner deliberately tests the local pre-Google configuration only.
# Refuse configured Google destinations so synthetic pending jobs cannot be published.
os.chdir(Path(__file__).resolve().parents[1])
sys.path.insert(0, str(Path.cwd()))
from sqlalchemy.engine import make_url

from app.core.config import get_settings

settings = get_settings()
db_url = make_url(settings.database_url)
if db_url.host not in ("localhost", "127.0.0.1") or db_url.database != "redbricks":
    sys.exit("Refusing a database other than local redbricks.")
if settings.google_oauth_token_file or settings.google_spreadsheet_id or settings.google_service_account_json or settings.require_employee_photos:
    sys.exit("This pre-Google runner cannot verify configured Google integration; use dedicated live integration tests.")
print("Creates synthetic E2E records and pending outbox jobs in local redbricks only.")
suffix = uuid.uuid4().hex[:8]
client = httpx.Client(base_url=BASE, timeout=20.0)
results = []


def check(name, condition, detail=""):
    results.append((name, bool(condition), detail))
    print(f"[{'PASS' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    if not condition:
        print(f"Stopped: {len(results) - 1} passed, 1 failed. Later checks were not run.")
        print("Synthetic records already created remain in the local database.")
        client.close()
        sys.exit(1)


def login(username, password):
    response = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    return response


def auth(token):
    return {"Authorization": f"Bearer {token}"}


# 1. Health and docs
r = client.get("/health")
check("Health endpoint", r.status_code == 200 and r.json().get("status") == "ok")
check("OpenAPI docs", client.get("/docs").status_code == 200)

# 2. Authentication (admin login, invalid login, me, refresh, logout)
r = login(ADMIN_USERNAME, ADMIN_PASSWORD)
check("Admin login", r.status_code == 200 and "access_token" in r.json(), f"HTTP {r.status_code}")
if r.status_code != 200:
    print("Cannot continue without admin authentication.")
    sys.exit(1)
admin_tokens = r.json()
admin_headers = auth(admin_tokens["access_token"])

r = login(ADMIN_USERNAME, "definitely-wrong-password-12345")
check("Invalid login rejected", r.status_code == 401, f"HTTP {r.status_code}")

r = client.get("/api/v1/auth/me", headers=admin_headers)
check("Current user endpoint", r.status_code == 200 and r.json().get("is_admin") is True)
admin_id = r.json()["id"]

r = client.post("/api/v1/auth/refresh", json={"refresh_token": admin_tokens["refresh_token"]})
check("Refresh token rotation", r.status_code == 200 and r.json().get("refresh_token") != admin_tokens["refresh_token"])
new_admin_tokens = r.json()
r = client.post("/api/v1/auth/refresh", json={"refresh_token": admin_tokens["refresh_token"]})
check("Used refresh token rejected", r.status_code == 401)
admin_headers = auth(new_admin_tokens["access_token"])

r = client.post("/api/v1/auth/logout", headers=admin_headers, json={"refresh_token": new_admin_tokens["refresh_token"]})
check("Logout", r.status_code == 204, f"HTTP {r.status_code}")
admin_tokens = login(ADMIN_USERNAME, ADMIN_PASSWORD).json()
admin_headers = auth(admin_tokens["access_token"])

# 3. Admin: employee listing & creation, permission updates
r = client.get("/api/v1/admin/employees", headers=admin_headers)
check("Admin employee listing", r.status_code == 200 and any(u["id"] == admin_id for u in r.json()))

emp_username = f"e2e_prod_{suffix}"
emp_password = secrets.token_urlsafe(24)
r = client.post(
    "/api/v1/admin/employees",
    headers=admin_headers,
    json={"username": emp_username, "display_name": "E2E उत्पादन कर्मचारी", "temporary_password": emp_password, "permissions": ["production"]},
)
check("Admin creates employee", r.status_code == 201 and r.json()["permissions"] == ["production"], f"HTTP {r.status_code}")
if r.status_code != 201:
    sys.exit(1)
emp_id = r.json()["id"]

r = login(emp_username, emp_password)
check("Employee login", r.status_code == 200)
emp_headers = auth(r.json()["access_token"])

r = client.patch(f"/api/v1/admin/employees/{emp_id}", headers=admin_headers, json={"permissions": ["production", "sales", "worker_payment"]})
check("Admin updates permissions", r.status_code == 200 and set(r.json()["permissions"]) == {"production", "sales", "worker_payment"}, f"HTTP {r.status_code}")
# Re-login so the access token reflects the new token version/permissions
emp_headers = auth(login(emp_username, emp_password).json()["access_token"])

none_username = f"e2e_none_{suffix}"
none_password = secrets.token_urlsafe(24)
r = client.post(
    "/api/v1/admin/employees",
    headers=admin_headers,
    json={"username": none_username, "display_name": "E2E हक्क नसलेला", "temporary_password": none_password, "permissions": []},
)
check("Admin creates zero-permission employee", r.status_code == 201)
none_id = r.json()["id"]
none_headers = auth(login(none_username, none_password).json()["access_token"])

# 4. Customer and rate management
cust_name = f"E2E ग्राहक {suffix}"
r = client.post("/api/v1/admin/customers", headers=admin_headers, json={"name": cust_name})
check("Admin creates customer", r.status_code == 201 and r.json()["is_active"] is True, f"HTTP {r.status_code}")
cust_id = r.json()["id"]

for size, rate in [("4_inch", "3500.00"), ("6_inch", "4200.00")]:
    r = client.post(
        f"/api/v1/admin/customers/{cust_id}/rates",
        headers=admin_headers,
        json={"brick_size": size, "rate_per_1000": rate, "effective_from": "2026-01-01"},
    )
    check(f"Admin adds {size} rate", r.status_code == 201, f"HTTP {r.status_code}")
r = client.get(f"/api/v1/admin/customers/{cust_id}/rates", headers=admin_headers)
check("Rate history readable", r.status_code == 200 and len(r.json()) == 2)

r = client.get("/api/v1/customers/active", headers=emp_headers)
check("Sales employee sees active customer", r.status_code == 200 and any(c["id"] == cust_id for c in r.json()))

# 5. Employee forms — valid, invalid, idempotent, permission isolation
today = date.today().isoformat()
prod_key = str(uuid.uuid4())
prod_payload = {
    "idempotency_key": prod_key,
    "challan_number": f"E2E-P-{suffix}",
    "production_date": today,
    "worker_name": "E2E मजूर",
    "brick_size": "4_inch",
    "quantity_bricks": 2000,
    "cage_count": 4,
    "kiln_number": "K-1",
}
r = client.post("/api/v1/production", headers=emp_headers, json=prod_payload)
check("Production submission", r.status_code == 201, f"HTTP {r.status_code}")
prod_id = r.json().get("id") if r.status_code == 201 else None
r = client.post("/api/v1/production", headers=emp_headers, json=prod_payload)
check("Production idempotent retry", r.status_code == 200 and r.json().get("id") == prod_id, f"HTTP {r.status_code}")

r = client.post("/api/v1/production", headers=emp_headers, json={**prod_payload, "idempotency_key": str(uuid.uuid4()), "challan_number": ""})
check("Production validation error", r.status_code == 422, f"HTTP {r.status_code}")

sales_key = str(uuid.uuid4())
sales_payload = {
    "idempotency_key": sales_key,
    "challan_number": f"E2E-S-{suffix}",
    "sale_date": today,
    "vehicle_number": "MH12E2E",
    "customer_id": cust_id,
    "brick_size": "4_inch",
    "quantity_4_inch": 2000,
    "kiln_4_inch": "K-2",
}
r = client.post("/api/v1/sales", headers=emp_headers, json=sales_payload)
check("Sales submission", r.status_code == 201, f"HTTP {r.status_code}")
sale_id = r.json().get("id") if r.status_code == 201 else None
check("Rate snapshot stored", r.status_code == 201 and r.json().get("rate_4_inch_snapshot") == "3500.00" or (r.status_code == 201 and float(r.json().get("rate_4_inch_snapshot", 0)) == 3500.0))
r = client.post("/api/v1/sales", headers=emp_headers, json=sales_payload)
check("Sales idempotent retry", r.status_code == 200 and r.json().get("id") == sale_id, f"HTTP {r.status_code}")

pay_key = str(uuid.uuid4())
pay_payload = {
    "idempotency_key": pay_key,
    "payment_date": today,
    "worker_name": "E2E मजूर",
    "payment_type": "weekly_salary",
    "amount": "1250.50",
    "payment_info": "E2E test payment",
}
r = client.post("/api/v1/worker-payments", headers=emp_headers, json=pay_payload)
check("Worker-payment submission", r.status_code == 201, f"HTTP {r.status_code}")
pay_id = r.json().get("id") if r.status_code == 201 else None
r = client.post("/api/v1/worker-payments", headers=emp_headers, json=pay_payload)
check("Worker-payment idempotent retry", r.status_code == 200 and r.json().get("id") == pay_id, f"HTTP {r.status_code}")
bad_pay = {**pay_payload, "idempotency_key": str(uuid.uuid4()), "amount": "-100.00"}
r = client.post("/api/v1/worker-payments", headers=emp_headers, json=bad_pay)
check("Negative payment rejected", r.status_code == 422, f"HTTP {r.status_code}")

# Permission isolation
r = client.post("/api/v1/production", headers=none_headers, json={**prod_payload, "idempotency_key": str(uuid.uuid4())})
check("Zero-permission employee blocked on production", r.status_code == 403, f"HTTP {r.status_code}")
r = client.post("/api/v1/sales", headers=none_headers, json={**sales_payload, "idempotency_key": str(uuid.uuid4())})
check("Zero-permission employee blocked on sales", r.status_code == 403, f"HTTP {r.status_code}")
r = client.post("/api/v1/worker-payments", headers=none_headers, json={**pay_payload, "idempotency_key": str(uuid.uuid4())})
check("Zero-permission employee blocked on worker-payment", r.status_code == 403, f"HTTP {r.status_code}")
r = client.get("/api/v1/admin/production", headers=emp_headers)
check("Employee blocked from admin list", r.status_code == 403, f"HTTP {r.status_code}")

# Inactive customer cannot be used for new sales
r = client.patch(f"/api/v1/admin/customers/{cust_id}", headers=admin_headers, json={"is_active": False})
check("Admin deactivates customer", r.status_code == 200 and r.json()["is_active"] is False)
r = client.get("/api/v1/customers/active", headers=emp_headers)
check("Inactive customer hidden from sales dropdown", r.status_code == 200 and not any(c["id"] == cust_id for c in r.json()))
r = client.post("/api/v1/sales", headers=emp_headers, json={**sales_payload, "idempotency_key": str(uuid.uuid4())})
check("Inactive customer rejected on sales submit", r.status_code in (403, 422), f"HTTP {r.status_code}")
r = client.patch(f"/api/v1/admin/customers/{cust_id}", headers=admin_headers, json={"is_active": True})

# 6. Admin review, corrections, sync job visibility
r = client.get("/api/v1/admin/production", headers=admin_headers)
check("Admin production listing", r.status_code == 200 and any(p["id"] == prod_id for p in r.json()))
r = client.get("/api/v1/admin/sales", headers=admin_headers)
check("Admin sales listing", r.status_code == 200 and any(s["id"] == sale_id for s in r.json()))
r = client.get("/api/v1/admin/worker-payments", headers=admin_headers)
check("Admin worker-payment listing", r.status_code == 200 and any(p["id"] == pay_id for p in r.json()))

r = client.patch(
    f"/api/v1/admin/reviews/production/{prod_id}",
    headers=admin_headers,
    json={"status": "approved", "reason": "E2E verification approval"},
)
check("Admin approves with reason", r.status_code == 200, f"HTTP {r.status_code}")
r = client.get(f"/api/v1/admin/reviews/production/{prod_id}/history", headers=admin_headers)
check("Audit history readable", r.status_code == 200 and len(r.json()) >= 1)

r = client.patch(
    f"/api/v1/admin/corrections/worker_payment/{pay_id}",
    headers=admin_headers,
    json={"reason": "E2E verification correction", "changes": {"payment_info": "E2E corrected note"}},
)
check("Admin correction with reason", r.status_code == 200, f"HTTP {r.status_code}")
r = client.get(f"/api/v1/admin/reviews/worker_payment/{pay_id}/history", headers=admin_headers)
check("Correction audit history", r.status_code == 200 and len(r.json()) >= 1)

r = client.get("/api/v1/admin/sync-jobs", headers=admin_headers)
check("Admin sync-job visibility", r.status_code == 200 and len(r.json()) >= 3, f"jobs={len(r.json()) if r.status_code==200 else 'n/a'}")

# 7. API replay only: this does not verify Android offline queue persistence
r = client.post("/api/v1/production", headers=emp_headers, json=prod_payload)
check("API replay does not duplicate", r.status_code == 200 and r.json()["id"] == prod_id)
r = client.get("/api/v1/admin/production", headers=admin_headers)
check("No duplicate production record", sum(1 for p in r.json() if p["idempotency_key"] == prod_key) == 1)

# 8. Photos: graceful failure when Google Drive not configured
jpeg = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
r = client.post(
    "/api/v1/photos",
    headers=emp_headers,
    data={"submission_type": "production", "idempotency_key": str(uuid.uuid4())},
    files={"file": ("test.jpg", jpeg, "image/jpeg")},
)
check("Photo upload fails gracefully without Drive config", r.status_code == 503 and "not configured" in r.json().get("detail", ""), f"HTTP {r.status_code}")

# 9. Google Sheets sync: no live credentials, worker protected, jobs remain pending
r = client.post("/api/v1/internal/sync/run")
check("Unconfigured sync worker rejects execution", r.status_code == (401 if settings.sync_worker_secret else 503), f"HTTP {r.status_code}")
r = client.get("/api/v1/admin/sync-jobs", headers=admin_headers)
pending = [j for j in r.json() if j.get("status") == "pending"]
check("Outbox jobs pending (no live Sheets)", len(pending) >= 3, f"pending={len(pending)}")

# 10. Deactivate employee and verify disabled-account behaviour
r = client.patch(f"/api/v1/admin/employees/{emp_id}", headers=admin_headers, json={"is_active": False})
check("Admin deactivates employee", r.status_code == 200 and r.json()["is_active"] is False)
r = login(emp_username, emp_password)
check("Deactivated employee cannot log in", r.status_code == 403 or r.status_code == 401, f"HTTP {r.status_code}")

r = client.patch(f"/api/v1/admin/employees/{none_id}", headers=admin_headers, json={"is_active": False})
check("Zero-permission test account disabled", r.status_code == 200)
r = client.patch(f"/api/v1/admin/customers/{cust_id}", headers=admin_headers, json={"is_active": False})
check("Test customer disabled", r.status_code == 200)
client.post("/api/v1/auth/logout", json={"refresh_token": admin_tokens["refresh_token"]})
client.close()
passed = sum(1 for _, ok, _ in results if ok)
failed = len(results) - passed
print(f"\nSUMMARY: {passed} passed, {failed} failed, {len(results)} total")
sys.exit(0 if failed == 0 else 1)
