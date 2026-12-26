=== ODEI Studio ===
Contributors: odeistudio
Tags: odei, ai, site-health, integration
Requires at least: 6.5
Tested up to: 6.9
Requires PHP: 7.4
Stable tag: 0.1.0
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

A privacy-conscious, read-only foundation for connecting WordPress sites to the ODEI Studio ecosystem.

== Description ==

ODEI Studio for WordPress begins with local site diagnostics and an administrator-authorized REST endpoint. This initial development release does not connect to an external service, transmit site data, modify content, expose public tools, or execute code.

The ODEI Studio admin page displays a bounded technical summary: site name, WordPress version, PHP version, multisite status, and active plugin count.

The REST endpoint is available at /wp-json/odei/v1/site-summary and requires an authenticated user with the manage_options capability.

On WordPress 6.9 and later, the plugin also registers a read-only WordPress Ability. It is not marked public for MCP discovery.

== Privacy ==

This version makes no outbound network requests and sends no telemetry. It does not collect or store personal data, credentials, content, or customer records.

== Installation ==

1. Upload the odei-studio plugin directory to /wp-content/plugins/.
2. Activate ODEI Studio from the Plugins screen.
3. Open ODEI Studio in the WordPress administration menu.
4. Review the local diagnostics and REST endpoint information.

== Frequently Asked Questions ==

= Does this connect to ODEI Cloud? =
Not yet. External pairing and data transfer are deliberately absent from this foundation release.

= Can NEXUS publish or edit my website? =
No. This release is read-only and has no content mutation or arbitrary code execution functionality.

= Is MCP enabled? =
No public MCP exposure is enabled. The plugin registers a private-by-default read-only Ability when the WordPress Abilities API is available.

== Changelog ==

= 0.1.0 =
* Initial read-only connector foundation.
* Administrator-protected site summary REST endpoint.
* Optional WordPress Abilities API registration.
* No outbound requests, telemetry, credentials, or write operations.
