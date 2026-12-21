import pytest

from odei_training_worker.evaluation import EvaluationError, evaluate_metrics


def test_evaluation_gate_passes_only_when_all_required_metrics_pass():
    report = evaluate_metrics(
        candidate_id="candidate-1",
        base_model_revision="base-r1",
        dataset_fingerprint="dataset-r1",
        benchmark_suite_id="suite-v1",
        results={"accuracy": 0.92, "latency_ms": 120},
        thresholds={
            "accuracy": {"direction": "min", "threshold": 0.90},
            "latency_ms": {"direction": "max", "threshold": 150},
        },
    )
    assert report["gate"] == "passed"
    assert len(report["evidence_sha256"]) == 64


def test_missing_metric_is_incomplete_not_passed():
    report = evaluate_metrics(
        candidate_id="candidate-1", base_model_revision="base-r1",
        dataset_fingerprint="dataset-r1", benchmark_suite_id="suite-v1",
        results={"accuracy": 0.99},
        thresholds={
            "accuracy": {"direction": "min", "threshold": 0.9},
            "safety": {"direction": "min", "threshold": 1.0},
        },
    )
    assert report["gate"] == "incomplete"


def test_failed_metric_blocks_gate():
    report = evaluate_metrics(
        candidate_id="candidate-1", base_model_revision="base-r1",
        dataset_fingerprint="dataset-r1", benchmark_suite_id="suite-v1",
        results={"accuracy": 0.7},
        thresholds={"accuracy": {"direction": "min", "threshold": 0.9}},
    )
    assert report["gate"] == "failed"


def test_non_finite_metrics_are_rejected():
    with pytest.raises(EvaluationError):
        evaluate_metrics(
            candidate_id="candidate-1", base_model_revision="base-r1",
            dataset_fingerprint="dataset-r1", benchmark_suite_id="suite-v1",
            results={"accuracy": float("nan")},
            thresholds={"accuracy": {"direction": "min", "threshold": 0.9}},
        )


@pytest.mark.parametrize("required_metrics", [[], ["accuracy"], {1}, {" "}, {""}])
def test_invalid_required_metric_containers_or_names_are_rejected(required_metrics):
    with pytest.raises(EvaluationError):
        evaluate_metrics(
            candidate_id="candidate-1", base_model_revision="base-r1",
            dataset_fingerprint="dataset-r1", benchmark_suite_id="suite-v1",
            results={"accuracy": 0.95},
            thresholds={"accuracy": {"direction": "min", "threshold": 0.9}},
            required_metrics=required_metrics,
        )


@pytest.mark.parametrize("results,thresholds", [
    ([], {"accuracy": {"direction": "min", "threshold": 0.9}}),
    ({"accuracy": 0.9}, []),
    ({"accuracy": 0.9}, {"accuracy": []}),
    ({"": 0.9}, {"accuracy": {"direction": "min", "threshold": 0.9}}),
    ({"accuracy": 0.9}, {"": {"direction": "min", "threshold": 0.9}}),
])
def test_malformed_metric_mappings_are_rejected(results, thresholds):
    with pytest.raises(EvaluationError):
        evaluate_metrics(
            candidate_id="candidate-1", base_model_revision="base-r1",
            dataset_fingerprint="dataset-r1", benchmark_suite_id="suite-v1",
            results=results, thresholds=thresholds,
        )


@pytest.mark.parametrize("direction,actual,threshold", [
    (["min"], 0.95, 0.9),
    ("min", 10**10000, 0.9),
    ("max", 0.95, 10**10000),
], ids=["unhashable-direction", "overflowing-actual", "overflowing-threshold"])
def test_malformed_direction_and_overflowing_numbers_are_rejected(direction, actual, threshold):
    with pytest.raises(EvaluationError):
        evaluate_metrics(
            candidate_id="candidate-1", base_model_revision="base-r1",
            dataset_fingerprint="dataset-r1", benchmark_suite_id="suite-v1",
            results={"accuracy": actual},
            thresholds={"accuracy": {"direction": direction, "threshold": threshold}},
        )
