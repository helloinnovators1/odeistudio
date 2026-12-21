# ODEI Studio — Exact-Head CI Evidence Update

Date: 2026-12-21

## PR #334 — repository analysis max_chunks validation

Exact head: `3adfdc7c656fa1107b7efd0a6c82bd27445884c0`

All required workflows for this exact commit completed successfully:

| Workflow | Run ID | Result |
|---|---:|---|
| Desktop Release | 50736276677 | Success |
| API CI | 50736276740 | Success |
| Security Scanning | 50736276709 | Success |
| API Container Build | 50736276701 | Success |

The Desktop Release workflow includes Windows, Linux and macOS packaging. This is packaging validation; the separate release-asset publication job is not implied by this result.

## Scope of the code change

The repository-analysis `max_chunks` parameter now rejects booleans, non-integers and out-of-range values, with regression tests for malformed inputs. This is a focused input-validation improvement under issue #86.

It does not establish multilingual parsing, Tree-sitter coverage, symbol/reference graphs, incremental indexing, semantic retrieval quality, authenticated UI provenance, or full issue #86 acceptance.

## Module acceptance status

- Issue #86 — repository intelligence: partial; continue multilingual parsing, reference/dependency graph, incremental updates, exclusions, deletion propagation, retrieval evaluation and authenticated provenance acceptance.
- Issue #87 — Companion transactions: partial; continue fault-injected multi-file transaction, rollback, restart recovery, external-edit conflict and Windows/POSIX path-safety acceptance.
- Issue #88 — governed NEXUS loop: partial; continue full authenticated approval-to-worker-to-apply-to-verification-to-owner-acceptance journey and restart/cancellation/replay fault injection.

## Release and security boundaries

- PR #334 remains Draft/unmerged; exact-head CI success is not independent review or merge approval.
- Do not enable write-capable NEXUS tools until the complete approval, execution, recovery and independent-verification security gates pass.
- Do not deploy production traffic, mutate production data, change credentials or bypass Vercel deployment limits as part of this evidence update.
