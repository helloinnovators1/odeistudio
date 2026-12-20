import os

import pytest

from odei_training_worker.checkpoints import CheckpointError, CheckpointStore


JOB = "a" * 32


def test_checkpoint_manifest_is_committed_and_recovered(tmp_path):
    artifact = tmp_path / "adapter.bin"
    artifact.write_bytes(b"verified adapter payload")
    store = CheckpointStore(tmp_path)
    committed = store.commit(
        job_id=JOB, sequence=1, base_model_revision="model@sha256:abc",
        dataset_fingerprint="dataset:sha256:def", artifact_paths=["adapter.bin"],
    )
    recovered = store.recover(
        job_id=JOB, expected_base_model_revision="model@sha256:abc",
        expected_dataset_fingerprint="dataset:sha256:def",
    )
    assert recovered == committed
    assert recovered["artifacts"][0]["size_bytes"] == len(b"verified adapter payload")


def test_corrupt_artifact_is_not_recovered(tmp_path):
    artifact = tmp_path / "adapter.bin"
    artifact.write_bytes(b"original")
    store = CheckpointStore(tmp_path)
    store.commit(
        job_id=JOB, sequence=1, base_model_revision="model-r1",
        dataset_fingerprint="dataset-r1", artifact_paths=["adapter.bin"],
    )
    artifact.write_bytes(b"tampered")
    assert store.recover(
        job_id=JOB, expected_base_model_revision="model-r1",
        expected_dataset_fingerprint="dataset-r1",
    ) is None


def test_checkpoint_rejects_paths_outside_root(tmp_path):
    outside = tmp_path.parent / "outside-checkpoint.bin"
    outside.write_bytes(b"not allowed")
    store = CheckpointStore(tmp_path)
    with pytest.raises(CheckpointError):
        store.commit(
            job_id=JOB, sequence=1, base_model_revision="model-r1",
            dataset_fingerprint="dataset-r1", artifact_paths=["../outside-checkpoint.bin"],
        )


def test_checkpoint_sequence_cannot_be_overwritten(tmp_path):
    (tmp_path / "adapter.bin").write_bytes(b"payload")
    store = CheckpointStore(tmp_path)
    args = dict(
        job_id=JOB, sequence=1, base_model_revision="model-r1",
        dataset_fingerprint="dataset-r1", artifact_paths=["adapter.bin"],
    )
    store.commit(**args)
    with pytest.raises(CheckpointError):
        store.commit(**args)


def test_recovery_skips_malformed_sequence_names(tmp_path):
    store = CheckpointStore(tmp_path)
    (tmp_path / f"{JOB}.oops.checkpoint.json").write_text("{}", encoding="utf-8")
    assert store.recover(
        job_id=JOB, expected_base_model_revision="model-r1",
        expected_dataset_fingerprint="dataset-r1",
    ) is None


def test_checkpoint_rejects_symlinked_parent_even_when_target_stays_inside_root(tmp_path):
    actual = tmp_path / "actual"
    actual.mkdir()
    (actual / "adapter.bin").write_bytes(b"adapter")
    alias = tmp_path / "alias"
    try:
        alias.symlink_to(actual, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlink creation is unavailable")
    store = CheckpointStore(tmp_path)
    with pytest.raises(CheckpointError, match="symlinked path components"):
        store.commit(
            job_id=JOB, sequence=1, base_model_revision="model-r1",
            dataset_fingerprint="dataset-r1", artifact_paths=["alias/adapter.bin"],
        )


@pytest.mark.parametrize(
    "artifact_paths",
    [
        [None],
        [[]],
        [{}],
        [1],
        ["adapter.bin", 1],
        ["adapter.bin", "adapter.bin"],
        ["../outside.bin"],
        ["folder/../adapter.bin"],
        ["folder/./adapter.bin"],
        ["folder//adapter.bin"],
        ["folder\\\\adapter.bin"],
        ["C:/outside.bin"],
        ["\\\\server\\\\share\\\\adapter.bin"],
        ["bad\\x00name.bin"],
    ],
)
def test_checkpoint_rejects_malformed_or_nonportable_artifact_paths(tmp_path, artifact_paths):
    (tmp_path / "adapter.bin").write_bytes(b"payload")
    store = CheckpointStore(tmp_path)
    with pytest.raises(CheckpointError):
        store.commit(
            job_id=JOB,
            sequence=1,
            base_model_revision="model-r1",
            dataset_fingerprint="dataset-r1",
            artifact_paths=artifact_paths,
        )
