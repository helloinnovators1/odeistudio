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

## Still required before model use

This worker verifies and retrieves bytes, but it does not yet bind image blocks
into persisted conversation messages or pass clean bytes to a provider. The
authenticated chat request must resolve only clean references, enforce the
selected model's image capability, construct provider-specific image content,
and persist the message block under the same conversation transaction. Until
that integration is implemented and tested, clients must continue to treat
uploads as quarantined/unavailable and must not send them to a model.
