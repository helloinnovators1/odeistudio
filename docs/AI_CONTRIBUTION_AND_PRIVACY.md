# AI Contribution and Privacy Center

**Status:** Product/security specification; implementation is not yet verified.


## Model training capability boundary

**Implementation status: no complete ODEI-native model-training lifecycle is verified in the repository evidence reviewed for this audit.** Existing NEXUS provider calls and model inference, provider/model selection, embedding generation and semantic retrieval are not model training or fine-tuning.

The following must remain separately tracked as unverified/not delivered until code, tests and operational evidence demonstrate otherwise:
- governed dataset ingestion, provenance, consent, curation, deduplication and versioning;
- training/fine-tuning job orchestration, compute/runtime adapters, quotas and cancellation;
- checkpoint/artifact storage, lineage and reproducibility;
- evaluation datasets, safety/privacy benchmarks, regression gates and model promotion;
- trained-model registry, deployment/serving, monitoring, rollback and deletion/unlearning controls.

The three contribution settings below are a product/security specification, not an implemented training-data pipeline. They do not authorize provider training, and their presence must not be used to claim that ODEI currently trains models. Any future training implementation must enforce the consent, tenant-isolation, withdrawal, retention and audit boundaries in this document before collecting or exporting training data.

## Product decision: contribution defaults

ODEI Studio will expose three independent contribution controls. The requested product default for each control is **ON**:

| Setting | Default | What it covers |
|---|---:|---|
| Share chats for model improvement | ON | Conversation prompts, responses and feedback |
| Share coding sessions | ON | Selected coding interactions and development feedback |
| Share code snippets | ON | Code examples the user explicitly selects for contribution; never an entire repository by default |

These are separate controls. Turning one off must not silently change the other two. The settings screen must state the active defaults plainly and make each control easy to change.

### Important distinction for code snippets

The ON default enables the contribution feature, not automatic repository-wide collection. A code snippet is eligible only after a user explicitly selects that snippet and confirms the contribution action. Do not infer permission to share a full file, folder, workspace, repository, terminal history, or unselected code from this setting.

## User experience

Provide the controls in Studio Settings → Privacy and in the NEXUS account privacy view. Show the current state, a concise scope description, the applicable ODEI privacy notice version, and the last-change time. Users can change any setting at any time.

Before the first contribution is sent, show a clear notice explaining that these controls are ON by default, what information each category covers, the purpose of model improvement, and how to turn the controls off. Do not hide this disclosure in a lengthy policy or use a misleading confirmation.

Provide a per-conversation / per-project exclusion ("Do not contribute") that overrides the corresponding account-level defaults for that scope. Organization policy may enforce stricter privacy settings; an organization restriction must never be silently overridden by a user's personal setting.

## ODEI contribution is not provider consent

ODEI's contribution settings govern use by ODEI for ODEI model and product improvement only. They do **not** grant permission to OpenAI, Anthropic, Google, or another model/inference provider to train on customer prompts, responses, code, or feedback.

Maintain a distinct provider privacy and data-processing record for every configured provider, including applicable training use, retention, zero-data-retention commitments, subprocessors, region, and contractual scope. Where provider terms or account configuration do not establish the expected privacy posture, disclose the uncertainty and do not claim ODEI's toggle changes provider behavior. Respect provider opt-outs and enterprise agreements independently.

## Collection and security requirements

1. Enforce the effective setting at every collection and export boundary: chat persistence, coding-session telemetry, feedback capture, prompt/response logging, analytics, training-data staging, and downstream export.
2. Record a versioned contribution preference with subject, tenant/organization, category, state, timestamp, notice/policy version, and source of the change. Keep an auditable change history without retaining the contributed content merely to prove the preference.
3. Apply secret detection and redaction before any eligible contribution leaves the user's trust boundary. Never intentionally collect credentials, access tokens, private keys, passwords, connection strings, or other secrets for model improvement.
4. Minimize content. Exclude unrelated personal data, private customer data, and restricted project material. Respect project-level exclusions and organization retention / data-classification policies.
5. Encrypt contribution records and transfers, enforce tenant isolation and least privilege, restrict training-data access, and audit access and export operations.
6. Do not treat ordinary product telemetry, operational/security logs, abuse investigations, or legally required processing as model-improvement contribution. Explain those distinct purposes in the privacy notice.
7. Do not use a consent flag as the sole enforcement mechanism. The ingestion/export pipeline must fail closed when preference state is missing, stale, contradictory, or unavailable.

## Withdrawal, retention, and deletion

Turning a category OFF stops new collection and future contribution for that category as soon as the change is effective. Propagate withdrawal to queues, staging stores, derived datasets, and scheduled exports; cancel pending eligible work where feasible. Provide a contribution history and a deletion/request workflow for contributed records where technically and legally possible.

Be explicit that withdrawal cannot necessarily reverse model training already completed or remove information from an already-trained model. Define and publish retention periods for raw contributions, staging copies, derived datasets, audit metadata, and backups before enabling production collection. Do not promise deletion from model weights unless a verified unlearning capability and evidence exist.

## Organization and administrator governance

- Enterprise/workspace administrators can enforce OFF or narrower allowed scopes for their organization.
- Personal settings may narrow an organization's allowed scope but cannot broaden it.
- Administrative policy changes are versioned, auditable, and communicated to affected users.
- MAC exposes policy and compliance status, not unrestricted access to raw contributed conversations or code.
- No administrator can use this feature to bypass project permissions, repository access controls, or data classification rules.

## Acceptance gates before production enablement

- Three independent settings render with the specified ON defaults and persist across sessions/devices.
- First-use disclosure clearly communicates the ON defaults and the separate code-snippet selection requirement.
- Per-chat and per-project exclusions override the account-level defaults.
- Organization-level restrictions override personal preferences.
- Automated tests prove OFF blocks collection/export at every relevant boundary and missing preference state fails closed.
- Secret-redaction, tenant-isolation, retention, withdrawal, deletion propagation, and audit tests pass.
- Provider-specific data-use posture is visible and cannot be changed by ODEI's contribution controls.
- Privacy/security review approves the exact data inventory, lawful basis/consent model, retention schedule, notice wording, and launch jurisdictions.

**Delivery note:** This document records the product decision and required behavior. It does not mean the UI, preference store, ingestion enforcement, training pipeline, or provider controls have already been implemented.


## Implementation evidence note — 2026-12-31

This remains a product/security specification, not verified runtime behavior. The contribution defaults described above must not be treated as permission to collect or transmit user data until the controls, first-use disclosure, per-project exclusion, organization override, retention/deletion and audit paths are implemented and independently tested. The 134-file documentation audit did not find evidence that this specification is fully wired into the product.