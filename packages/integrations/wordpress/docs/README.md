# ODEI Studio for WordPress

This package is the WordPress edge connector for ODEI Studio. It is intentionally separate from the FastAPI backend and React workspace.

## Initial scope

The first implementation is local-only and read-only:

- Administrator-only diagnostics screen.
- Administrator-protected REST endpoint: `GET /wp-json/odei/v1/site-summary`.
- Optional WordPress Abilities API registration when available (WordPress 6.9+).
- Optional local WooCommerce active/version/HPOS readiness detection, including multisite network activation.
- No external network requests, telemetry, credentials, remote pairing, content mutation, or arbitrary code execution.

## Local development

Copy `plugin/` into a WordPress test site's `wp-content/plugins/odei-studio/`, activate it, and inspect the ODEI Studio admin page. The REST endpoint should return HTTP 401/403 for unauthenticated or insufficiently privileged callers and HTTP 200 for an authenticated administrator.

The Abilities API is optional at runtime. The plugin must continue to operate on WordPress 6.5–6.8 without registering an Ability.

## Security invariants

1. Never expose the site summary publicly.
2. Require `manage_options` for the admin page, REST route and Ability callback.
3. Keep MCP exposure opt-in and private by default.
4. Do not execute arbitrary PHP, JavaScript, shell commands, plugin installs or theme code.
5. Do not transmit data until an owner explicitly pairs the site and reviews the data scope.
6. ODEI organization/project authorization must be independently enforced by the ODEI API; WordPress capabilities are not a substitute for ODEI tenant authorization.
7. Keep site content, comments, plugin metadata and webhook payloads untrusted when later supplied to NEXUS.

## Compatibility

- WordPress minimum: 6.5.
- WordPress Abilities API: available only on WordPress 6.9+.
- PHP minimum: 7.4.
- WooCommerce, Elementor, multisite management and MCP Adapter interoperability are optional adapters, not dependencies of the core connector. The current WooCommerce support only detects local readiness; remote commerce data access and mutations are not implemented.

## Packaging

The distributable plugin root is this package's `plugin/` directory. Do not package repository documentation, test fixtures, credentials or development tooling into the WordPress ZIP.
