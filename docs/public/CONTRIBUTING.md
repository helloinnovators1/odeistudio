# Contributing

## Principles

Contributions should improve correctness, security, accessibility, maintainability, and developer experience while preserving ODEI's product identity and architecture.

## Before changing code

- Read the relevant module documentation and current implementation.
- Search for existing abstractions before introducing dependencies.
- Preserve tenant isolation, approval controls, audit architecture, and existing persistence patterns.
- Do not introduce a competing orchestration framework without an explicit architecture decision.
- Define acceptance criteria and tests.

## Workflow

1. Create a feature branch.
2. Make focused changes.
3. Add or update tests.
4. Run relevant test suites and static checks.
5. Review the complete diff for secrets, generated artifacts, and unrelated changes.
6. Open a pull request with scope, rationale, risks, and validation evidence.
7. Address review feedback and keep the branch current.

## Security-sensitive changes

Changes involving authentication, authorization, tenant isolation, secrets, tool execution, approvals, recovery, database migrations, or production deployment require additional review and evidence. Never bypass branch protection or disable required checks to merge.

## Documentation contributions

- Label public and internal content correctly.
- Do not put restricted details in this public repository.
- Use explicit maturity labels and link claims to tests or code where practical.
- Update navigation and generated outputs through the documented generator.
- Keep examples free of real secrets and personal data.
