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
