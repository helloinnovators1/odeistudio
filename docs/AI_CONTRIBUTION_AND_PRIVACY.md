# AI Contribution and Privacy Center

**Status:** The authenticated, organization-scoped per-account preference API, versioned MongoDB store, and NEXUS privacy settings panel are implemented in the development branch. The global Studio Settings → Privacy surface, contribution ingestion/export pipeline, and collection-boundary enforcement are not implemented or production-verified. Preferences are saved for future feature availability only; no ODEI model-improvement collection is active. Do not represent this as an active collection system.

## Current NEXUS data-flow disclosure

- Authenticated cloud conversations are stored in the project conversation store under the authenticated owner, organization, and project scope.
- Before a cloud request, NEXUS requires an affirmative, per-request consent to send the prompt and any explicitly selected excerpts to the configured model provider.
- The local Ollama demo keeps its conversation history in device-local IndexedDB and sends model requests to the loopback Ollama service.
- This repository does not currently implement an ODEI model-improvement contribution ingestion or training-export pipeline. Do not tell users that their chats are reviewed or used to train ODEI models.
- Provider-side retention, human review, and model-training use are separate from ODEI controls. They must be disclosed from verified provider/account terms; the ODEI consent checkbox cannot change provider behavior.

The first cloud message must show this disclosure before submission. If the selected provider's data-use posture is unknown, say so plainly and advise users not to submit confidential material until it is verified.

## Product decision: contribution defaults

ODEI Studio will expose three independent contribution controls. The requested product default for each control is **OFF**. No conversation, coding session, or code snippet is eligible for ODEI model-improvement contribution until the user affirmatively enables the relevant category:

| Setting | Default | What it covers |
|---|---:|---|
| Share chats for model improvement | OFF | Conversation prompts, responses and feedback |
| Share coding sessions | OFF | Selected coding interactions and development feedback |
| Share code snippets | OFF | Code examples the user explicitly selects for contribution; never an entire repository by default |

These are separate controls. Turning one off must not silently change the other two. The API persists each category independently with OFF defaults, account/organization identity scoping, optimistic version checks, and audit events. The settings screen must state that preferences are saved for future feature availability only and that no ODEI model-improvement collection is active.

### Important distinction for code snippets

The OFF default disables contribution. If a user later opts in, code snippets still require explicit selection and confirmation; no repository-wide collection is enabled. A code snippet is eligible only after a user explicitly selects that snippet and confirms the contribution action. Do not infer permission to share a full file, folder, workspace, repository, terminal history, or unselected code from this setting.

## User experience

The NEXUS account privacy view now exposes the three independent controls, persisted state, preference version, and notice version. The global Studio Settings → Privacy surface remains outstanding. Show the current state, a concise scope description, the applicable ODEI privacy notice version, and the last-change time. Users can change any setting at any time.

Before the first contribution is sent, show a clear notice explaining that these controls are OFF by default, what information each category covers, the purpose of model improvement, and how to turn the controls off. Do not hide this disclosure in a lengthy policy or use a misleading confirmation.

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

Turning a category ON requires an explicit, recorded choice. Turning a category OFF stops new collection and future contribution for that category as soon as the change is effective. Propagate withdrawal to queues, staging stores, derived datasets, and scheduled exports; cancel pending eligible work where feasible. Provide a contribution history and a deletion/request workflow for contributed records where technically and legally possible.

Be explicit that withdrawal cannot necessarily reverse model training already completed or remove information from an already-trained model. Define and publish retention periods for raw contributions, staging copies, derived datasets, audit metadata, and backups before enabling production collection. Do not promise deletion from model weights unless a verified unlearning capability and evidence exist.

## Organization and administrator governance

- Enterprise/workspace administrators can enforce OFF or narrower allowed scopes for their organization.
- Personal settings may narrow an organization's allowed scope but cannot broaden it.
- Administrative policy changes are versioned, auditable, and communicated to affected users.
- MAC exposes policy and compliance status, not unrestricted access to raw contributed conversations or code.
- No administrator can use this feature to bypass project permissions, repository access controls, or data classification rules.

## Acceptance gates before production enablement

- Three independent settings render OFF by default and persist across sessions/devices.
- First-use disclosure clearly communicates the OFF defaults and the separate code-snippet selection requirement.
- Per-chat and per-project exclusions override the account-level defaults.
- Organization-level restrictions override personal preferences.
- Automated tests prove OFF blocks collection/export at every relevant boundary and missing preference state fails closed.
- Secret-redaction, tenant-isolation, retention, withdrawal, deletion propagation, and audit tests pass.
- Provider-specific data-use posture is visible and cannot be changed by ODEI's contribution controls.
- Privacy/security review approves the exact data inventory, lawful basis/consent model, retention schedule, notice wording, and launch jurisdictions.

**Delivery note:** The authenticated preference API/store and its audit/version controls are implemented in the current NEXUS development branch. The global Studio Settings → Privacy surface, contribution ingestion/export pipeline, collection-boundary enforcement, organization administrator overrides, and provider controls remain outstanding. Saving an ON preference does not start any collection or submit data anywhere.
