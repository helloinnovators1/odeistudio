import base64

import pytest
from pydantic import SecretStr

from odei_api.config import Settings
from odei_api.services import nexus_agent_checkpoints as checkpoints


@pytest.fixture
def encryption_settings(monkeypatch):
    settings = Settings(
        nexus_agent_checkpoint_encryption_key=SecretStr(
            base64.b64encode(b"c" * 32).decode("ascii")
        )
    )
    monkeypatch.setattr(checkpoints, "get_settings", lambda: settings)
    return settings


def scope(**overrides):
    values = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "owner_issuer": "https://identity.example",
        "owner_subject": "user-1",
        "run_id": "run-1",
    }
    values.update(overrides)
    return values


def test_checkpoint_round_trip_and_ciphertext_does_not_contain_prompt(encryption_settings):
    continuation = {
        "messages": [{"role": "user", "content": "private workspace prompt"}],
        "provider": {"response_id": "resp_123"},
        "pending_tool": {"name": "workspace.write", "arguments": {"path": "src/a.py"}},
    }
    encrypted = checkpoints.encrypt_agent_checkpoint(continuation, **scope())
    assert "private workspace prompt" not in str(encrypted)
    assert "resp_123" not in str(encrypted)
    assert checkpoints.decrypt_agent_checkpoint(encrypted, **scope()) == continuation


@pytest.mark.parametrize(
    "changed_scope",
    [
        {"organization_id": "org-2"},
        {"project_id": "project-2"},
        {"owner_issuer": "https://other-identity.example"},
        {"owner_subject": "user-2"},
        {"run_id": "run-2"},
    ],
)
def test_checkpoint_ciphertext_cannot_be_moved_between_scopes(encryption_settings, changed_scope):
    encrypted = checkpoints.encrypt_agent_checkpoint({"messages": []}, **scope())
    with pytest.raises(checkpoints.AgentCheckpointError):
        checkpoints.decrypt_agent_checkpoint(encrypted, **scope(**changed_scope))


def test_checkpoint_rejects_tampering_and_missing_key(monkeypatch, encryption_settings):
    encrypted = checkpoints.encrypt_agent_checkpoint({"messages": []}, **scope())
    tampered = dict(encrypted)
    tampered["ciphertext"] = base64.b64encode(b"x" * 32).decode("ascii")
    with pytest.raises(checkpoints.AgentCheckpointError):
        checkpoints.decrypt_agent_checkpoint(tampered, **scope())

    monkeypatch.setattr(checkpoints, "get_settings", lambda: Settings())
    with pytest.raises(checkpoints.AgentCheckpointError):
        checkpoints.decrypt_agent_checkpoint(encrypted, **scope())


def test_checkpoint_rejects_non_json_and_oversized_payload(encryption_settings):
    with pytest.raises(checkpoints.AgentCheckpointError):
        checkpoints.encrypt_agent_checkpoint({"not_json": object()}, **scope())
    with pytest.raises(checkpoints.AgentCheckpointError):
        checkpoints.encrypt_agent_checkpoint({"payload": "x" * (256 * 1024)}, **scope())


def test_checkpoint_scope_metadata_is_exact(encryption_settings):
    document = scope()
    assert checkpoints.checkpoint_scope_matches(document, **scope())
    assert not checkpoints.checkpoint_scope_matches(document, **scope(owner_subject="other"))


@pytest.mark.parametrize("invalid_version", [True, 1.0, "1", None, 0, 2])
def test_checkpoint_rejects_noncanonical_format_versions(encryption_settings, invalid_version):
    encrypted = checkpoints.encrypt_agent_checkpoint({"messages": []}, **scope())
    malformed = {**encrypted, "checkpoint_format": invalid_version}

    with pytest.raises(checkpoints.AgentCheckpointError, match="format is unsupported"):
        checkpoints.decrypt_agent_checkpoint(malformed, **scope())



def test_checkpoint_rejects_custom_mapping_subclasses(encryption_settings):
    class CustomDict(dict):
        def items(self):
            raise AssertionError("custom mapping method must not execute")

    with pytest.raises(checkpoints.AgentCheckpointError, match="continuation must be a JSON object"):
        checkpoints.encrypt_agent_checkpoint(CustomDict({"messages": []}), **scope())

    encrypted = checkpoints.encrypt_agent_checkpoint({"messages": []}, **scope())
    with pytest.raises(checkpoints.AgentCheckpointError, match="format is unsupported"):
        checkpoints.decrypt_agent_checkpoint(CustomDict(encrypted), **scope())

    with pytest.raises(checkpoints.AgentCheckpointError):
        checkpoints.checkpoint_scope_matches(CustomDict(scope()), **scope())


@pytest.mark.parametrize("field", ["organization_id", "project_id", "owner_issuer", "owner_subject", "run_id"])
def test_checkpoint_scope_rejects_string_subclasses(encryption_settings, field):
    class CustomString(str):
        pass

    values = scope()
    values[field] = CustomString(values[field])
    with pytest.raises(checkpoints.AgentCheckpointError, match=f"invalid checkpoint {field}"):
        checkpoints.encrypt_agent_checkpoint({"messages": []}, **values)


@pytest.mark.parametrize("field", ["nonce", "ciphertext", "continuation_sha256"])
def test_checkpoint_rejects_string_subclasses_in_ciphertext_envelope(encryption_settings, field):
    class CustomString(str):
        pass

    encrypted = checkpoints.encrypt_agent_checkpoint({"messages": []}, **scope())
    encrypted[field] = CustomString(encrypted[field])
    with pytest.raises(checkpoints.AgentCheckpointError, match="authentication or decoding failed"):
        checkpoints.decrypt_agent_checkpoint(encrypted, **scope())


def test_checkpoint_rejects_string_subclass_in_algorithm_field(encryption_settings):
    class CustomString(str):
        pass

    encrypted = checkpoints.encrypt_agent_checkpoint({"messages": []}, **scope())
    encrypted["encryption_algorithm"] = CustomString(encrypted["encryption_algorithm"])

    with pytest.raises(checkpoints.AgentCheckpointError, match="format is unsupported"):
        checkpoints.decrypt_agent_checkpoint(encrypted, **scope())
