import json
from types import SimpleNamespace

import pytest
from google.oauth2.credentials import Credentials

from app.services.google_credentials import configured_credentials_json, load_credentials


def test_personal_google_credentials_load_without_network():
    raw = json.dumps({'type': 'authorized_user', 'client_id': 'local-test', 'client_secret': 'local-secret', 'refresh_token': 'local-refresh'})
    result = load_credentials(raw, ['https://www.googleapis.com/auth/drive.file'])
    assert isinstance(result, Credentials)
    assert result.refresh_token == 'local-refresh'


def test_oauth_file_must_be_private(tmp_path):
    path = tmp_path / 'credentials.json'
    path.write_text('{}')
    settings = SimpleNamespace(google_oauth_token_file=str(path), google_service_account_json=None)
    path.chmod(0o644)
    with pytest.raises(ValueError, match='private'):
        configured_credentials_json(settings)
    path.chmod(0o600)
    assert configured_credentials_json(settings) == '{}'


def test_unknown_google_credential_type_rejected():
    with pytest.raises(ValueError, match='Unsupported'):
        load_credentials('{"type":"external_account"}', [])


def test_cloud_oauth_secret_does_not_require_local_file():
    from pydantic import SecretStr
    settings = SimpleNamespace(google_oauth_credentials_json=SecretStr('{"type":"authorized_user"}'), google_oauth_token_file='/unavailable/local/file', google_service_account_json=None)
    assert configured_credentials_json(settings) == '{"type":"authorized_user"}'
