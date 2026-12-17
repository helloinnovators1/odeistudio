# ODEI Model Training & Intelligence Platform

**Status:** Architecture baseline / implementation plan  
**Owner:** ODEI Universal Model Infrastructure  
**Scope:** ODEI Studio, NEXUS, MAC and MAD  
**Principle:** Reuse interoperable training frameworks; ODEI owns governance, orchestration contracts, lifecycle, routing and operational evidence.

## 1. Objective

Build first-class infrastructure to prepare datasets; train and fine-tune authorized models; evaluate, register, deploy, monitor and roll back model versions; and improve NEXUS from verified, consented task outcomes.

This document is an implementation baseline, not evidence that training workers, GPU capacity, proprietary weights or production training are already operational.

## 2. Repository baseline verified on main

The current repository contains:
- `apps/api/odei_api/model_client.py`: server-side model catalog and OpenAI-compatible inference routing. It resolves provider credentials server-side and does not implement model training.
- `apps/api/odei_api/services/agent_runtime.py`: bounded NEXUS Responses API tool loop. Its system policy currently limits the agent to read-only workspace inspection and review-only proposals; it is not a training or self-modification loop.
- Existing NEXUS, MAC and MAD services, plus provider capability/deployment research.
- A historical mirrored foundation-model build pack under `docs/upstream/mirror/`. Its referenced `apps/ai/foundation/` scaffold is not present in the current main-branch tree. The mirrored document is reference material, not implementation evidence.

No current-main training worker, dataset pipeline, GPU scheduler, experiment tracker, fine-tuning pipeline, model artifact registry, or model-evaluation promotion gate was identified in this repository tree inspection. This is a bounded source audit, not a claim that no external provider offers such capabilities.

## 3. Architecture boundaries

### 3.1 ODEI owns the control plane

ODEI should own:
- Provider-neutral model and dataset metadata.
- Dataset provenance, consent, licensing and retention policy.
- Training-job lifecycle and authorization.
- Compute-provider adapters and budget enforcement.
- Experiment metadata and evaluation policy.
- Model artifact registration, immutable versioning and lineage.
- Deployment approvals, canary policy, health checks and rollback.
- NEXUS model routing and specialist capability metadata.
- MAD audit, metrics, alerts and incident evidence.

### 3.2 Integrate specialist engines

Use pluggable adapters rather than hard-coding one framework:
- PyTorch as a supported deep-learning runtime.
- Hugging Face Transformers for model and tokenizer integration.
- PEFT for LoRA and other parameter-efficient methods.
- TRL for supported SFT and preference-optimization workflows.
- NVIDIA NeMo for advanced/distributed training where hardware and model compatibility justify it.
- Kubeflow or an equivalent scheduler for Kubernetes-based distributed workloads.
- MLflow or an equivalent backend for experiment tracking and model registry.
- vLLM, Ollama and compatible runtimes for inference where the artifact format and architecture are supported.

Adapters must advertise tested capabilities and versions. A framework being named in configuration must never be treated as proof that a job can run.

## 4. Logical services

1. **Dataset service** — ingest, validate, classify, deduplicate, split, fingerprint and register datasets.
2. **Governance service** — authorize each dataset purpose; enforce consent, license, PII, secrets, retention and deletion requirements.
3. **Model catalog** — record base model identity, source, architecture, tokenizer, license, revision, supported tasks and runtime compatibility.
4. **Training orchestrator** — create, queue, cancel, retry, pause/resume and reconcile training jobs.
5. **Compute adapters** — discover and allocate local/cloud GPU resources; enforce quotas, budgets, isolation and cleanup.
6. **Training workers** — execute pinned, reproducible recipes in isolated environments; emit structured progress and checkpoints.
7. **Experiment tracker** — capture immutable configuration, source revisions, dataset fingerprints, seeds, metrics, logs and artifacts.
8. **Evaluation service** — run task-specific, held-out, safety, privacy, robustness, latency and regression suites.
9. **Model registry** — register immutable model versions and adapters with full lineage and signed artifact metadata.
10. **Deployment controller** — stage, canary, promote, monitor and roll back approved versions.
11. **NEXUS learning pipeline** — curate explicitly authorized, verified task outcomes into candidate datasets; never train directly from raw chat by default.
12. **MAD observability** — correlate jobs, GPU utilization, cost, failures, evaluation results, deployments and incidents.

## 5. Core lifecycle

`DRAFT -> VALIDATING -> QUEUED -> PROVISIONING -> RUNNING -> CHECKPOINTING -> COMPLETED`

Terminal and recovery states:
- `FAILED`, `CANCELLED`, `EXPIRED`, `BUDGET_EXCEEDED`, `INTERRUPTED`.
- Interrupted jobs may resume only from a verified compatible checkpoint and immutable configuration.
- A completed training job is not a deployable model by itself.
- Evaluation and deployment are separate gated state machines.

Model release lifecycle:
`REGISTERED -> EVALUATING -> EVALUATION_PASSED -> STAGED -> CANARY -> PRODUCTION`

Failure or withdrawal:
`REJECTED`, `QUARANTINED`, `ROLLED_BACK`, `REVOKED`.

## 6. Initial training methods

Deliver in increasing complexity:
1. LoRA/QLoRA supervised fine-tuning for compatible open-weight models.
2. Full or partial SFT when resource and license requirements are satisfied.
3. Preference optimization (for example DPO) from explicitly reviewed preference pairs.
4. Distillation and quantization with capability/regression evaluation.
5. Continued pretraining on governed domain corpora.
6. Distributed pretraining only after data, compute, safety, cost and evaluation gates are demonstrated.

Reinforcement learning must be a later, isolated capability with reward-hacking tests, sandboxed environments and human-reviewed promotion. Do not allow an agent to modify its own production policy or promote its own model.

## 7. API contract direction

Versioned APIs should cover:
- `/api/v1/datasets` — create, inspect, validate and retire datasets.
- `/api/v1/training/jobs` — create, list, inspect, cancel and retry jobs.
- `/api/v1/training/jobs/{id}/events` — authenticated progress/event stream.
- `/api/v1/experiments` — experiment metadata and metrics.
- `/api/v1/evaluations` — evaluation runs, results and gates.
- `/api/v1/models` — model catalog and immutable versions.
- `/api/v1/models/{id}/deployments` — stage, promote and roll back.
- `/api/v1/compute/providers` — provider capabilities, health and quotas.

All endpoints require tenant/workspace authorization, schema validation, idempotency where applicable, audit events and bounded pagination. Never accept arbitrary shell commands, container images, provider URLs or credentials from a browser client.

## 8. Minimum persisted records

- Dataset: owner/tenant, source, license, consent purpose, classification, fingerprint, schema, split manifest, lineage, retention and status.
- Training job: requester, authorization, method, base-model revision, dataset versions, pinned recipe/container, resource request, budget, seed, status, timestamps and cancellation state.
- Checkpoint: job, step, immutable artifact URI, checksum, compatibility metadata and recovery status.
- Experiment: job, parameters, code revision, environment, metrics and artifact references.
- Evaluation: model version, benchmark version, dataset split, scores, thresholds, safety findings and signed decision.
- Model version: base lineage, adapter/full weights, tokenizer, format, license, checksum, model card, evaluation evidence and lifecycle state.
- Deployment: model version, target runtime, traffic allocation, health, approval, rollback target and audit references.

Store large datasets and model artifacts in private object storage; MongoDB should hold metadata and lifecycle records, not multi-gigabyte model weights.

## 9. Security and governance requirements

- Default-deny training-data contribution. Conversation use for inference, memory, RAG and model training are separate purposes.
- Explicit, revocable authorization for user-contributed training data.
- Dataset licensing and provenance checks before job admission.
- PII, secrets, malware, prompt-injection and poisoning screening.
- Tenant isolation and per-job least-privilege identities.
- Isolated, ephemeral workers; no production credentials in training containers.
- Pinned dependencies, images, model revisions and checksums; scan artifacts and dependencies.
- Encrypt data and artifacts in transit and at rest; use scoped secret references.
- Budget ceilings, GPU quotas, timeouts, concurrency limits and automatic worker cleanup.
- Immutable audit trail for dataset access, job execution, evaluation and model promotion.
- Human approval for production promotion; automatic rollback on configured health/regression thresholds.
- Dataset deletion and consent withdrawal must propagate to derived datasets and future training eligibility; previously trained model handling requires a documented legal and technical policy.

## 10. Delivery sequence and exit criteria

### Milestone 0 — repository and contract baseline
- Confirm existing API conventions, tenant model, MongoDB repositories, auth, audit, worker queues and deployment patterns.
- Approve schemas, state machines and threat model.
- Exit: architecture and API contracts reviewed against current code; no duplicate registry or queue is introduced.

### Milestone 1 — metadata and governance
- Dataset/model/job/experiment/evaluation schemas and repositories.
- Authorization, provenance, consent, retention and audit controls.
- Exit: integration tests prove tenant isolation, invalid dataset rejection and audit completeness.

### Milestone 2 — local adapter and first LoRA job
- A local development worker using a pinned, supported training recipe.
- Job lifecycle, checkpointing, cancellation, failure recovery and resource limits.
- Exit: reproducible small-model adapter training completes on a declared compatible host; no GPU availability is assumed on API servers.

### Milestone 3 — evaluation and registry
- Held-out task benchmarks, safety/regression gates, checksums and immutable model registration.
- Exit: failed candidates cannot be promoted; results are reproducible and linked to exact data/model revisions.

### Milestone 4 — deployment and rollback
- Runtime adapters, staging, canary, health checks and rollback.
- Exit: deploy a passing candidate to a non-production runtime and demonstrate rollback.

### Milestone 5 — cloud/distributed compute
- Provider adapters, GPU discovery, quotas, budgets, isolated worker provisioning and teardown.
- Exit: real authenticated provider test, cost accounting and recovery test for each supported provider.

### Milestone 6 — NEXUS verified learning
- Consent-aware outcome curation, human review, SFT/preference dataset creation and scheduled experiments.
- Exit: candidate improves a held-out NEXUS benchmark without unacceptable safety or regression changes.

### Milestone 7 — advanced training
- Continued pretraining, distillation, multimodal and reinforcement-learning workflows only when their independent readiness gates pass.

## 11. Acceptance and reporting rules

Every capability must be labeled one of:
- `not_implemented`
- `scaffolded`
- `locally_tested`
- `provider_connected`
- `production_verified`

A successful API response or queued job is not proof of training completion. A completed job is not proof of model quality. A passing benchmark is not proof of production readiness. Production readiness requires verified deployment, monitoring, security, cost controls and rollback evidence.

## 12. Immediate implementation priorities

1. Inspect and reuse the existing auth, tenant, MongoDB, worker, audit and event-stream patterns.
2. Add typed dataset, training-job, experiment, evaluation and model-version records.
3. Implement governance and job state machine before connecting GPU providers.
4. Add a local-only LoRA worker adapter behind explicit capability detection.
5. Add evaluation gates and immutable registry before any serving integration.
6. Integrate MAC for compute lifecycle and MAD for telemetry/audit.
7. Integrate NEXUS only through approved, verified learning records.

Do not add heavy training dependencies to the public API runtime. Training frameworks belong in separately pinned worker images/extras so normal ODEI API deployments remain lean.
