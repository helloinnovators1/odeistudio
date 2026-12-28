from datetime import datetime, timezone

import pytest

from odei_api.services.mad_incidents import _valid_incident_timestamps


@pytest.mark.parametrize("field", ["first_seen_at", "last_seen_at", "updated_at"])
@pytest.mark.parametrize("invalid", ["2026-12-28T00:00:00Z", 1, True, [], {}])
def test_persisted_incident_timestamps_reject_non_datetime_values(field, invalid):
    assert not _valid_incident_timestamps({field: invalid})


@pytest.mark.parametrize("document", [
    {},
    {"first_seen_at": None, "last_seen_at": None, "updated_at": None},
    {
        "first_seen_at": datetime(2026, 12, 28, tzinfo=timezone.utc),
        "last_seen_at": datetime(2026, 12, 28, tzinfo=timezone.utc),
        "updated_at": datetime(2026, 12, 28, tzinfo=timezone.utc),
    },
])
def test_persisted_incident_timestamps_accept_valid_and_legacy_values(document):
    assert _valid_incident_timestamps(document)
