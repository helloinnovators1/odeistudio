# ODEI Studio desktop distribution

## Status

The Electron desktop distribution is in implementation review. The latest hosted-companion and packaging follow-up is draft [PR #641](https://github.com/helloinnovators1/odeistudio/pull/641); PR #159 is a superseded historical reference. There are currently no published GitHub Releases or public installer assets. Do not describe the app as released, signed, notarized, or production-ready until the corresponding CI and device acceptance checks pass.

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

The packaged renderer is loaded from the application's resources directory. The packaged app fails closed if that renderer is missing; it does not silently fall back to an unrelated product host. Use `ODEI_DESKTOP_URL=https://odeistudio.vercel.app/?window=ide` for the hosted ODEI Studio development target or `http://127.0.0.1:3002/?window=ide` for local Vite. Draft PR #641 corrects the legacy Zuri-host development fallback.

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
- [ ] Verify ODID callback, API CORS/origin policy and session behavior in the packaged desktop host; local renderer packaging alone does not prove authenticated NEXUS is production-ready.
- [ ] Configure and verify Windows code signing and Apple signing/notarization before public production distribution.
- [ ] Verify SHA-256 checksums against each downloaded installer.
- [ ] Complete install, upgrade, rollback and uninstall tests.
- [ ] Publish release notes and manually publish the reviewed GitHub draft.

## Latest packaging evidence — 2026-12-31

Last validated head `546ad244f353ee325d59c9a44a397fdca37a796b` passed API CI (8/8), Security Scanning (5/5), short-height E2E and Windows/Linux packaging; macOS packaging remained queued. Current #634-based head `34a4ccd018604fe004d2bc57c36106a6a4cbad1a` passes API CI 8/8 and Security Scanning 5/5; the short-height E2E matrix passes. Desktop packaging/security baseline is covered by #634's passing Desktop Release; PR #641 itself changes only web workspace behavior. The earlier complete Desktop Release run `52879741022` passed macOS x64/arm64 packaging; PR #641 itself does not change desktop packaging. The earlier complete Desktop Release run `52879741022` passed macOS x64/arm64 packaging; the current-base package matrix must rerun. Code signing/notarization remains disabled or unconfigured for PR builds; artifacts are temporary review outputs, not permanent Downloads assets. No GitHub Release is published. Exact hashes, artifact IDs and workflow evidence are maintained in the PR description.

## Known limitations

- No PWA manifest or Android APK is included in this increment.
- No automatic updater or delta-update channel is configured.
- No production signing credentials are assumed to exist.
- Windows 10 build 18362 physical-device acceptance has not been demonstrated.
- A self-contained local renderer does not itself provide offline AI inference, configured provider credentials, or a validated ODID authentication flow.
- Public GitHub release assets are visible only after a maintainer publishes the draft release.
