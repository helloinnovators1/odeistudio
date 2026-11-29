# MAC Synthetic Demo Data Governance

**Status:** Merged into `main` in PR #136; implementation is partial and not production-accepted.

## Safety model
Demo records are synthetic, deterministic, and tagged with the reserved marker `odei-demo-v1`. No real credentials, users, customer content or external service secrets are used. Seed is idempotent. Remove deletes only records bearing this exact marker from the demo fixture collection; it never targets production business collections.

The controls are authorized by the server-owned MAC operator registry, not client role claims. `platform_owner`, `super_admin` and `infrastructure_admin` roles receive `mac:demo:manage`. Status reads require `mac:read`. Successful mutations and denied permission decisions are audit logged. Mutations and success audit events require MongoDB transactions; if transaction support or audit storage is unavailable, no mutation is committed.

## API
- `GET /api/v1/mac/demo-data`: status, fixture count, enabled/hidden flags. MAC-read permission.
- `POST /api/v1/mac/demo-data/seed`: idempotent seed/refresh of fixtures.
- `PATCH /api/v1/mac/demo-data`: strict booleans for `enabled` and/or `hidden`.
- `DELETE /api/v1/mac/demo-data`: removes marked fixtures; automatically turns demo data OFF and hidden.

All calls require the ODID bearer token and no ambient browser credentials are sent by the web client.

## Control semantics
- Demo data defaults OFF and visible flag defaults false (not hidden).
- Enabling is rejected unless fixtures are seeded.
- Hidden is independent from enabled; hide can be used without changing the enabled flag.
- Seed/refresh preserves the demo-only marker and fixture identifiers, making the operation repeatable.
- Remove is irreversible and requires an explicit confirmation in the UI. It disables and hides the dataset.
- This is a fixture store, not a production data generator. Downstream application modules must explicitly filter/label synthetic records before this is exposed broadly.

## Current synthetic fixture categories
- Two example projects
- Two example tasks
- One execution record
- One synthetic incident

## UI
Merged in PR #136. A dedicated MAC Console modal is accessible from the workbench View menu and Workspace Settings. It includes demo-data controls when an in-memory ODID session and `VITE_ODEI_API_BASE_URL` are configured. Operators can refresh status, seed, turn ON/OFF, hide/unhide, or remove. Server permissions remain authoritative; unauthorized users receive an audited denial. The access token is never persisted by this control panel.


## MAC fixture preview — PR #137 (merged)
A read-only `GET /api/v1/mac/demo-data/fixtures` endpoint requires `mac:read`, returns only seeded records carrying the reserved demo marker (bounded to 100), and is transactionally audited. It returns `configured_visible` based on enabled/hidden settings; this is **not** a claim that product modules currently filter or display demo fixtures. The MAC Console preview labels records as synthetic. Product-wide integration remains a separate acceptance gate.


## Fixture integrity validation — PR #141
A MAC-read-only `GET /api/v1/mac/demo-data/validate` runs deterministic integrity checks over either seeded fixture records or the static template dataset. Checks cover the reserved marker, synthetic IDs, unique IDs, supported module types, required fields/states, project references, sensitive-field absence, and bounded record count/size. The response includes module counts and source (`template` or `persisted`) and is transactionally audited. This is fixture integrity validation, not product-wide E2E acceptance.

## Autonomous test coverage
API tests exercise deterministic seed/refresh, default OFF state, enable gating, hide/unhide independence, marked-only deletion, API authorization, audit event creation and strict request validation. Browser transport tests cover bearer-only calls, endpoint/method contracts, HTTPS validation and permission errors. PR #137 adds read-only preview API and UI tests; it is open and not yet merged. CI is required to verify the exact PR head before merge.
