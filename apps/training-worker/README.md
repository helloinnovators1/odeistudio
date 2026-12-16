# ODEI isolated training worker

This package is intentionally separate from `apps/api` and has no runtime
dependencies. Its read-only hardware inventory probe reports visible CPU,
host memory, OS and optional NVIDIA/ROCm CLI inventory:

```bash
cd apps/training-worker
python -m pip install -e .
odei-training-capabilities
```

The JSON output distinguishes visible hardware from actual training readiness.
A successful `nvidia-smi` or `rocm-smi` probe is not sufficient to claim that
a training framework can use the device.

## Checkpoint commit and recovery

`odei_training_worker.checkpoints.CheckpointStore` commits a manifest only
after checking each artifact's location, size and SHA-256 digest. The manifest
is written to a temporary file, fsynced and atomically renamed; recovery scans
newest-first and accepts only a manifest whose job ID, pinned base-model
revision, dataset provenance fingerprint and every artifact digest match.
Corrupt or incompatible checkpoints are skipped. The module never deserializes
model state and does not claim that a training framework can resume successfully.

## Security boundary

- Do not import the FastAPI application or load its credentials.
- Do not accept arbitrary shell commands, user-supplied Python, or untrusted
  model/dataset paths as executable input.
- Run as a non-root identity in a dedicated container/VM with restricted
  filesystem, network egress, CPU, RAM, GPU and wall-clock limits.
- The API submits signed, versioned job envelopes; the worker verifies scope,
  expiry, idempotency and lease ownership before execution.
- Capability discovery is informational only. Framework-specific device
  allocation tests, scheduler lease fencing, artifact staging and an end-to-end
  resume test are still required before training execution is enabled.
