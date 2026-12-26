import pytest

from odei_api.services.mac_environments import MacEnvironmentError, MongoMacEnvironmentStore


class NoDatabaseCalls:
    def __getattr__(self, name):
        raise AssertionError(f"invalid input reached database method: {name}")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "kwargs"),
    [
        ("create_revision", {"environment": "staging", "expected_latest_version": True,
                             "actor": "operator-1", "config": {"replicas": 2},
                             "change_summary": "reject bool"}),
        ("update_draft", {"environment": "staging", "version": 1.0,
                          "expected_latest_version": 1, "actor": "operator-1",
                          "config": {"replicas": 2}, "change_summary": "reject float"}),
        ("submit_for_approval", {"environment": "staging", "version": 1,
                                 "expected_latest_version": "1", "actor": "operator-1"}),
        ("approve", {"environment": "staging", "version": True,
                     "expected_latest_version": 1, "actor": "operator-1"}),
        ("promote", {"environment": "staging", "version": 1,
                     "expected_active_version": False, "expected_latest_version": 1,
                     "actor": "operator-1"}),
        ("create_rollback_draft", {"environment": "staging", "target_version": 1,
                                   "expected_latest_version": 1.0, "actor": "operator-1",
                                   "change_summary": "reject float"}),
    ],
)
async def test_revision_service_rejects_non_integer_version_arguments_before_database(
    method, kwargs
):
    store = MongoMacEnvironmentStore(NoDatabaseCalls())
    with pytest.raises(MacEnvironmentError, match="integer"):
        await getattr(store, method)(**kwargs)


@pytest.mark.asyncio
async def test_environment_service_rejects_unhashable_environment_before_database():
    store = MongoMacEnvironmentStore(NoDatabaseCalls())
    with pytest.raises(MacEnvironmentError, match="Environment is invalid"):
        await store.create_draft(
            environment=[], actor="operator-1", config={"replicas": 2},
            change_summary="reject invalid environment type",
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("environment", [None, [], {}, 1, True])
async def test_environment_get_rejects_non_string_identity_before_database(environment):
    store = MongoMacEnvironmentStore(NoDatabaseCalls())
    with pytest.raises(MacEnvironmentError, match="Environment is invalid"):
        await store.get(environment)
