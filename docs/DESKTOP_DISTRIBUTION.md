# ODEI Studio desktop distribution

## Status

The Electron desktop distribution is in implementation review. The packaging workflow and in-app Downloads centre are tracked in [PR #159](https://github.com/helloinnovators1/odeistudio/pull/159). There are currently no published GitHub Releases or public installer assets. Do not describe the app as released, signed, notarized, or production-ready until the corresponding CI and device acceptance checks pass.

## Package matrix

| Platform | Artifact | Architecture | Status |
|---|---|---|---|
| Windows | NSIS installer | x64 | Configured; CI/device acceptance pending |
| macOS | DMG | x64 and arm64 | Configured; CI/device acceptance pending |
| Linux | AppImage | x64 | Configured; CI/device acceptance pending |
| Web | In-app Downloads centre | Browser / desktop renderer | Implemented; reads published GitHub Releases |
| PWA / Android | Not configured | — | Not included in this release increment |

## Build and verification

The Desktop Release workflow:

1. Builds the Vite renderer with relative asset URLs for the packaged application.
2. Installs desktop dependencies without running lifecycle scripts.
3. Runs desktop IPC security regression tests.
4. Rebuilds node-pty for the target Electron runtime.
5. Packages the platform installer.
6. Verifies that the packaged app contains the local renderer.
7. Generates SHA-256 checksums and uploads the platform artifacts.
8. Consolidates checksums and creates a draft GitHub Release for tag or manual release events.

The packaged renderer is loaded from the application's resources directory. The packaged app fails closed if that renderer is missing; it does not silently fall back to the hosted Zuri OS page. The unpackaged development host continues to load the hosted ODEI route by default, or the explicit ODEI_DESKTOP_URL development override.

## Bundled local companion

Windows, macOS and Linux desktop builds bundle the Python local-workspace companion as a platform-native executable. Electron launches it only after the user explicitly selects a workspace, passing the canonical selected root; the companion does not open a second folder picker. The main process owns the one-time pairing exchange and bearer session. Renderer code receives only restricted IPC methods and bounded workspace results.

The companion process is stopped when the desktop window/application closes and restarted when the macOS window is reopened. Session renewal is performed in the main process. Workspace reads are proxied through the companion's retained native directory handle when the process is available.

### Read-only and approved-write configuration

The desktop companion is read-only by default. Native patch application becomes eligible only when both of these desktop process environment variables are configured:

- \`ODEI_PATCH_APPROVAL_ISSUER\`: exact HTTPS issuer origin used by the API signer.
- \`ODEI_PATCH_APPROVAL_PUBLIC_KEYS\`: JSON object mapping Ed25519 key IDs to base64-encoded public keys.

If either value is absent, the desktop does not pass \`--allow-patch-apply\`; if the pair is invalid, the companion fails closed. The desktop process receives public verification material only. Never put \`PATCH_APPROVAL_PRIVATE_KEY_B64\` or any signing private key on a desktop device.

The API signing service must independently configure \`PATCH_APPROVAL_ISSUER\`, \`PATCH_APPROVAL_KEY_ID\` and \`PATCH_APPROVAL_PRIVATE_KEY_B64\`. The issuer and key ID must match the desktop-pinned public key. A mismatch or missing configuration prevents capability issuance or verification.

Every native apply still requires:
1. An approved proposal and project-owner authorization.
2. An explicit apply confirmation in NEXUS.
3. A fresh one-time challenge bound to the paired session and exact workspace.
4. A short-lived Ed25519 capability binding the organization, project, workspace, proposal version and complete file payload.
5. Companion-side signature, replay, path, payload and base-hash validation.
6. Durable transaction journaling, before-images, hash-guarded rollback and restart recovery.

Browser-selected folders remain read-only. The desktop companion's write eligibility does not grant browser pages filesystem write access or arbitrary whole-disk access.

## Release process

- Push a version tag matching v* to run the cross-platform packaging workflow, or manually dispatch the workflow with a release tag.
- Review all platform build jobs and the consolidated SHA-256 manifest.
- Download and install each platform artifact on a real target device.
- Review release notes, known limitations, signing/notarization state, and checksum verification.
- Publish the GitHub Release only after the acceptance checklist below is complete.

The workflow intentionally creates draft releases. It does not publish a public release automatically.

## Signing secrets

The workflow supports optional explicit signing credentials:

- WINDOWS_CSC_LINK and WINDOWS_CSC_KEY_PASSWORD
- MACOS_CSC_LINK and MACOS_CSC_KEY_PASSWORD
- APPLE_ID, APPLE_APP_SPECIFIC_PASSWORD and APPLE_TEAM_ID
- APPLE_API_KEY_BASE64, APPLE_API_KEY_ID and APPLE_API_ISSUER

APPLE_API_KEY_BASE64 must contain the base64-encoded contents of the Apple App Store Connect API .p8 key. The workflow writes it to the runner's temporary directory and exposes only its path to electron-builder. Certificate secrets should be stored in GitHub Actions secrets, never in the repository.

Without valid platform credentials, Windows and macOS packages may be unsigned and macOS notarization is not guaranteed. Do not claim a package is signed or notarized unless the build output and operating-system verification confirm it.

## In-app Downloads centre

Studio Home and the IDE workspace expose Downloads. The dialog queries the public GitHub Releases API and only displays release assets whose URLs belong to the official helloinnovators1/odeistudio release-download path. Draft releases are not shown by the public API. Until the first release is published, the dialog reports that there are no public installer assets and links to the official Releases page.

The download centre is a public release browser inside Studio; it is not an authenticated private distribution portal. Do not place confidential builds or private assets in public GitHub Releases.

## Acceptance checklist

- [ ] Cross-platform desktop packaging passes on Windows, macOS and Linux.
- [ ] The package verification step confirms the bundled renderer is present.
- [ ] Desktop IPC security tests pass.
- [ ] Web build and download metadata tests pass.
- [ ] Security audits, secret scanning and CodeQL pass.
- [ ] Install and launch on a clean Windows 10 build 18362 target device.
- [ ] Install and launch on supported macOS Intel and Apple Silicon devices.
- [ ] Install and launch on a supported Linux x64 distribution.
- [ ] Verify local folder selection, Git, PTY, browser isolation, native window controls and app shutdown.
- [ ] Verify companion packaging, exact Electron-selected workspace binding, process start/stop/restart, one-time pairing, session renewal and revocation.
- [ ] Verify read-only fail-closed behavior without signing configuration and approval-gated native writes with matching server signer/pinned public keys.
- [ ] Exercise stale-file conflicts, duplicate/replayed capabilities and receipts, interrupted transactions, rollback and restart recovery on real Windows/macOS/Linux devices.
- [ ] Verify ODID callback, API CORS/origin policy and session behavior in the packaged desktop host; local renderer packaging alone does not prove authenticated NEXUS is production-ready.
- [ ] Configure and verify Windows code signing and Apple signing/notarization before public production distribution.
- [ ] Verify SHA-256 checksums against each downloaded installer.
- [ ] Complete install, upgrade, rollback and uninstall tests.
- [ ] Publish release notes and manually publish the reviewed GitHub draft.

## Known limitations

- No PWA manifest or Android APK is included in this increment.
- No automatic updater or delta-update channel is configured.
- No production signing credentials are assumed to exist.
- Windows 10 build 18362 physical-device acceptance has not been demonstrated.
- A self-contained local renderer does not itself provide offline AI inference, configured provider credentials, or a validated ODID authentication flow.
- Public GitHub release assets are visible only after a maintainer publishes the draft release.
