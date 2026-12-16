import pytest
from pydantic import ValidationError

from odei_api.services.model_training import DatasetCreateRequest, _fingerprint_payload


def valid_payload(**overrides):
    values = {
        "name": "ODEI task examples",
        "description": "Curated, reviewed task outcomes",
        "source_kind": "owned",
        "source_reference": "internal://datasets/nexus-task-outcomes",
        "license_id": "ODEI-CONTROLLED",
        "permitted_purposes": ["training", "validation"],
        "retention_days": 180,
    }
    values.update(overrides)
    return values


def test_dataset_requires_explicit_consent_reference_for_user_contributed_source():
    with pytest.raises(ValidationError):
        DatasetCreateRequest(**valid_payload(source_kind="user_contributed"))


def test_dataset_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        DatasetCreateRequest(**valid_payload(api_key="must-not-be-accepted"))


def test_dataset_requires_at_least_one_permitted_purpose():
    with pytest.raises(ValidationError):
        DatasetCreateRequest(**valid_payload(permitted_purposes=[]))


def test_dataset_provenance_fingerprint_is_stable_and_changes_with_metadata():
    first = DatasetCreateRequest(**valid_payload())
    same = DatasetCreateRequest(**valid_payload())
    changed = DatasetCreateRequest(**valid_payload(license_id="OTHER-LICENSE"))

    assert _fingerprint_payload(first) == _fingerprint_payload(same)
    assert _fingerprint_payload(first) != _fingerprint_payload(changed)


def test_user_contributed_dataset_accepts_explicit_consent_reference():
    payload = DatasetCreateRequest(**valid_payload(
        source_kind="user_contributed",
        consent_reference="consent-record-2026-001",
    ))
    assert payload.consent_reference == "consent-record-2026-001"
