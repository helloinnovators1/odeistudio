# ODEI Studio typography system

## Global requirement

Every ODEI Studio interface must use Google Fonts through the shared typography system. This includes the Studio shell, IDE, NEXUS, Projects, Repositories, Workspace Companion, MAC, MAD, ODID, model/provider/training surfaces, desktop-rendered web UI, onboarding, settings, dialogs, forms, tables, notifications and reports.

## Approved font families

- **Inter** is the default interface family for navigation, body text, headings, controls, labels and status content.
- **JetBrains Mono** is the code/data family for editor-like content, terminal output, diffs, code blocks, hashes and other fixed-width technical values.

## Implementation contract

- Load both families once from Google Fonts in the shared web document head.
- Preconnect to `fonts.googleapis.com` and `fonts.gstatic.com`; use `display=swap` to avoid invisible text while fonts load.
- Define shared CSS custom properties `--odei-font-sans` and `--odei-font-mono` in the global stylesheet. Components must consume these tokens instead of defining unrelated font stacks.
- Retain system fallbacks so the interface remains legible when Google Fonts cannot be reached. Do not make application startup depend on the font service.
- Avoid duplicate per-module font downloads and inconsistent overrides. Native desktop surfaces that do not render the shared web app must follow the same family mapping when their typography is next changed.
- Use semantic typography roles; do not force JetBrains Mono onto ordinary prose or Inter onto code/terminal content.

## Current implementation scope

The shared Vite web entry point loads Inter and JetBrains Mono, and the global CSS exposes the two typography tokens. This covers all web-rendered modules that inherit the global document and stylesheet, including the Electron-hosted web interface. Separate native surfaces and any independently hosted frontends must be audited before claiming universal coverage.

## Acceptance checklist

- [ ] Verify Google Fonts requests and font loading in browser tests.
- [ ] Verify the UI remains readable with Google Fonts blocked/offline.
- [ ] Audit all CSS and inline styles for hard-coded competing font families.
- [ ] Verify code, terminal and diff surfaces use the mono token.
- [ ] Verify responsive, accessibility and desktop packaging workflows.
- [ ] Confirm independently hosted ecosystem apps adopt the shared family mapping.
