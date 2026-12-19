import pytest

from odei_api.services import nexus_tool_approval_crypto as crypto


@pytest.fixture
def fixed_key(monkeypatch):
    monkeypatch.setattr(crypto, "_key", lambda: bytes(range(32)))


def _scope():
    return {
        "organization_id": "org-a",
        "project_id": "project-a",
        "owner_issuer": "https://identity.example",
        "owner_subject": "subject-a",
        "approval_id": "a" * 32,
    }


def test_approval_arguments_are_ciphertext_only_and_round_trip(fixed_key):
    args = {"path": "src/main.py", "content": "private source"}
    encrypted = crypto.encrypt_tool_approval_arguments(args, **_scope())
    assert "private source" not in str(encrypted)
    assert "src/main.py" not in str(encrypted)
    assert crypto.decrypt_tool_approval_arguments(encrypted, **_scope()) == args


@pytest.mark.parametrize(
    "changed",
    [
        {"organization_id": "org-b"},
        {"project_id": "project-b"},
        {"owner_issuer": "https://other.example"},
        {"owner_subject": "subject-b"},
        {"approval_id": "b" * 32},
    ],
)
def test_approval_ciphertext_cannot_move_between_scopes(fixed_key, changed):
    encrypted = crypto.encrypt_tool_approval_arguments({"value": "secret"}, **_scope())
    scope = {**_scope(), **changed}
    with pytest.raises(crypto.ToolApprovalEncryptionError):
        crypto.decrypt_tool_approval_arguments(encrypted, **scope)


def test_approval_ciphertext_tampering_is_rejected(fixed_key):
    encrypted = crypto.encrypt_tool_approval_arguments({"value": "secret"}, **_scope())
    tampered = {**encrypted, "ciphertext": encrypted["ciphertext"][:-4] + "AAAA"}
    with pytest.raises(crypto.ToolApprovalEncryptionError):
        crypto.decrypt_tool_approval_arguments(tampered, **_scope())


def test_missing_or_invalid_encryption_key_fails_closed(monkeypatch):
    monkeypatch.setattr(crypto, "_key", lambda: (_ for _ in ()).throw(
        crypto.ToolApprovalEncryptionError("key unavailable")
    ))
    with pytest.raises(crypto.ToolApprovalEncryptionError):
        crypto.encrypt_tool_approval_arguments({"value": "secret"}, **_scope())


@pytest.mark.parametrize(
    "arguments",
    [
        {1: "integer-key"},
        {"value": ("tuple",)},
        {"value": b"bytes"},
        {"value": float("nan")},
        {"value": float("inf")},
    ],
)
def test_encrypt_rejects_noncanonical_python_values(fixed_key, arguments):
    with pytest.raises(crypto.ToolApprovalEncryptionError):
        crypto.encrypt_tool_approval_arguments(arguments, **_scope())


def test_encrypt_rejects_circular_arguments(fixed_key):
    arguments = {}
    arguments["self"] = arguments
    with pytest.raises(crypto.ToolApprovalEncryptionError):
        crypto.encrypt_tool_approval_arguments(arguments, **_scope())


def test_encrypt_rejects_excessive_nesting(fixed_key):
    arguments = {}
    current = arguments
    for _ in range(102):
        current["nested"] = {}
        current = current["nested"]
    with pytest.raises(crypto.ToolApprovalEncryptionError):
        crypto.encrypt_tool_approval_arguments(arguments, **_scope())


def _encrypted_raw_json(plaintext: bytes):
    from base64 import b64encode
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    nonce = b"0123456789ab"
    ciphertext = AESGCM(bytes(range(32))).encrypt(
        nonce, plaintext, crypto._aad(**_scope())
    )
    return {
        "algorithm": "AES-256-GCM",
        "nonce": b64encode(nonce).decode("ascii"),
        "ciphertext": b64encode(ciphertext).decode("ascii"),
    }


def test_decrypt_rejects_duplicate_json_object_keys(fixed_key):
    encrypted = _encrypted_raw_json(b'{"value":1,"value":2}')
    with pytest.raises(crypto.ToolApprovalEncryptionError):
        crypto.decrypt_tool_approval_arguments(encrypted, **_scope())


def test_decrypt_rejects_authenticated_but_noncanonical_json(fixed_key):
    encrypted = _encrypted_raw_json(b'{ "value" : 1 }')
    with pytest.raises(crypto.ToolApprovalEncryptionError):
        crypto.decrypt_tool_approval_arguments(encrypted, **_scope())


def test_decrypt_rejects_authenticated_excessive_nesting(fixed_key):
    plaintext = b'{"value":' + (b'[' * 102) + b'0' + (b']' * 102) + b'}'
    encrypted = _encrypted_raw_json(plaintext)
    with pytest.raises(crypto.ToolApprovalEncryptionError):
        crypto.decrypt_tool_approval_arguments(encrypted, **_scope())


def test_decrypt_rejects_authenticated_lone_surrogate(fixed_key):
    encrypted = _encrypted_raw_json(b'{"value":"\\ud800"}')
    with pytest.raises(crypto.ToolApprovalEncryptionError):
        crypto.decrypt_tool_approval_arguments(encrypted, **_scope())



def test_approval_crypto_rejects_custom_mapping_envelopes(fixed_key):
    class CustomDict(dict):
        def get(self, key, default=None):
            raise AssertionError("custom mapping method must not execute")

    encrypted = crypto.encrypt_tool_approval_arguments({"value": "safe"}, **_scope())
    with pytest.raises(crypto.ToolApprovalEncryptionError, match="format is unsupported"):
        crypto.decrypt_tool_approval_arguments(CustomDict(encrypted), **_scope())


@pytest.mark.parametrize("field", [
    "organization_id", "project_id", "owner_issuer", "owner_subject", "approval_id",
])
def test_approval_crypto_rejects_scope_string_subclasses(fixed_key, field):
    class CustomString(str):
        pass

    scope = _scope()
    scope[field] = CustomString(scope[field])
    with pytest.raises(crypto.ToolApprovalEncryptionError, match="scope is invalid"):
        crypto.encrypt_tool_approval_arguments({"value": "safe"}, **scope)


@pytest.mark.parametrize("field", ["nonce", "ciphertext"])
def test_approval_crypto_rejects_envelope_string_subclasses(fixed_key, field):
    class CustomString(str):
        pass

    encrypted = crypto.encrypt_tool_approval_arguments({"value": "safe"}, **_scope())
    encrypted[field] = CustomString(encrypted[field])
    with pytest.raises(crypto.ToolApprovalEncryptionError, match="failed authentication"):
        crypto.decrypt_tool_approval_arguments(encrypted, **_scope())
