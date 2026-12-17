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


def _digest(value: Mapping[str, Any]) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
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
    if any(not isinstance(value, str) or not value.strip() for value in identity):
        raise EvaluationError("candidate, model, dataset and benchmark identities are required")
    required = required_metrics if required_metrics is not None else set(thresholds)
    if not required or not required.issubset(thresholds):
        raise EvaluationError("required metrics must have threshold policies")

    checks = []
    for name in sorted(required):
        if name not in results:
            checks.append({"metric": name, "status": "missing"})
            continue
        actual = results[name]
        policy = thresholds[name]
        direction = policy.get("direction")
        target = policy.get("threshold")
        if direction not in {"min", "max"} or isinstance(actual, bool) or not isinstance(actual, (int, float)) or not math.isfinite(actual):
            raise EvaluationError(f"invalid result or threshold direction for {name}")
        if isinstance(target, bool) or not isinstance(target, (int, float)) or not math.isfinite(target):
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
