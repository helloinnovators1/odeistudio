# NEXUS agent guide

## Purpose

NEXUS is ODEI Studio's AI-assisted software engineering agent experience. It is designed to support task understanding, planning, governed execution, verification, bounded repair, and recovery.

## Recommended interaction lifecycle

1. **Understand:** describe the goal, constraints, repository, and acceptance criteria.
2. **Plan:** ask for a dependency-aware plan and identify files, tests, and risks.
3. **Review:** correct assumptions and approve only the intended scope.
4. **Authorize:** use only capabilities enabled by the deployed system's permission model.
5. **Execute:** allow bounded work within the authorized scope.
6. **Verify:** run relevant tests and inspect actual outputs.
7. **Review evidence:** inspect diffs, logs, and results before accepting changes.
8. **Recover:** if interrupted, resume only through a supported, authenticated recovery path.

## Modes and autonomy

The interface may expose Ask, Plan, Agent, or Debug-style modes depending on release. A mode label is not a security boundary by itself. Backend authorization and tool enforcement must decide what an agent can do.

## Safety guidance

- Begin with read-only investigation for unfamiliar tasks.
- State repository and branch explicitly.
- Define acceptance criteria and excluded files.
- Never share production secrets in a prompt.
- Require human review for high-impact changes.
- Do not enable write-capable tools where approval consumption, tenant binding, restart-safe recovery, and audit evidence have not passed security tests.
- Do not assume an agent's summary proves tests passed; inspect the test result.

## Limitations

Model output can be incomplete or incorrect. Provider capabilities, context limits, latency, tool availability, and local hardware vary. Review generated code as you would review a human contribution.

## Reporting a problem

Include the ODEI version or commit, operating environment, reproduction steps, expected behavior, actual behavior, and redacted logs. Remove secrets and personal data.
