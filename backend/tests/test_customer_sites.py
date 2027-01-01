from uuid import UUID, uuid4

import pytest

from app.db.session import get_db
from app.models.outbox import SpreadsheetOutbox
from app.services.sheets import GoogleSheetsAdapter
from tests.test_customers_api import build_client, token_for


@pytest.fixture
def setup():
    client = build_client()
    admin = {'Authorization': 'Bearer ' + token_for(client, 'admin', 'admin-test-password-123')}
    sales = {'Authorization': 'Bearer ' + token_for(client, 'sales', 'sales-test-password-123')}
    customer = client.post('/api/v1/admin/customers', headers=admin, json={'name': 'Builder बिल्डर'}).json()
    base = f"/api/v1/admin/customers/{customer['id']}/sites"
    sites = [client.post(base, headers=admin, json={'name': name}).json() for name in ['Site A', 'साइट B']]
    return client, admin, sales, customer, base, sites


def rate(client, admin, base, site, amount, size='4_inch', day='2027-01-01'):
    return client.post(f"{base}/{site['id']}/rates", headers=admin, json={'brick_size': size, 'rate_per_1000': amount, 'effective_from': day})


def sale(customer, site):
    return {'idempotency_key': str(uuid4()), 'challan_number': 'SITE-TEST', 'sale_date': '2027-01-02', 'vehicle_number': 'TEST', 'customer_id': customer['id'], 'site_id': site['id'], 'brick_size': '4_inch', 'quantity_4_inch': 1000, 'kiln_4_inch': '4"-3'}


def test_site_rates_are_isolated_effective_dated_and_snapshotted(setup):
    client, admin, sales, customer, base, sites = setup
    assert rate(client, admin, base, sites[0], '4000').status_code == 201
    assert rate(client, admin, base, sites[1], '5000').status_code == 201
    assert rate(client, admin, base, sites[0], '9000', day='2027-02-01').status_code == 201
    payload = sale(customer, sites[0])
    first = client.post('/api/v1/sales', headers=sales, json=payload)
    assert first.status_code == 201
    assert first.json()['rate_4_inch_snapshot'] == '4000.00'
    second = client.post('/api/v1/sales', headers=sales, json=sale(customer, sites[1]))
    assert second.json()['rate_4_inch_snapshot'] == '5000.00'
    assert client.patch(f"{base}/{sites[0]['id']}", headers=admin, json={'name': 'Renamed', 'is_active': False}).status_code == 200
    replay = client.post('/api/v1/sales', headers=sales, json=payload)
    assert replay.status_code == 200
    assert replay.json()['site_name_snapshot'] == 'Site A'
    assert replay.json()['rate_4_inch_snapshot'] == '4000.00'
    payload['site_id'] = sites[1]['id']
    assert client.post('/api/v1/sales', headers=sales, json=payload).status_code == 409
    # Export preserves the original site name and all existing Sheet columns.
    generator = client.app.dependency_overrides[get_db]()
    db = next(generator)
    try:
        job = db.query(SpreadsheetOutbox).filter_by(idempotency_key=UUID(first.json()['idempotency_key'])).one()
        adapter = object.__new__(GoogleSheetsAdapter)
        adapter._layout = 'live_copy'
        _, row = adapter.row_for_submission(db, job)
        assert row[4] == 'Builder बिल्डर — Site A'
        assert len(row) == 13
    finally:
        generator.close()


def test_missing_wrong_customer_inactive_site_and_missing_rates_rejected(setup):
    client, admin, sales, customer, base, sites = setup
    # A customer-level rate must never be used for a selected site.
    client.post(f"/api/v1/admin/customers/{customer['id']}/rates", headers=admin, json={'brick_size': '4_inch', 'rate_per_1000': '999', 'effective_from': '2027-01-01'})
    assert client.post('/api/v1/sales', headers=sales, json=sale(customer, sites[0])).status_code == 409
    rate(client, admin, base, sites[0], '4000')
    payload = sale(customer, sites[0]); del payload['site_id']
    assert client.post('/api/v1/sales', headers=sales, json=payload).status_code == 422
    other = client.post('/api/v1/admin/customers', headers=admin, json={'name': 'Other'}).json()
    assert client.post('/api/v1/sales', headers=sales, json=sale(other, sites[0])).status_code == 422
    client.patch(f"{base}/{sites[0]['id']}", headers=admin, json={'is_active': False})
    assert client.post('/api/v1/sales', headers=sales, json=sale(customer, sites[0])).status_code == 422
    active = client.get(f"/api/v1/customers/{customer['id']}/sites/active", headers=sales).json()
    assert [v['id'] for v in active] == [sites[1]['id']]


def test_site_admin_permissions_duplicates_and_customer_boundaries(setup):
    client, admin, sales, _customer, base, sites = setup
    assert client.post(base, headers=sales, json={'name': 'Unauthorized'}).status_code == 403
    assert client.get(f"{base}/{sites[0]['id']}/rates", headers=sales).status_code == 403
    assert client.post(base, headers=admin, json={'name': 'Site A'}).status_code == 409
    assert client.post(base, headers=admin, json={'name': '  '}).status_code == 422
    assert rate(client, admin, base, sites[0], '-1').status_code == 422
    assert rate(client, admin, base, sites[0], '4000').status_code == 201
    assert rate(client, admin, base, sites[0], '4001').status_code == 409
    wrong_base = f'/api/v1/admin/customers/{uuid4()}/sites'
    assert rate(client, admin, wrong_base, sites[0], '4000').status_code == 404


def test_mixed_brick_sale_requires_both_site_rates(setup):
    client, admin, sales, customer, base, sites = setup
    rate(client, admin, base, sites[0], '4000')
    payload = sale(customer, sites[0])
    payload.update(brick_size='6_inch', has_additional_4_inch=True, quantity_6_inch=500, kiln_6_inch='6"-1')
    assert client.post('/api/v1/sales', headers=sales, json=payload).status_code == 409
    rate(client, admin, base, sites[0], '6000', size='6_inch')
    created = client.post('/api/v1/sales', headers=sales, json=payload)
    assert created.status_code == 201
    assert created.json()['rate_4_inch_snapshot'] == '4000.00'
    assert created.json()['rate_6_inch_snapshot'] == '6000.00'
