import pytest

from odei_api.services.mac_environments import MacEnvironmentConflict
from odei_api.services.mac_revision_environment_store import MongoMacRevisionEnvironmentStore


class UnexpectedCollectionAccess:
    def __getattr__(self, name):
        raise AssertionError(f"stale transition reached collection method: {name}")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "kwargs"),
    [
        (
            "submit_for_approval",
            {"environment": "staging", "version": 1, "expected_latest_version": 2,
             "actor": "author-1"},
        ),
        (
            "approve",
            {"environment": "staging", "version": 1, "expected_latest_version": 2,
             "actor": "reviewer-1"},
        ),
        (
            "promote",
            {"environment": "staging", "version": 1, "expected_latest_version": 2,
             "expected_active_version": 0, "actor": "operator-1"},
        ),
    ],
)
async def test_stale_revision_cannot_cross_lifecycle_transition(method, kwargs):
    store = MongoMacRevisionEnvironmentStore(
        UnexpectedCollectionAccess(), UnexpectedCollectionAccess()
    )

    with pytest.raises(MacEnvironmentConflict, match="latest"):
        await getattr(store, method)(**kwargs)
