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
    with pytest.raises(LeaseError):
        store.assert_current("job-2", "worker-a", token, now=102)
    next_token = store.claim("job-2", "worker-b", 10, now=102)
    assert next_token == token + 1


def test_release_never_resets_fencing_token(tmp_path):
    store = LeaseStore(tmp_path / "leases.sqlite")
    first = store.claim("job-3", "worker-a", 30, now=100)
    store.release("job-3", "worker-a", first)
    second = store.claim("job-3", "worker-b", 30, now=101)
    assert second > first


def test_lease_renewal_rejects_invalid_ttl(tmp_path):
    store = LeaseStore(tmp_path / "leases.sqlite")
    token = store.claim("job-4", "worker-a", 10, now=100)
    with pytest.raises(LeaseError):
        store.renew("job-4", "worker-a", token, 0, now=101)
