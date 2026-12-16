import pytest

from odei_training_worker.leases import LeaseError, LeaseStore


def test_fencing_token_increments_after_expired_lease(tmp_path):
    store = LeaseStore(tmp_path / "leases.sqlite")
    first = store.claim("job-1", "worker-a", 10, now=100)
    with pytest.raises(LeaseError):
        store.claim("job-1", "worker-b", 10, now=105)
    second = store.claim("job-1", "worker-b", 10, now=111)
    assert second == first + 1
    with pytest.raises(LeaseError):
        store.assert_current("job-1", "worker-a", first, now=112)
    store.assert_current("job-1", "worker-b", second, now=112)


def test_only_current_owner_can_renew_or_release(tmp_path):
    store = LeaseStore(tmp_path / "leases.sqlite")
    token = store.claim("job-2", "worker-a", 10, now=100)
    with pytest.raises(LeaseError):
        store.renew("job-2", "worker-b", token, 10, now=101)
    with pytest.raises(LeaseError):
        store.release("job-2", "worker-b", token)
    store.renew("job-2", "worker-a", token, 10, now=101)
    store.release("job-2", "worker-a", token)
