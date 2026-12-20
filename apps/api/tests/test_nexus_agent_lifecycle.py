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

class _ContinuationCollection:
    def __init__(self):
        self.document = None

    async def insert_one(self, document):
        if self.document is not None:
            raise RuntimeError("duplicate")
        self.document = dict(document)

    async def find_one_and_update(self, query, update, return_document=None):
        if self.document is None:
            return None
        for key, expected in query.items():
            actual = self.document.get(key)
            if isinstance(expected, dict) and "$in" in expected:
                if actual not in expected["$in"]:
                    return None
            elif isinstance(expected, dict) and "$gt" in expected:
                if actual is None or actual <= expected["$gt"]:
                    return None
            elif actual != expected:
                return None
        self.document.update(update.get("$set", {}))
        self.document["version"] += update.get("$inc", {}).get("version", 0)
        return dict(self.document)


def test_completed_checkpoint_is_terminal_and_cannot_be_loaded_for_resume():
    import asyncio
    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=object(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-terminal",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            payload={"stage": "before_provider", "history": []},
        )
        assert version == 1
        version = await store.save_continuation(
            **scope, expected_version=version,
            payload={"stage": "run_completed", "terminal_result": {"answer": "done"}},
        )
        assert version == 2
        assert continuations.document["status"] == "completed"
        with pytest.raises(NexusAgentLifecycleError, match="unavailable"):
            await store.load_continuation(**scope)

    asyncio.run(exercise())


def test_continuation_rejects_unknown_checkpoint_stage():
    import asyncio

    store = MongoNexusAgentLifecycleStore(
        continuations=_ContinuationCollection(), approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=object(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-stage",
    }

    async def exercise():
        with pytest.raises(NexusAgentLifecycleError, match="stage"):
            await store.save_continuation(
                **scope, expected_version=0, payload={"stage": "unknown"},
            )

    asyncio.run(exercise())

def test_claim_rejects_provider_response_checkpoint_with_ambiguous_tool_replay():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=object(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-ambiguous",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            payload={
                "stage": "provider_response",
                "history": [{"type": "function_call", "call_id": "call-1"}],
            },
        )
        with pytest.raises(NexusAgentLifecycleError, match="unsafe replay boundary"):
            await store.claim_continuation(**scope, expected_version=version)
        assert continuations.document["status"] == "interrupted"

    asyncio.run(exercise())


def test_claim_allows_only_completed_tool_round_checkpoint():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=object(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-safe",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            payload={"stage": "tool_round_completed", "history": []},
        )
        claimed = await store.claim_continuation(**scope, expected_version=version)
        assert claimed["status"] == "running"
        assert claimed["state"]["stage"] == "tool_round_completed"
        assert claimed["version"] == version + 1

    asyncio.run(exercise())

def test_failed_continuation_is_terminal_and_cannot_be_claimed():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=object(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-failed",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            payload={"stage": "before_provider", "history": []},
        )
        version = await store.fail_continuation(
            **scope, expected_version=version, failure_code="provider_error",
        )
        assert version == 2
        assert continuations.document["status"] == "failed"
        with pytest.raises(NexusAgentLifecycleError, match="unavailable"):
            await store.claim_continuation(**scope, expected_version=version)

    asyncio.run(exercise())

def test_approval_issue_rejects_malformed_tool_digest_and_scope():
    import asyncio

    store = _store()
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-approval",
        "tool_name": "workspace_write", "arguments_sha256": "z" * 64,
    }

    async def exercise():
        with pytest.raises(NexusAgentLifecycleError, match="digest"):
            await store.issue_approval(**scope)
        valid = {**scope, "arguments_sha256": "a" * 64, "actor_issuer": "http://invalid"}
        with pytest.raises(NexusAgentLifecycleError, match="identity"):
            await store.issue_approval(**valid)

    asyncio.run(exercise())
