# ODEI Studio — Public Roadmap Overview

**Last editorial review:** 2026-12-18  
**Product stage:** Active development; production release is not approved.

This page is a visitor-friendly overview, not a substitute for the detailed [implementation roadmap](ROADMAP.md), [module catalog](MODULE_CATALOG.md), or [production readiness gates](PRODUCTION_READINESS.md). Status is evidence-based and can change as code, tests, and acceptance results change.

## What we are building

ODEI Studio is an African-built AI-native development operating system: a modular engineering workspace bringing together project work, repository context, AI-assisted workflows, integrations, and operational governance.

NEXUS is the developing agent experience inside ODEI Studio. It is being engineered toward a workflow that understands a task, plans work, requests appropriate approval, executes within defined boundaries, verifies results, and recovers safely.

## Roadmap themes

| Theme | Direction | Current public status |
|---|---|---|
| Studio workspace | Project navigation, editor, multi-tab engineering workspace, responsive experience | Foundational workspace exists; full editor/product parity remains in progress |
| NEXUS agent | Context, planning, approval, governed tools, verification, recovery | Planning and persistence foundations exist; end-to-end autonomous lifecycle remains incomplete |
| Secure identity | Authentication, tenant/project isolation, roles and permissions | Foundations exist; production issuer, membership and policy acceptance remain open |
| MAC and MAD | Provider/configuration control plane and operational visibility | Foundations and selected controls exist; broad provider and operational workflows remain in progress |
| Integrations | GitHub, databases, model providers, hosting and infrastructure | Selected foundations exist; provider-specific acceptance remains open |
| Desktop distribution | Windows, macOS and Linux packaging and release | Packaging/release work remains under review; no public installer release is claimed |
| Reliability and release | CI, security, monitoring, backup/restore, rollback and support | CI/security foundations exist; production acceptance remains NO-GO |

## How progress is reported

We use four evidence labels:
- **Demonstrated:** reproducible recording or screenshot with environment identified.
- **Implemented — validation pending:** code exists, but full integration or production acceptance is outstanding.
- **Integration/testing:** a component is being connected or verified.
- **Planned:** not yet implemented.

A merged pull request or passing CI run is evidence for a specific code revision, not proof that a whole product module is production-ready.

## Current release posture

The repository's detailed status records production as **NO-GO**. Remaining gates include production identity and tenancy acceptance, MongoDB topology and restore proof, credential rotation and managed secrets, hardened isolated workers, provider adapters, staging rollback/fault-injection drills, authenticated end-to-end/accessibility testing, physical device acceptance, monitoring/incident operations, and independent review/branch protection.

NEXUS write-capable tools must remain disabled until its approval-to-execution lifecycle passes security and restart/recovery tests. Do not interpret the roadmap as an offer of general access.

## Follow the build

- [GitHub repository](https://github.com/helloinnovators1/odeistudio)
- [Detailed implementation roadmap](ROADMAP.md)
- [Canonical module catalog](MODULE_CATALOG.md)
- [Production readiness](PRODUCTION_READINESS.md)
- [Official Telegram announcements](https://t.me/+AGkiCHi28Oc1Y2Vk)
- [Official Telegram discussion group](https://t.me/+UC63MIBSk9YwZjNk)

We publish meaningful changes with evidence, explain what remains incomplete, and use community feedback to help prioritise the next milestones.
