# ODEI isolated training worker

This package is intentionally separate from `apps/api` and has no runtime
dependencies. Its read-only hardware inventory probe reports visible CPU,
host memory, OS and optional NVIDIA/ROCm CLI inventory:

```bash
cd apps/training-worker
python -m pip install -e .
odei-training-capabilities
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
- `leases.py` uses SQLite transactions and monotonically increasing fencing
  tokens to reject stale local worker processes after lease expiry/reclaim.
  This is single-host coordination only; multi-host scheduling must use a
  shared transactional store or scheduler with equivalent compare-and-set
  fencing. Every heartbeat and side effect must re-check the current token.
- `stage_artifact` accepts only regular files under an explicitly allowed
  source root, copies them into a private staging directory and records size
  and SHA-256 digest. A production object-store adapter still needs immutable
  object versions, tenant-scoped credentials, retention policy and signed
  upload/download grants.

## Checkpoint commit and recovery

`odei_training_worker.checkpoints.CheckpointStore` commits a manifest only
after checking each artifact's location, size and SHA-256 digest. The manifest
is written to a temporary file, fsynced and atomically renamed; recovery scans
newest-first and accepts only a manifest whose job ID, pinned base-model
revision, dataset provenance fingerprint and every artifact digest match.
Corrupt or incompatible checkpoints are skipped. The module never deserializes
model state and does not claim that framework-level resume has succeeded.

## Explicitly not enabled

No process launcher, arbitrary command execution, model/dataset downloader,
GPU scheduler, distributed lease service, network artifact store, training
framework, evaluation gate or model registry is enabled by this package yet.
Before execution is enabled, add container/VM isolation, non-root identity,
read-only mounts, network egress policy, OS-enforced CPU/RAM/GPU/disk/time
limits, signed worker identity, shared lease fencing, idempotent artifact
promotion, audit/outbox integration and end-to-end crash/restart tests.
