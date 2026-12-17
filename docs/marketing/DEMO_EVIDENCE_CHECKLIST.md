# ODEI Studio — Demo and Evidence Publishing Checklist

## Purpose

Every public demonstration must show what the product actually did, in a known environment, on a known revision. A polished recording is not evidence of production readiness.

## Evidence record

For each demo, record:
- Demo title and intended audience.
- Capture date and environment (local, preview, staging or production).
- Repository commit SHA and relevant PR/issue.
- Build/version and feature flags.
- Exact steps performed and expected outcome.
- Test/CI evidence and its scope.
- Observed limitations, errors and manual interventions.
- Whether data is synthetic.
- Reviewer and approval date.
- Asset location and approved public URL.

## Capture rules

1. Use an approved, isolated demo project and synthetic data.
2. Never record real credentials, access tokens, connection strings, private keys, customer data, private repositories or personal information.
3. Hide browser bookmarks, unrelated tabs, desktop notifications, terminal history and environment variables.
4. Avoid showing internal admin endpoints, private deployment URLs or account identifiers.
5. Do not edit a recording in a way that hides failures or implies an automated step happened when it was manual.
6. Add on-screen labels such as "prototype", "local demo", "preview" or "experimental" where relevant.
7. Keep a raw internal capture for verification; publish only the reviewed, redacted export.
8. Provide captions and an accessible text description.

## Capability-specific evidence

| Demonstration | Minimum evidence before public claim |
|---|---|
| NEXUS chat | Exact commit, selected provider/environment, successful request and response, known limitations and consent behavior. |
| Streaming | Recorded stream completion/cancellation and reconnect behavior if those are claimed. |
| Repository inspection | Exact selected files, scope boundaries and evidence that unselected files were not silently uploaded. |
| Planning/approval | Show the plan record and approval boundary; do not imply approval itself executes work. |
| Patch proposal/apply | Show diff, hashes/approval flow and precise one-file limitation where applicable. |
| Agent execution | Exact run, approved profile, consent, worker environment, event/result record and security limitations. |
| Model routing/training | Provider/model/version and real inference or training evidence; distinguish inference, fine-tuning and training from scratch. |
| Desktop | Published artifact, checksum, signing status and real-device install test for the exact OS/version. |
| Production deployment | Exact production URL, deployment revision, authenticated smoke and operational acceptance record. |

## Status vocabulary

- **Implemented foundation:** code exists and baseline tests support the described scope.
- **Partially operational:** a limited path works; acceptance remains incomplete.
- **Experimental/prototype:** suitable for evaluation, not a general availability promise.
- **In development:** active engineering work; no availability guarantee.
- **Production accepted:** only after the documented production gates pass and evidence is reviewed.

## Approval gate

No public demo is published until engineering and product/security reviewers confirm that:
- the capture corresponds to the stated commit/environment;
- all claims match observed behavior;
- the video/image is free of sensitive data;
- known limitations are disclosed;
- any third-party material is licensed or used with permission.

Keep an evidence ledger alongside each campaign post. Link the public post to a relevant commit, PR, issue or documentation page whenever possible.
