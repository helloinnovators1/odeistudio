# NEXUS provider usage metering

NEXUS records provider-reported input, output and total token counts for both
streamed and non-streamed chat responses. The usage ledger is stored in the
MongoDB `nexus_usage` collection and is scoped to organization, project,
conversation, identity issuer and identity subject.

The ledger stores no prompt text, response text, image bytes, access tokens or
provider credentials. Each record is keyed by a unique request ID so retries
are idempotent. Token counts are accepted only when the provider reports
non-negative integer values and the total is at least the sum of input and
output counts. Missing or malformed provider usage is not estimated.

The chat UI displays the latest response's provider-reported token counts.
The durable store also exposes an owner-scoped bounded listing method for a
future usage history view. This implementation does not estimate currency
costs, because provider pricing and cached/reasoning token accounting differ
by provider and model.

Streaming usage is persisted before the assistant turn is finalized. If the
usage ledger is unavailable, NEXUS emits a safe completion error instead of
claiming that usage was recorded. A cancelled or interrupted provider stream
that never emits a final usage object cannot be metered from partial token
estimates; it remains unrecorded rather than inventing counts.
