# ODEI isolated training worker

This package is intentionally separate from `apps/api` and has no runtime
dependencies. Its read-only hardware inventory probe reports visible CPU,
host memory, OS and optional NVIDIA/ROCm CLI inventory:

```bash
cd apps/training-worker
python -m pip install -e ".[test]"
odei-training-capabilities
python -m pytest
```

A successful vendor CLI probe is inventory evidence, not proof that a training
framework can use the accelerator. Execution readiness remains false until a
framework-specific allocation smoke test and resource-limit validation pass.

## Worker execution contract

- `contract.py` verifies a canonical-JSON HMAC-SHA256 signed job envelope,
  short issue/expiry window, schema, job identity, pinned dataset/model/recipe
  references and bounded CPU/RAM/GPU/disk/wall-time limits.
- The signing key must be at least 256 bits and provisioned out-of-band. HMAC
  is a bootstrap mechanism; production should use asymmetric signatures and
  managed key rotation. Never place the signing secret in a job envelope.
- `EnvelopeReplayGuard` persists organization-scoped idempotency consumption
  and rejects reuse of a signed envelope until its expiry. Verify the signature
  before consuming the payload; persist this guard on durable worker storage.
- `leases.py` uses SQLite transactions and monotonically increasing fencing
  tokens. Released rows are retained so a token is never reused. This is
  single-host coordination only; multi-host scheduling must use a shared
  transactional store or scheduler with equivalent compare-and-set fencing.
  Every heartbeat and side effect must re-check the current token.
- `stage_artifact` accepts only regular files under an explicitly allowed
  source root, copies them into a private staging directory and records size
  and SHA-256 digest. Production object storage still needs immutable versions,
  tenant-scoped credentials, retention policy and signed transfer grants.

## Admission and fenced worker sessions

`runtime.py` composes signature verification, persistent one-time envelope consumption and lease acquisition into one admission boundary. It returns a session with a fencing token; callers must invoke `assert_current` before each externally visible side effect and renew before expiry. Failed replay consumption releases the just-acquired lease. This is still single-host SQLite coordination and does not launch processes or enforce OS quotas.

## Checkpoint commit and recovery

`CheckpointStore` commits a manifest only after checking artifact location,
size and SHA-256 digest. It fsyncs a temporary manifest and uses an atomic
create-if-absent hard link as the commit point, preventing sequence overwrite.
Recovery scans valid sequences newest-first and accepts only a manifest whose
job ID, pinned base-model revision, dataset provenance fingerprint and every
artifact digest match. Corrupt or incompatible checkpoints are skipped. This
does not deserialize model state or prove framework-level resume.

## Evaluation and model package evidence

- `evaluation.py` creates a deterministic evidence report from executed
  benchmark results and explicit per-metric min/max thresholds. Missing metrics
  produce an `incomplete` gate; failed thresholds produce `failed`.
- `registry.py` creates immutable, content-hashed local model-package
  manifests only when the evaluation evidence digest verifies and the gate is
  `passed`. The manifest pins the base model, dataset and artifact hashes.
- A package marked `promotion_eligible` is only a handoff candidate. It is
  explicitly `not_deployed`; this is not the central tenant-scoped model
  registry, deployment authorization, or a production model release.

## Explicitly not enabled

No process launcher, arbitrary command execution, model/dataset downloader,
GPU scheduler, distributed lease service, network artifact store, training
framework, benchmark runner, central registry API, or deployment worker is
enabled by this package. Before training execution is enabled, add container/VM
isolation, non-root identity, read-only mounts, network egress policy,
OS-enforced CPU/RAM/GPU/disk/time limits, signed worker identity, shared lease
fencing, idempotent remote artifact promotion, audit/outbox integration and
end-to-end crash/restart and evaluation tests.
