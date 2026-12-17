import base64
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from odei_api.config import Settings
from odei_api.services import nexus_mcp_credentials as credentials


def principal():
    return SimpleNamespace(issuer="https://identity.example", subject="alice")


def test_mcp_credential_encryption_is_bound_to_user_project_and_server(monkeypatch):
    monkeypatch.setattr(
        credentials, "settings",
        Settings(nexus_mcp_credentials_encryption_key=SecretStr(base64.b64encode(b"k" * 32).decode())),
    )
    actor = principal()
    encrypted = credentials._encrypt(
        "mcp-user-token-0123456789",
        organization_id="org-1", project_id="project-1",
        principal=actor, server_id="docs",
    )
    assert "mcp-user-token" not in str(encrypted)
    assert credentials._decrypt(
        encrypted, organization_id="org-1", project_id="project-1",
        principal=actor, server_id="docs",
    ) == "mcp-user-token-0123456789"
    with pytest.raises(HTTPException) as error:
        credentials._decrypt(
            encrypted, organization_id="org-1", project_id="project-2",
            principal=actor, server_id="docs",
        )
    assert error.value.status_code == 503


def test_mcp_credential_encryption_rejects_missing_key_and_non_printable_tokens(monkeypatch):
    monkeypatch.setattr(credentials, "settings", Settings())
    with pytest.raises(HTTPException) as missing:
        credentials._encrypt(
            "mcp-user-token-0123456789", organization_id="org-1",
            project_id="project-1", principal=principal(), server_id="docs",
        )
    assert missing.value.status_code == 503

    monkeypatch.setattr(
        credentials, "settings",
        Settings(nexus_mcp_credentials_encryption_key=SecretStr(base64.b64encode(b"k" * 32).decode())),
    )
    with pytest.raises(HTTPException) as invalid:
        credentials._encrypt(
            "bad token with spaces", organization_id="org-1",
            project_id="project-1", principal=principal(), server_id="docs",
        )
    assert invalid.value.status_code == 422


def test_mcp_credential_encryption_key_requires_exactly_32_bytes():
    with pytest.raises(ValueError):
        Settings(nexus_mcp_credentials_encryption_key=base64.b64encode(b"short").decode())
