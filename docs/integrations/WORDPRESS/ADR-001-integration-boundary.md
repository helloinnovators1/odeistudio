# ADR: ODEI Studio for WordPress integration boundary

- **Status:** Proposed
- **Date:** 2026-12-26
- **Decision owners:** ODEI Studio maintainers
- **Related research:** [Global research and architecture](RESEARCH_AND_ARCHITECTURE_2026-12-26.md)

## Context

WordPress now has an Abilities API (6.9+) and a canonical MCP Adapter plugin. Competitors already offer AI content/site editing and MCP connectivity. ODEI also has an existing identity, tenant, task, approval, worker, audit and infrastructure architecture. A WordPress connector must not create a parallel agent orchestrator or bypass existing security gates.

## Decision

1. Build a separately packaged GPL-compatible WordPress plugin named **ODEI Studio for WordPress**.
2. Keep WordPress as a constrained connector and local authorization enforcement point.
3. Keep ODID, tenant/project authorization, NEXUS planning, approval, durable execution and audit authoritative in ODEI.
4. Integrate with WordPress Core Abilities API where available.
5. Integrate with the canonical WordPress MCP Adapter as an optional, feature-detected dependency; do not fork or vendor it.
6. Prefer outbound HTTPS pairing/event delivery; do not require inbound site ports.
7. Begin read-only. Draft operations only after durable approval-to-dispatch acceptance. Destructive, privileged and arbitrary code execution remain out of scope.
8. Use official WooCommerce REST/CRUD APIs and signed webhooks; require HPOS compatibility tests before commerce support.
9. Do not merge to protected main or deploy as part of this research decision.

## Consequences

- A PHP/WordPress-specific package and CI matrix are required.
- ODEI API contracts and tenant/site identity need to be defined before implementation.
- Plugin Directory compliance, external-service disclosure and explicit consent are release requirements.
- MCP is interoperability plumbing, not an authorization boundary.
- Existing NEXUS durable approval/recovery work is a hard prerequisite for any write-capable site tool.

## Rejected alternatives

- Build a generic MCP adapter: duplicates WordPress's canonical adapter and creates maintenance burden.
- Make WordPress the orchestration authority: duplicates ODEI and weakens tenant/security boundaries.
- Compete with Elementor/Jetpack/10Web on page-builder or generic content generation: insufficient differentiation.
- Enable arbitrary code generation/execution on connected sites: unacceptable security and Plugin Directory risk.
