"""Deterministic evaluation evidence and promotion-gate validation.

This module validates reported benchmark metrics against an explicit policy.
It does not execute benchmarks or infer quality from training loss.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Mapping


class EvaluationError(ValueError):
    """Evaluation evidence is incomplete, malformed or incompatible."""


def _finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, TypeError, ValueError):
        return False


def _digest(value: Mapping[str, Any]) -> str:
    try:
        encoded = json.dumps(
            value, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8", errors="strict")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise EvaluationError("evaluation evidence must be finite canonical JSON") from exc
    return hashlib.sha256(encoded).hexdigest()


def evaluate_metrics(
    *,
    candidate_id: str,
    base_model_revision: str,
    dataset_fingerprint: str,
    benchmark_suite_id: str,
    results: Mapping[str, float],
    thresholds: Mapping[str, Mapping[str, float | str]],
    required_metrics: set[str] | None = None,
) -> dict[str, Any]:
    """Create a reproducible gate report from already executed benchmark data."""
    identity = (candidate_id, base_model_revision, dataset_fingerprint, benchmark_suite_id)
    if any(not isinstance(value, str) or not value.strip() or len(value) > 512 for value in identity):
        raise EvaluationError("candidate, model, dataset and benchmark identities are required")
    if not isinstance(results, Mapping) or not isinstance(thresholds, Mapping):
        raise EvaluationError("results and thresholds must be mappings")
    if any(not isinstance(name, str) or not name.strip() or len(name) > 128 for name in results):
        raise EvaluationError("result metric names must be bounded non-empty strings")
    if any(not isinstance(name, str) or not name.strip() or len(name) > 128 for name in thresholds):
        raise EvaluationError("threshold metric names must be bounded non-empty strings")
    if required_metrics is None:
        required = set(thresholds)
    elif isinstance(required_metrics, set) and all(
        isinstance(name, str) and name.strip() and len(name) <= 128
        for name in required_metrics
    ):
        required = set(required_metrics)
    else:
        raise EvaluationError("required metrics must be a set of bounded non-empty names")
    if not required or not required.issubset(thresholds):
        raise EvaluationError("required metrics must have threshold policies")

    checks = []
    for name in sorted(required):
        if name not in results:
            checks.append({"metric": name, "status": "missing"})
            continue
        actual = results[name]
        policy = thresholds[name]
        if not isinstance(policy, Mapping):
            raise EvaluationError(f"invalid threshold policy for {name}")
        direction = policy.get("direction")
        target = policy.get("threshold")
        if not isinstance(direction, str) or direction not in {"min", "max"} or not _finite_number(actual):
            raise EvaluationError(f"invalid result or threshold direction for {name}")
        if not _finite_number(target):
            raise EvaluationError(f"invalid threshold for {name}")
        passed = actual >= target if direction == "min" else actual <= target
        checks.append({
            "metric": name,
            "actual": float(actual),
            "direction": direction,
            "threshold": float(target),
            "status": "passed" if passed else "failed",
        })

    statuses = {item["status"] for item in checks}
    gate = "incomplete" if "missing" in statuses else ("passed" if statuses == {"passed"} else "failed")
    report = {
        "schema_version": 1,
        "candidate_id": candidate_id,
        "base_model_revision": base_model_revision,
        "dataset_fingerprint": dataset_fingerprint,
        "benchmark_suite_id": benchmark_suite_id,
        "checks": checks,
        "gate": gate,
    }
    report["evidence_sha256"] = _digest(report)
    return report
