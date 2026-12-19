import base64
import os

import pytest

from odei_api.services.nexus_agent_lifecycle import (
    MongoNexusAgentLifecycleStore,
    NexusAgentLifecycleError,
    _scope_aad,
    decode_lifecycle_key,
)


def _store():
    return MongoNexusAgentLifecycleStore(
        continuations=object(), approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=object(),
    )


def test_lifecycle_key_requires_exact_256_bit_base64():
    key = os.urandom(32)
    assert decode_lifecycle_key(base64.b64encode(key).decode()) == key
    for invalid in (None, "", "not-base64", base64.b64encode(b"short").decode()):
        with pytest.raises(NexusAgentLifecycleError):
            decode_lifecycle_key(invalid)


def test_continuation_envelope_is_authenticated_and_encrypted():
    store = _store()
    aad = _scope_aad(
        organization_id="org", project_id="project", conversation_id="conversation",
        actor_issuer="https://identity.example", actor_subject="user", run_id="run",
    )
    payload = {"history": [{"role": "user", "content": "hello"}], "round": 1}
    envelope = store._encrypt(payload, aad)
    assert "hello" not in envelope["ciphertext"]
    assert store._decrypt(envelope, aad) == payload


def test_continuation_cannot_be_decrypted_under_another_identity_or_project():
    store = _store()
    aad = _scope_aad(
        organization_id="org", project_id="project", conversation_id="conversation",
        actor_issuer="https://identity.example", actor_subject="user", run_id="run",
    )
    envelope = store._encrypt({"round": 2}, aad)
    other_scope = _scope_aad(
        organization_id="org", project_id="other-project", conversation_id="conversation",
        actor_issuer="https://identity.example", actor_subject="user", run_id="run",
    )
    with pytest.raises(NexusAgentLifecycleError):
        store._decrypt(envelope, other_scope)


def test_continuation_tampering_is_rejected():
    store = _store()
    aad = _scope_aad(
        organization_id="org", project_id="project", conversation_id="conversation",
        actor_issuer="https://identity.example", actor_subject="user", run_id="run",
    )
    envelope = store._encrypt({"round": 2}, aad)
    raw = bytearray(base64.b64decode(envelope["ciphertext"]))
    raw[-1] ^= 0x01
    envelope["ciphertext"] = base64.b64encode(raw).decode()
    with pytest.raises(NexusAgentLifecycleError):
        store._decrypt(envelope, aad)
