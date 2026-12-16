# ODEI isolated training worker

This package is intentionally separate from `apps/api` and has no runtime
dependencies. Its first deliverable is a read-only hardware inventory probe:

```bash
cd apps/training-worker
python -m pip install -e .
odei-training-capabilities
```

The JSON output distinguishes visible hardware from actual training readiness.
A successful `nvidia-smi` or `rocm-smi` probe is not sufficient to claim that
CUDA/ROCm is usable by a training framework. A later worker release must add
framework-specific allocation tests, scheduler isolation, resource limits,
job-lease fencing, artifact staging, and durable checkpoint reporting.

## Security boundary

- Do not import the FastAPI application or load its credentials.
- Do not accept arbitrary shell commands, user-supplied Python, or untrusted
  model/dataset paths as executable input.
- Run as a non-root identity in a dedicated container/VM with restricted
  filesystem, network egress, CPU, RAM, GPU and wall-clock limits.
- The API submits signed, versioned job envelopes; the worker verifies scope,
  expiry, idempotency and lease ownership before execution.
- Capability discovery is informational only. It does not provision compute,
  fetch datasets, load model weights, or start training.
