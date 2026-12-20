import base64
import os
from datetime import datetime, timedelta, timezone

import pytest

from odei_api.services.nexus_agent_lifecycle import (
    MongoNexusAgentLifecycleStore,
    NexusAgentLifecycleError,
    _canonical,
    _is_recoverable_checkpoint,
    _scope_aad,
    decode_lifecycle_key,
)

_RECOVERY_METADATA = {
    "model": "test-model",
    "mode": "agent",
    "workspace_files": [{"path": "src/main.py", "content": "print('ready')"}],
    "tool_schema_sha256": "a" * 64,
    "execution_context_sha256": "b" * 64,
    "history": [
        {"type": "function_call", "call_id": "call-1", "name": "read_file", "arguments": "{}"},
        {"type": "function_call_output", "call_id": "call-1", "output": "ready"},
    ],
    "tool_rounds": 1,
    "tool_calls": 1,
    "seen_call_ids": ["call-1"],
    "tool_names": ["read_file"],
}


class _AuthorizedProjects:
    async def find_one(self, _query):
        return {
            "organization_id": "org", "project_id": "project",
            "status": "active", "owner_issuer": "https://identity.example",
            "owner_subject": "user",
        }


class _AuthorizedMemberships:
    async def find_one(self, _query):
        return None


def _store():
    return MongoNexusAgentLifecycleStore(
        continuations=object(), approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(), project_memberships=_AuthorizedMemberships(),
    )


async def _request_and_acknowledge_worker_stop(store, scope, version, worker_id="worker-1", lease_id=None):
    lease_id = lease_id or "a" * 32
    requested = await store.request_continuation_stop(
        **scope, expected_version=version, worker_id=worker_id, worker_lease_id=lease_id,
    )
    return await store.acknowledge_continuation_stop(
        **scope, expected_version=requested["version"], worker_id=worker_id,
        stop_request_id=requested["stop_request_id"], worker_lease_id=lease_id,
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

    async def find_one(self, query, sort=None):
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
            else:
                if actual != expected:
                    return None
        return dict(self.document)

    async def insert_one(self, document):
        if self.document is not None:
            raise RuntimeError("duplicate")
        self.document = dict(document)

    async def find_one_and_update(self, query, update, return_document=None, session=None):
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
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(), project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-terminal",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            worker_lease_id="a" * 32,
            payload={"stage": "before_provider", "history": []},
        )
        assert version == 1
        version = await store.save_continuation(
            **scope, expected_version=version,
            worker_lease_id="a" * 32,
            payload={"stage": "run_completed", "history": [], "terminal_result": {"answer": "done"}},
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
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(), project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-stage",
    }

    async def exercise():
        with pytest.raises(NexusAgentLifecycleError, match="stage"):
            await store.save_continuation(
                **scope, expected_version=0, worker_lease_id="a" * 32,
            payload={"stage": "unknown"},
            )

    asyncio.run(exercise())

def test_claim_rejects_provider_response_checkpoint_with_ambiguous_tool_replay():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(), project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-ambiguous",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            worker_lease_id="a" * 32,
            payload={
                "stage": "provider_response",
                "history": [{"type": "function_call", "call_id": "call-1"}],
            },
        )
        assert continuations.document["status"] == "running"
        requested = await store.request_continuation_stop(
            **scope, expected_version=version, worker_lease_id="a" * 32,
            worker_id="worker-1",
        )
        with pytest.raises(NexusAgentLifecycleError, match="unsafe replay boundary"):
            await store.acknowledge_continuation_stop(
                **scope, expected_version=requested["version"], worker_id="worker-1",
                worker_lease_id="a" * 32,
                stop_request_id=requested["stop_request_id"],
            )
        with pytest.raises(NexusAgentLifecycleError, match="already claimed|unavailable"):
            await store.claim_continuation(**scope, expected_version=requested["version"])
        assert continuations.document["status"] == "stopping"

    asyncio.run(exercise())


def test_claim_allows_only_completed_tool_round_checkpoint():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(), project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-safe",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            worker_lease_id="a" * 32,
            payload={"stage": "tool_round_completed", "history": [], **_RECOVERY_METADATA},
        )
        assert continuations.document["status"] == "running"
        suspended = await _request_and_acknowledge_worker_stop(store, scope, version)
        assert suspended["status"] == "waiting"
        # Stop request preserves the checkpoint version; suspension acknowledgement advances it once.
        assert suspended["version"] == version + 1
        with pytest.raises(NexusAgentLifecycleError, match="version, owner, or status changed"):
            await store.save_continuation(
                **scope, expected_version=suspended["version"],
                worker_lease_id="a" * 32,
            payload={"stage": "before_provider", "history": []},
            )
        assert continuations.document["status"] == "waiting"
        assert continuations.document["version"] == suspended["version"]
        claimed = await store.claim_continuation(**scope, expected_version=suspended["version"])
        assert claimed["status"] == "running"
        assert claimed["state"]["stage"] == "tool_round_completed"
        assert claimed["version"] == suspended["version"] + 1

    asyncio.run(exercise())

def test_failed_continuation_is_terminal_and_cannot_be_claimed():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(), project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-failed",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            worker_lease_id="a" * 32,
            payload={"stage": "before_provider", "history": []},
        )
        version = await store.fail_continuation(
            **scope, expected_version=version, worker_lease_id="a" * 32,
            failure_code="provider_error",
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
        valid = {**scope, "arguments_sha256": "a" * 64, "actor_subject": ""}
        with pytest.raises(NexusAgentLifecycleError, match="identity"):
            await store.issue_approval(**valid)

    asyncio.run(exercise())


class _FakeTransaction:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class _FakeSession:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def start_transaction(self):
        return _FakeTransaction()


class _FakeMongoClient:
    def start_session(self):
        return _FakeSession()


class _ApprovalCollection:
    def __init__(self):
        self.documents = []

    async def find_one(self, query, sort=None):
        matches = [
            document for document in self.documents
            if all(document.get(key) == value for key, value in query.items())
        ]
        if sort:
            key, direction = sort[0]
            matches.sort(key=lambda document: document.get(key, 0), reverse=direction < 0)
        return dict(matches[0]) if matches else None

    async def insert_one(self, document, session=None):
        self.documents.append(dict(document))

    async def find_one_and_update(self, query, update, return_document=None):
        for document in self.documents:
            matched = True
            for key, expected in query.items():
                actual = document.get(key)
                if isinstance(expected, dict) and "$gt" in expected:
                    matched = actual is not None and actual > expected["$gt"]
                else:
                    matched = actual == expected
                if not matched:
                    break
            if matched:
                document.update(update.get("$set", {}))
                return dict(document)
        return None


def test_approval_is_bound_and_atomically_consumed_once():
    import asyncio

    approvals = _ApprovalCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=object(), approvals=approvals, evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(), project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-approval-once",
        "tool_name": "workspace_write", "arguments_sha256": "a" * 64,
    }

    async def exercise():
        approval_id = await store.issue_approval(**scope)
        await store.approve_approval(
            approval_id=approval_id, organization_id=scope["organization_id"],
            project_id=scope["project_id"], conversation_id=scope["conversation_id"],
            actor_issuer=scope["actor_issuer"], actor_subject=scope["actor_subject"],
            approver_issuer=scope["actor_issuer"], approver_subject=scope["actor_subject"],
        )
        with pytest.raises(NexusAgentLifecycleError, match="invalid"):
            await store.consume_approval(
                approval_id=approval_id, **{**scope, "project_id": "other-project"},
            )
        consumed = await store.consume_approval(approval_id=approval_id, **scope)
        assert consumed["status"] == "consumed"
        with pytest.raises(NexusAgentLifecycleError, match="already been consumed"):
            await store.consume_approval(approval_id=approval_id, **scope)

    asyncio.run(exercise())


def test_approval_consume_rejects_changed_arguments_without_burning_valid_approval():
    import asyncio

    approvals = _ApprovalCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=object(), approvals=approvals, evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(), project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-approval-digest",
        "tool_name": "workspace_write", "arguments_sha256": "b" * 64,
    }

    async def exercise():
        approval_id = await store.issue_approval(**scope)
        await store.approve_approval(
            approval_id=approval_id, organization_id=scope["organization_id"],
            project_id=scope["project_id"], conversation_id=scope["conversation_id"],
            actor_issuer=scope["actor_issuer"], actor_subject=scope["actor_subject"],
            approver_issuer=scope["actor_issuer"], approver_subject=scope["actor_subject"],
        )
        with pytest.raises(NexusAgentLifecycleError, match="mismatched"):
            await store.consume_approval(
                approval_id=approval_id, **{**scope, "arguments_sha256": "c" * 64},
            )
        consumed = await store.consume_approval(approval_id=approval_id, **scope)
        assert consumed["status"] == "consumed"

    asyncio.run(exercise())


def test_claim_marks_tampered_checkpoint_interrupted():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(), project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-tampered",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            worker_lease_id="a" * 32,
            payload={"stage": "before_provider", "history": []},
        )
        requested = await store.request_continuation_stop(
            **scope, expected_version=version, worker_lease_id="a" * 32,
            worker_id="worker-1",
        )
        envelope = continuations.document["encrypted_state"]
        ciphertext = bytearray(base64.b64decode(envelope["ciphertext"]))
        ciphertext[-1] ^= 1
        envelope["ciphertext"] = base64.b64encode(ciphertext).decode()
        with pytest.raises(NexusAgentLifecycleError, match="decryption failed"):
            await store.acknowledge_continuation_stop(
                **scope, expected_version=requested["version"], worker_id="worker-1",
                worker_lease_id="a" * 32,
                stop_request_id=requested["stop_request_id"],
            )
        assert continuations.document["status"] == "interrupted"

    asyncio.run(exercise())
class _RevokedProjects:
    async def find_one(self, _query):
        return None


def test_recovery_rechecks_current_project_membership_before_claim():
    import asyncio

    store = MongoNexusAgentLifecycleStore(
        continuations=_ContinuationCollection(), approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_RevokedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-revoked",
    }

    async def exercise():
        with pytest.raises(NexusAgentLifecycleError, match="no longer authorized"):
            await store.claim_continuation(**scope, expected_version=1)

    asyncio.run(exercise())



def test_revoked_project_access_blocks_continuation_load_and_approval_issue():
    import asyncio

    revoked = MongoNexusAgentLifecycleStore(
        continuations=_ContinuationCollection(), approvals=_ApprovalCollection(),
        evidence=object(), key=os.urandom(32), client=object(),
        projects=_RevokedProjects(), project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-revoked-boundaries",
    }

    async def exercise():
        with pytest.raises(NexusAgentLifecycleError, match="no longer authorized"):
            await revoked.load_continuation(**scope)
        with pytest.raises(NexusAgentLifecycleError, match="no longer authorized"):
            await revoked.issue_approval(
                **scope, tool_name="workspace_write", arguments_sha256="a" * 64,
            )

    asyncio.run(exercise())

def test_revoked_project_access_blocks_every_continuation_mutation():
    import asyncio

    revoked = MongoNexusAgentLifecycleStore(
        continuations=_ContinuationCollection(), approvals=_ApprovalCollection(),
        evidence=object(), key=os.urandom(32), client=object(),
        projects=_RevokedProjects(), project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-revoked-mutations",
    }

    async def exercise():
        with pytest.raises(NexusAgentLifecycleError, match="no longer authorized"):
            await revoked.save_continuation(
                **scope, expected_version=0,
                worker_lease_id="a" * 32,
            payload={"stage": "before_provider", "history": []},
            )
        with pytest.raises(NexusAgentLifecycleError, match="no longer authorized"):
            await revoked.complete_continuation(
                **scope, expected_version=1, worker_lease_id="a" * 32,
            result={"answer": "must not persist"},
            )
        with pytest.raises(NexusAgentLifecycleError, match="no longer authorized"):
            await revoked.fail_continuation(
                **scope, expected_version=1, worker_lease_id="a" * 32,
            failure_code="must_not_mutate",
            )

    asyncio.run(exercise())

def test_lifecycle_canonical_json_rejects_non_finite_numbers():
    for value in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(NexusAgentLifecycleError, match="canonical JSON"):
            _canonical({"value": value})



def test_revoked_project_access_blocks_evidence_persistence():
    import asyncio

    evidence = _ApprovalCollection()
    revoked = MongoNexusAgentLifecycleStore(
        continuations=object(), approvals=object(), evidence=evidence,
        key=os.urandom(32), client=object(), projects=_RevokedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-revoked-evidence",
    }

    async def exercise():
        with pytest.raises(NexusAgentLifecycleError, match="no longer authorized"):
            await revoked.append_evidence(
                **scope, worker_lease_id="a" * 32,
                sequence=1, event_type="tool_result",
                evidence={"result_sha256": "a" * 64},
            )
        assert evidence.documents == []

    asyncio.run(exercise())


def test_continuation_payload_rejects_invalid_counters_call_ids_and_oversize_state():
    store = _store()
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-invalid-payload",
    }

    async def exercise():
        invalid_payloads = (
            {"stage": "before_provider", "history": [], "tool_calls": True},
            {"stage": "before_provider", "history": [], "tool_rounds": 7},
            {"stage": "tool_round_completed", "history": [], "seen_call_ids": ["x", "x"]},
            {"stage": "tool_round_completed", "history": [], "tool_names": [""]},
            {"stage": "before_provider", "history": "not-an-array"},
            {"stage": "before_provider", "history": [], "extra": "x" * 1_000_001},
        )
        for index, payload in enumerate(invalid_payloads):
            with pytest.raises(NexusAgentLifecycleError):
                await store.save_continuation(
                    **{**scope, "run_id": f"{scope['run_id']}-{index}"},
                    expected_version=0, worker_lease_id="a" * 32,
            payload=payload,
                )

    import asyncio
    asyncio.run(exercise())


def test_all_encrypted_lifecycle_payloads_share_the_size_limit():
    store = _store()
    with pytest.raises(NexusAgentLifecycleError, match="size limit"):
        store._encrypt({"payload": "x" * 1_000_001}, b"test-scope")


def test_live_continuation_cannot_be_claimed_before_atomic_suspension():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-live-not-claimable",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            worker_lease_id="a" * 32,
            payload={"stage": "before_provider", "history": []},
        )
        assert continuations.document["status"] == "running"
        with pytest.raises(NexusAgentLifecycleError, match="already claimed|unavailable"):
            await store.claim_continuation(**scope, expected_version=version)
        assert continuations.document["status"] == "running"

    asyncio.run(exercise())


def test_waiting_continuation_cannot_be_completed_or_failed_without_recovery_claim():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-waiting-terminal-transition",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            worker_lease_id="a" * 32,
            payload={"stage": "before_provider", "history": [], **_RECOVERY_METADATA},
        )
        suspended = await _request_and_acknowledge_worker_stop(store, scope, version)
        assert continuations.document["status"] == "waiting"
        with pytest.raises(NexusAgentLifecycleError, match="cannot be completed"):
            await store.complete_continuation(
                **scope, expected_version=suspended["version"],
                worker_lease_id="a" * 32,
            result={"answer": "must not be accepted"},
            )
        with pytest.raises(NexusAgentLifecycleError, match="cannot be failed"):
            await store.fail_continuation(
                **scope, expected_version=suspended["version"],
                worker_lease_id="a" * 32,
            failure_code="must_not_be_accepted",
            )
        assert continuations.document["status"] == "waiting"
        assert continuations.document["version"] == suspended["version"]

    asyncio.run(exercise())


@pytest.mark.parametrize("payload", [
    {"stage": "before_provider", "history": [], "unexpected": "field"},
    {"stage": "before_provider", "history": [], "terminal_result": {"answer": "no"}},
    {"stage": "run_completed", "history": []},
    {"stage": "run_completed", "history": [], "terminal_result": "not-an-object"},
    {"stage": "tool_round_completed", "history": [], "tool_calls": 0, "seen_call_ids": ["call-1"]},
    {"stage": "tool_round_completed", "history": [], "tool_calls": 0, "tool_names": ["read_file"]},
])
def test_continuation_rejects_inconsistent_or_unrecognized_checkpoint_shapes(payload):
    from odei_api.services.nexus_agent_lifecycle import _validate_continuation_payload

    with pytest.raises(NexusAgentLifecycleError):
        _validate_continuation_payload(payload)


def test_continuation_accepts_runtime_checkpoint_contract():
    from odei_api.services.nexus_agent_lifecycle import _validate_continuation_payload

    assert _validate_continuation_payload({
        "stage": "tool_round_completed",
        "history": [{"type": "function_call_output", "call_id": "call-1", "output": "ok"}],
        "tool_rounds": 1,
        "tool_calls": 1,
        "seen_call_ids": ["call-1"],
        "tool_names": ["read_attached_excerpt"],
        # nexus_inspection.persist_continuation adds these before durable save.
        "model": "test-model",
        "mode": "agent",
    }) == "tool_round_completed"
    assert _validate_continuation_payload({
        "stage": "run_completed", "history": [],
        "tool_rounds": 0, "tool_calls": 0,
        "seen_call_ids": [], "tool_names": [],
        "terminal_result": {"answer": "done"},
    }) == "run_completed"



@pytest.mark.parametrize("metadata", [
    {"model": ""},
    {"model": "x" * 257},
    {"model": 7},
    {"mode": "root"},
    {"mode": ""},
    {"mode": 1},
])
def test_continuation_rejects_invalid_runtime_metadata(metadata):
    from odei_api.services.nexus_agent_lifecycle import _validate_continuation_payload

    with pytest.raises(NexusAgentLifecycleError):
        _validate_continuation_payload({
            "stage": "before_provider",
            "history": [{"role": "user", "content": "inspect"}],
            **metadata,
        })



@pytest.mark.parametrize("workspace_files", [
    [],
    [{"path": "../secret.txt", "content": "x"}],
    [{"path": "src\\\\secret.txt", "content": "x"}],
    [{"path": "src/\x00secret.txt", "content": "x"}],
    [{"path": "src/a.py", "content": "x"}, {"path": "SRC/A.PY", "content": "y"}],
    [{"path": "src/a.py", "content": "x", "extra": "no"}],
    [{"path": "src/a.py", "content": "x" * 8001}],
])
def test_continuation_rejects_invalid_attached_workspace_context(workspace_files):
    from odei_api.services.nexus_agent_lifecycle import _validate_continuation_payload

    with pytest.raises(NexusAgentLifecycleError):
        _validate_continuation_payload({
            "stage": "before_provider",
            "history": [{"role": "user", "content": "inspect"}],
            "model": "test-model",
            "mode": "agent",
            "workspace_files": workspace_files,
        })


def test_continuation_accepts_bounded_attached_workspace_context():
    from odei_api.services.nexus_agent_lifecycle import _validate_continuation_payload

    assert _validate_continuation_payload({
        "stage": "before_provider",
        "history": [{"role": "user", "content": "inspect"}],
        "model": "test-model",
        "mode": "agent",
        "workspace_files": [{"path": "src/main.py", "content": "print('ok')"}],
    }) == "before_provider"


def test_continuation_rejects_invalid_tool_schema_fingerprint():
    from odei_api.services.nexus_agent_lifecycle import _validate_continuation_payload

    for fingerprint in ("", "g" * 64, "a" * 63, 7):
        with pytest.raises(NexusAgentLifecycleError, match="fingerprint"):
            _validate_continuation_payload({
                "stage": "before_provider", "history": [],
                "tool_schema_sha256": fingerprint,
            })

def test_worker_stop_acknowledgement_is_bound_to_worker_and_consumed_once():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-worker-ack-binding",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0,
            worker_lease_id="a" * 32,
            payload={"stage": "before_provider", "history": [], **_RECOVERY_METADATA},
        )
        requested = await store.request_continuation_stop(
            **scope, expected_version=version, worker_lease_id="a" * 32,
            worker_id="worker-1",
        )
        with pytest.raises(NexusAgentLifecycleError, match="stale, mismatched"):
            await store.acknowledge_continuation_stop(
                **scope, expected_version=requested["version"], worker_id="worker-2",
                worker_lease_id="a" * 32,
                stop_request_id=requested["stop_request_id"],
            )
        assert continuations.document["status"] == "stopping"
        acknowledged = await store.acknowledge_continuation_stop(
            **scope, expected_version=requested["version"], worker_id="worker-1",
            worker_lease_id="a" * 32,
                stop_request_id=requested["stop_request_id"],
        )
        assert acknowledged["status"] == "waiting"
        with pytest.raises(NexusAgentLifecycleError, match="stale, mismatched"):
            await store.acknowledge_continuation_stop(
                **scope, expected_version=requested["version"], worker_id="worker-1",
                worker_lease_id="a" * 32,
                stop_request_id=requested["stop_request_id"],
            )

    asyncio.run(exercise())


def test_worker_lease_fences_checkpoint_terminal_and_evidence_writes():
    import asyncio

    continuations = _ContinuationCollection()
    evidence = _ApprovalCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=evidence,
        key=os.urandom(32), client=_FakeMongoClient(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-lease-fence",
    }
    active_lease = "a" * 32
    stale_lease = "b" * 32

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0, worker_lease_id=active_lease,
            payload={"stage": "before_provider", "history": []},
        )
        with pytest.raises(NexusAgentLifecycleError, match="version, owner, or status changed"):
            await store.save_continuation(
                **scope, expected_version=version, worker_lease_id=stale_lease,
                payload={"stage": "before_provider", "history": [{"role": "user", "content": "stale"}]},
            )
        with pytest.raises(NexusAgentLifecycleError, match="active worker lease"):
            await store.append_evidence(
                **scope, sequence=1, event_type="tool_result",
                worker_lease_id=stale_lease, evidence={"result_sha256": "a" * 64},
            )
        with pytest.raises(NexusAgentLifecycleError, match="current version or scope"):
            await store.complete_continuation(
                **scope, expected_version=version, worker_lease_id=stale_lease,
                result={"answer": "stale worker"},
            )
        assert continuations.document["status"] == "running"
        version = await store.save_continuation(
            **scope, expected_version=version, worker_lease_id=active_lease,
            payload={"stage": "before_provider", "history": [{"role": "user", "content": "current"}]},
        )
        assert version == 2
        await store.append_evidence(
            **scope, sequence=1, event_type="tool_result",
            worker_lease_id=active_lease, evidence={"result_sha256": "b" * 64},
        )
        assert len(evidence.documents) == 1
        assert await store.next_evidence_sequence(**scope) == 2

    asyncio.run(exercise())


def test_claim_rotates_worker_lease_and_rejects_previous_worker():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-lease-rotation",
    }
    old_lease = "c" * 32

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0, worker_lease_id=old_lease,
            payload={"stage": "tool_round_completed", "history": [], **_RECOVERY_METADATA},
        )
        suspended = await _request_and_acknowledge_worker_stop(
            store, scope, version, lease_id=old_lease,
        )
        claimed = await store.claim_continuation(
            **scope, expected_version=suspended["version"],
        )
        new_lease = claimed["worker_lease_id"]
        assert len(new_lease) == 32 and new_lease != old_lease
        with pytest.raises(NexusAgentLifecycleError, match="version, owner, or status changed"):
            await store.save_continuation(
                **scope, expected_version=claimed["version"], worker_lease_id=old_lease,
                payload={"stage": "before_provider", "history": []},
            )
        next_version = await store.save_continuation(
            **scope, expected_version=claimed["version"], worker_lease_id=new_lease,
            payload={"stage": "before_provider", "history": []},
        )
        assert next_version == claimed["version"] + 1

    asyncio.run(exercise())


def test_worker_can_persist_safe_boundary_while_stop_is_pending_then_acknowledge():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-stop-boundary",
    }
    lease = "d" * 32

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0, worker_lease_id=lease,
            payload={"stage": "provider_response", "history": []},
        )
        requested = await store.request_continuation_stop(
            **scope, expected_version=version, worker_id="worker-1",
            worker_lease_id=lease,
        )
        assert requested["status"] == "stopping"
        # The worker must be allowed to finish the in-flight operation and
        # persist the resulting safe boundary without reopening the run.
        safe_version = await store.save_continuation(
            **scope, expected_version=requested["version"], worker_lease_id=lease,
            payload={"stage": "tool_round_completed", "history": [], **_RECOVERY_METADATA},
        )
        assert continuations.document["status"] == "stopping"
        acknowledged = await store.acknowledge_continuation_stop(
            **scope, expected_version=safe_version, worker_id="worker-1",
            stop_request_id=requested["stop_request_id"], worker_lease_id=lease,
        )
        assert acknowledged["status"] == "waiting"
        assert acknowledged["state"]["stage"] == "tool_round_completed"
        assert continuations.document["active_worker_lease_id"] is None

    asyncio.run(exercise())


def test_expired_worker_is_reclaimed_only_from_safe_checkpoint_and_lease_rotates():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-expired-safe",
    }
    old_lease = "e" * 32

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0, worker_lease_id=old_lease,
            payload={"stage": "tool_round_completed", "history": [], **_RECOVERY_METADATA},
        )
        continuations.document["expires_at"] = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1)
        claimed = await store.claim_continuation(
            **scope, expected_version=version,
        )
        assert claimed["status"] == "running"
        assert claimed["version"] == version + 2
        assert claimed["worker_lease_id"] != old_lease
        assert continuations.document["active_worker_lease_id"] == claimed["worker_lease_id"]
        assert continuations.document["expires_at"] > datetime.now(timezone.utc)

    asyncio.run(exercise())


def test_expired_worker_with_unsafe_checkpoint_is_interrupted_not_replayed():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-expired-unsafe",
    }
    lease = "f" * 32

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0, worker_lease_id=lease,
            payload={"stage": "provider_response", "history": []},
        )
        continuations.document["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        with pytest.raises(NexusAgentLifecycleError, match="unsafe or unauthenticatable"):
            await store.claim_continuation(**scope, expected_version=version)
        assert continuations.document["status"] == "interrupted"
        assert continuations.document["active_worker_lease_id"] is None

    asyncio.run(exercise())


def test_expired_legacy_continuation_without_worker_lease_is_interrupted():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-legacy-expired",
    }

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0, worker_lease_id="1" * 32,
            payload={"stage": "tool_round_completed", "history": [], **_RECOVERY_METADATA},
        )
        # Simulate a pre-fencing continuation record whose worker identity
        # cannot be authenticated or fenced by the current protocol.
        continuations.document.pop("active_worker_lease_id")
        continuations.document["expires_at"] = (
            datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1)
        )
        with pytest.raises(NexusAgentLifecycleError, match="unsafe or unauthenticatable"):
            await store.claim_continuation(**scope, expected_version=version)
        assert continuations.document["status"] == "interrupted"

    asyncio.run(exercise())


@pytest.mark.parametrize("terminal_operation", ["complete", "fail"])
def test_worker_can_persist_evidence_and_terminal_state_while_stop_is_pending(terminal_operation):
    import asyncio

    continuations = _ContinuationCollection()
    evidence = _ApprovalCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=evidence,
        key=os.urandom(32), client=_FakeMongoClient(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": f"run-stop-finalize-{terminal_operation}",
    }
    lease = "2" * 32

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0, worker_lease_id=lease,
            payload={"stage": "before_provider", "history": []},
        )
        requested = await store.request_continuation_stop(
            **scope, expected_version=version, worker_id="worker-1",
            worker_lease_id=lease,
        )
        with pytest.raises(NexusAgentLifecycleError, match="changed before a cooperative stop"):
            await store.request_continuation_stop(
                **scope, expected_version=requested["version"], worker_id="worker-1",
                worker_lease_id=lease,
            )
        await store.append_evidence(
            **scope, sequence=1, event_type="tool_result",
            worker_lease_id=lease, evidence={"result_sha256": "a" * 64},
        )
        assert len(evidence.documents) == 1
        if terminal_operation == "complete":
            terminal_version = await store.complete_continuation(
                **scope, expected_version=requested["version"],
                worker_lease_id=lease, result={"answer": "completed while stopping"},
            )
            assert terminal_version == requested["version"] + 1
            assert continuations.document["status"] == "completed"
        else:
            terminal_version = await store.fail_continuation(
                **scope, expected_version=requested["version"],
                worker_lease_id=lease, failure_code="worker_cancelled",
            )
            assert terminal_version == requested["version"] + 1
            assert continuations.document["status"] == "failed"
        assert continuations.document["active_worker_lease_id"] is None

    asyncio.run(exercise())


def test_waiting_checkpoint_without_runtime_reconstruction_metadata_is_interrupted():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-incomplete-resume-context",
    }
    lease = "3" * 32

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0, worker_lease_id=lease,
            payload={"stage": "tool_round_completed", "history": []},
        )
        requested = await store.request_continuation_stop(
            **scope, expected_version=version, worker_id="worker-1",
            worker_lease_id=lease,
        )
        with pytest.raises(
            NexusAgentLifecycleError,
            match="lacks the runtime context required",
        ):
            await store.acknowledge_continuation_stop(
                **scope, expected_version=requested["version"], worker_id="worker-1",
                stop_request_id=requested["stop_request_id"], worker_lease_id=lease,
            )
        assert continuations.document["status"] == "interrupted"
        assert continuations.document["active_worker_lease_id"] is None

    asyncio.run(exercise())


def test_owner_requests_stop_and_active_worker_polls_exact_durable_request():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-owner-stop",
    }
    lease = "4" * 32

    async def exercise():
        version = await store.save_continuation(
            **scope, expected_version=0, worker_lease_id=lease,
            payload={"stage": "before_provider", "history": [], **_RECOVERY_METADATA},
        )
        requested = await store.request_latest_continuation_stop(
            organization_id=scope["organization_id"],
            project_id=scope["project_id"],
            conversation_id=scope["conversation_id"],
            actor_issuer=scope["actor_issuer"],
            actor_subject=scope["actor_subject"],
        )
        assert requested["run_id"] == scope["run_id"]
        assert requested["status"] == "stopping"
        # A stop request must not fence out the in-flight worker's next safe
        # checkpoint. The checkpoint itself advances the version while keeping
        # the continuation in stopping state.
        assert requested["version"] == version
        checkpoint_version = await store.save_continuation(
            **scope, expected_version=version, worker_lease_id=lease,
            payload={"stage": "before_provider", "history": [], **_RECOVERY_METADATA},
        )
        assert checkpoint_version == version + 1
        assert continuations.document["status"] == "stopping"
        pending = await store.get_pending_stop_request(
            **scope, worker_lease_id=lease,
        )
        assert pending == {
            "stop_request_id": requested["stop_request_id"],
            "version": checkpoint_version,
            "worker_id": lease,
        }
        assert await store.get_pending_stop_request(
            **scope, worker_lease_id="5" * 32,
        ) is None
        acknowledged = await store.acknowledge_continuation_stop(
            **scope, expected_version=pending["version"],
            worker_id=pending["worker_id"],
            stop_request_id=pending["stop_request_id"],
            worker_lease_id=lease,
        )
        assert acknowledged["status"] == "waiting"
        assert continuations.document["active_worker_lease_id"] is None

    asyncio.run(exercise())


def test_owner_cannot_request_stop_without_an_active_running_continuation():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )

    async def exercise():
        with pytest.raises(NexusAgentLifecycleError, match="No active continuation"):
            await store.request_latest_continuation_stop(
                organization_id="org", project_id="project",
                conversation_id="conversation", actor_issuer="https://identity.example",
                actor_subject="user",
            )

    asyncio.run(exercise())


def test_waiting_continuation_lookup_returns_only_safe_agent_recovery_metadata():
    import asyncio

    continuations = _ContinuationCollection()
    store = MongoNexusAgentLifecycleStore(
        continuations=continuations, approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_AuthorizedProjects(),
        project_memberships=_AuthorizedMemberships(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-visible-waiting",
    }
    lease = "7" * 32

    async def exercise():
        await store.save_continuation(
            **scope, expected_version=0, worker_lease_id=lease,
            payload={"stage": "before_provider", "history": [], **_RECOVERY_METADATA},
        )
        requested = await store.request_latest_continuation_stop(
            organization_id=scope["organization_id"],
            project_id=scope["project_id"], conversation_id=scope["conversation_id"],
            actor_issuer=scope["actor_issuer"], actor_subject=scope["actor_subject"],
        )
        acknowledged = await store.acknowledge_continuation_stop(
            **scope, expected_version=requested["version"],
            worker_id=lease, stop_request_id=requested["stop_request_id"],
            worker_lease_id=lease,
        )
        assert acknowledged["status"] == "waiting"
        waiting = await store.get_latest_waiting_continuation(
            organization_id=scope["organization_id"],
            project_id=scope["project_id"], conversation_id=scope["conversation_id"],
            actor_issuer=scope["actor_issuer"], actor_subject=scope["actor_subject"],
        )
        assert waiting == {
            "run_id": scope["run_id"], "version": acknowledged["version"],
            "status": "waiting",
        }
        claimed = await store.claim_continuation(
            **scope, expected_version=waiting["version"],
        )
        assert claimed["status"] == "running"
        assert await store.get_latest_waiting_continuation(
            organization_id=scope["organization_id"],
            project_id=scope["project_id"], conversation_id=scope["conversation_id"],
            actor_issuer=scope["actor_issuer"], actor_subject=scope["actor_subject"],
        ) is None

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "invalid_lease",
    [
        "",
        "a" * 31,
        "a" * 33,
        "A" * 32,
        "g" * 32,
        None,
        123,
        True,
    ],
)
def test_continuation_rejects_malformed_worker_lease_before_storage_access(invalid_lease):
    import asyncio

    class _NoAccess:
        async def find_one(self, _query):
            raise AssertionError("authorization/storage must not run for malformed lease")

    store = MongoNexusAgentLifecycleStore(
        continuations=_NoAccess(), approvals=object(), evidence=object(),
        key=os.urandom(32), client=object(), projects=_NoAccess(),
        project_memberships=_NoAccess(),
    )
    scope = {
        "organization_id": "org", "project_id": "project",
        "conversation_id": "conversation", "actor_issuer": "https://identity.example",
        "actor_subject": "user", "run_id": "run-invalid-lease",
    }

    async def exercise():
        with pytest.raises(NexusAgentLifecycleError, match="worker lease is invalid"):
            await store.save_continuation(
                **scope, expected_version=0, worker_lease_id=invalid_lease,
                payload={"stage": "before_provider", "history": []},
            )

    asyncio.run(exercise())


@pytest.mark.parametrize("call_id", [[], {}, True, "", "x" * 257])
def test_recovery_rejects_malformed_provider_call_ids_without_raising(call_id):
    payload = {
        **_RECOVERY_METADATA,
        "stage": "before_provider",
        "history": [{"type": "function_call", "call_id": call_id}],
        "tool_calls": 0,
        "seen_call_ids": [],
        "tool_names": [],
    }

    # Provider-controlled malformed IDs must invalidate recovery rather than
    # escaping validation as an unhandled TypeError (e.g. unhashable values).
    assert _is_recoverable_checkpoint(payload) is False
