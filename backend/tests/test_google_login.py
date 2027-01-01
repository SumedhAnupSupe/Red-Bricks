from unittest.mock import patch

from fastapi import HTTPException

from app.db.session import get_db
from app.models.identity import User
from app.services.google_login import verified_subject
from tests.test_auth_api import build_client

TOKEN='synthetic-test-id-token-only'

def test_google_link_login_and_disabled_employee():
    c=build_client()
    pair=c.post('/api/v1/auth/login',json={'username':'employee','password':'employee-test-password-123'}).json()
    headers={'Authorization':'Bearer '+pair['access_token']}
    with patch('app.api.routes.auth.verified_subject',return_value='google-subject-1'):
        assert c.post('/api/v1/auth/google',json={'id_token':TOKEN}).status_code==403
        assert c.post('/api/v1/auth/google/link',headers=headers,json={'id_token':TOKEN,'password':'wrong'}).status_code==401
        assert c.post('/api/v1/auth/google/link',headers=headers,json={'id_token':TOKEN,'password':'employee-test-password-123'}).status_code==204
        login=c.post('/api/v1/auth/google',json={'id_token':TOKEN})
        assert login.status_code==200
        me=c.get('/api/v1/auth/me',headers={'Authorization':'Bearer '+login.json()['access_token']}).json()
        assert me['permissions']==['production'] and not me['is_admin']
        gen=c.app.dependency_overrides[get_db]();db=next(gen)
        user=db.query(User).filter_by(username='employee').one();user.is_active=False;db.commit();gen.close()
        assert c.post('/api/v1/auth/google',json={'id_token':TOKEN}).status_code==403

def test_google_identity_cannot_be_linked_to_two_employees():
    c=build_client()
    with patch('app.api.routes.auth.verified_subject',return_value='same-google'):
        for name,expected in [('employee',204),('admin',409)]:
            password=name+'-test-password-123'
            pair=c.post('/api/v1/auth/login',json={'username':name,'password':password}).json()
            r=c.post('/api/v1/auth/google/link',headers={'Authorization':'Bearer '+pair['access_token']},json={'id_token':TOKEN,'password':password})
            assert r.status_code==expected

def test_verifier_uses_configured_audience_and_rejects_invalid_token():
    from types import SimpleNamespace

    import pytest
    with patch('app.services.google_login.get_settings',return_value=SimpleNamespace(google_login_client_id='expected-client')):
        with patch('app.services.google_login.id_token.verify_oauth2_token',return_value={'sub':'subject','email_verified':True}) as verify:
            assert verified_subject(TOKEN)=='subject'
            assert verify.call_args.kwargs['audience']=='expected-client'
        with patch('app.services.google_login.id_token.verify_oauth2_token',side_effect=ValueError):
            with pytest.raises(HTTPException) as e: verified_subject(TOKEN)
            assert e.value.status_code==401
        with patch('app.services.google_login.id_token.verify_oauth2_token',return_value={'sub':'subject','email_verified':False}), pytest.raises(HTTPException):
            verified_subject(TOKEN)
