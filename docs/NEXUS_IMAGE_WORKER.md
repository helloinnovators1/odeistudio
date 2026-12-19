# NEXUS image verification worker

The public API stores uploaded media only in the private `nexus_attachments`
quarantine collection. It does not run ClamAV or Pillow inside the request
process. A separate worker claims quarantined records with an atomic MongoDB
lease, reads bytes under the full organization/project/conversation/issuer/
subject scope, verifies the stored length and SHA-256, scans the exact bytes,
and fully decodes those same bytes before a conditional one-time promotion.

## Start the worker stack

From the repository root, configure the same MongoDB URI/database used by the
API and provide an operator-pinned ClamAV image in the environment:

```sh
export MONGODB_URI='mongodb://...'
export MONGODB_DATABASE='odei_studio'
export CLAMAV_IMAGE='clamav/clamav:stable'
docker compose -f apps/api/compose.nexus-image-worker.yml up --build -d
docker compose -f apps/api/compose.nexus-image-worker.yml ps
docker compose -f apps/api/compose.nexus-image-worker.yml logs -f clamav nexus-image-worker
```

The sample uses the official ClamAV stable tag as a bootstrap default. Production
operators should pin a reviewed immutable image digest, monitor signature
database freshness, and test the exact image before rollout. The worker shares
the ClamAV service network namespace, so the scanner client connects only to
127.0.0.1:3310; the unauthenticated clamd TCP port is not published to the host
or another network.

The worker container has a read-only root filesystem, no Linux capabilities,
no-new-privileges, a bounded temporary filesystem, a 768 MiB memory limit and
one CPU. ClamAV is separately bounded at 2 GiB/two CPUs. These are initial
limits and must be load-tested against the selected ClamAV database and maximum
40-megapixel image policy before production use.

## State transitions and failure behavior

- Upload creates `quarantined`; no API metadata endpoint returns media bytes.
- The worker atomically leases an eligible quarantine record. Crashes leave a
  lease that expires; failed transient scans are retried with bounded backoff.
- Before each scan, the client queries ClamAV VERSION and requires a numeric
  signature database version with a valid UTC update timestamp no older than
  seven days and no more than five minutes in the future. Missing, malformed or
  stale signature evidence leaves the image quarantined.
- A definitive malware verdict, digest/length mismatch, or decode failure moves
  the record to `rejected`. Repeated transient failures move it to
  `review_required` after five attempts.
- Promotion is a conditional MongoDB update requiring exact ownership scope,
  the unchanged digest, and current `quarantined` state. It stores server-derived
  dimensions and scanner evidence and clears the worker lease.
- Clean-byte retrieval requires exact owner scope, `scan_status=clean`, and
  the expected digest; the retrieval service hashes the bytes again.
- Any unknown scanner response, timeout, daemon outage, database error, or
  lost lease fails closed. A worker outage never makes an image model-usable.

## Clean-image chat dispatch

The authenticated Ask/Debug chat endpoints now accept only opaque attachment IDs.
They resolve each reference under the exact organization/project/conversation/
issuer/subject scope, require the clean state, fetch the clean bytes, and verify
SHA-256 again. The user message persists a typed image content block containing
only trusted metadata and the opaque reference; raw bytes are not persisted in
the conversation. Provider input uses a data URL generated server-side from
those verified bytes. Model catalogue entries must explicitly set
supports_images=true; the default is false. The browser sends IDs only and
will not submit images until the attachment list reports model_usable=true.

Never accept the image-capability flag from a browser. Agent inspection remains
excerpt-only and rejects image attachments. Image references are persisted in
the conversation, but the current chat adapter dispatches images attached to
the current user turn only. Rehydrating images from earlier turns into later
model requests remains outstanding. Previewing clean images in the browser is
also not implemented.
