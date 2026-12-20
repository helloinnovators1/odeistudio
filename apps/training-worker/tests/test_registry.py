import os

import pytest

from odei_training_worker.evaluation import evaluate_metrics
from odei_training_worker.registry import RegistryError, create_model_package


def passing_report():
    return evaluate_metrics(
        candidate_id="candidate-1", base_model_revision="base-r1",
        dataset_fingerprint="dataset-r1", benchmark_suite_id="suite-v1",
        results={"accuracy": 0.95},
        thresholds={"accuracy": {"direction": "min", "threshold": 0.9}},
    )


def test_registry_package_requires_passed_evaluation_and_is_immutable(tmp_path):
    (tmp_path / "adapter.bin").write_bytes(b"adapter")
    args = dict(
        output_root=tmp_path, model_id="odei-small", model_version="0.1.0",
        base_model_revision="base-r1", dataset_fingerprint="dataset-r1",
        artifact_paths=["adapter.bin"], evaluation_report=passing_report(),
    )
    package = create_model_package(**args)
    assert package["promotion_eligible"] is True
    assert package["deployment_status"] == "not_deployed"
    with pytest.raises(RegistryError):
        create_model_package(**args)


def test_registry_rejects_failed_or_tampered_evaluation(tmp_path):
    (tmp_path / "adapter.bin").write_bytes(b"adapter")
    report = passing_report()
    report["gate"] = "failed"
    with pytest.raises(RegistryError):
        create_model_package(
            output_root=tmp_path, model_id="odei-small", model_version="0.1.0",
            base_model_revision="base-r1", dataset_fingerprint="dataset-r1",
            artifact_paths=["adapter.bin"], evaluation_report=report,
        )


def test_registry_rejects_symlinked_parent_even_when_target_stays_inside_root(tmp_path):
    actual = tmp_path / "actual"
    actual.mkdir()
    (actual / "adapter.bin").write_bytes(b"adapter")
    alias = tmp_path / "alias"
    try:
        alias.symlink_to(actual, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlink creation is unavailable")
    with pytest.raises(RegistryError, match="symlinked path components"):
        create_model_package(
            output_root=tmp_path, model_id="odei-small", model_version="0.1.0",
            base_model_revision="base-r1", dataset_fingerprint="dataset-r1",
            artifact_paths=["alias/adapter.bin"], evaluation_report=passing_report(),
        )


@pytest.mark.parametrize("artifact_paths", [
    ["adapter.bin", "adapter.bin"],
    ["../outside.bin"],
    ["folder\\\\adapter.bin"],
    [None],
    [["nested"]],
])
def test_registry_rejects_malformed_or_duplicate_artifact_paths(tmp_path, artifact_paths):
    (tmp_path / "adapter.bin").write_bytes(b"adapter")
    with pytest.raises(RegistryError):
        create_model_package(
            output_root=tmp_path, model_id="odei-small", model_version="0.1.0",
            base_model_revision="base-r1", dataset_fingerprint="dataset-r1",
            artifact_paths=artifact_paths, evaluation_report=passing_report(),
        )


@pytest.mark.parametrize("evaluation_report", [None, [], {"gate": "passed"}])
def test_registry_rejects_malformed_evaluation_report(tmp_path, evaluation_report):
    (tmp_path / "adapter.bin").write_bytes(b"adapter")
    with pytest.raises(RegistryError):
        create_model_package(
            output_root=tmp_path, model_id="odei-small", model_version="0.1.0",
            base_model_revision="base-r1", dataset_fingerprint="dataset-r1",
            artifact_paths=["adapter.bin"], evaluation_report=evaluation_report,
        )
