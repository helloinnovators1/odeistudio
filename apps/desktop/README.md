# ODEI Studio Desktop Host

The desktop distribution bundles the ODEI Studio web renderer inside the Electron application. Once installed, the IDE shell opens locally and does not depend on the hosted ODEI Studio website to render its interface.

## Build a local desktop package

Prerequisites: Node.js 22, npm 10+, Git, and the platform's native build tools required by `node-pty`.

From the repository root:

```sh
cd apps/web
npm ci
VITE_DESKTOP_BUILD=true npm run build
cd ../desktop
npm install
npm run patch:node-gyp
npm run rebuild
npm run dist
```

Pull requests that change the desktop/web distribution or its release documentation run the cross-platform packaging matrix; CI artifacts are retained for 14 days for review. Draft PR #641 has previously produced Windows NSIS, Linux AppImage and macOS x64/arm64 DMG CI artifacts with SHA-256 checks. Last validated head `546ad244f353ee325d59c9a44a397fdca37a796b` passed API CI (8/8), Security Scanning (5/5), short-height E2E and Windows/Linux packaging; macOS packaging remained queued. Current head `34a4ccd018604fe004d2bc57c36106a6a4cbad1a` is now stacked on PR #634 and adds top-edge bounds assertions to the short-height matrix. Exact-head API CI and Security Scanning are queued/in progress after the base change; do not reuse the previous main-based checks as current-base acceptance. Signing/notarization remains disabled for PR builds, and CI artifacts are not public release assets. Any CI artifacts are temporary review artifacts and are not public release assets.

Artifacts are written to `apps/desktop/dist`. Windows produces an x64 NSIS installer, macOS produces separate x64 and arm64 DMGs, and Linux produces an x64 AppImage. The CI release workflow rebuilds the renderer, runs the desktop IPC regression tests, packages all three platforms, and generates a consolidated `SHA256SUMS.txt` file. Tag pushes and manual release runs create a **draft** GitHub Release; a maintainer must review and publish it.

The initial workflow disables automatic certificate discovery. It can use the following optional repository secrets for explicit signing: `WINDOWS_CSC_LINK`, `WINDOWS_CSC_KEY_PASSWORD`, `MACOS_CSC_LINK`, `MACOS_CSC_KEY_PASSWORD`, `APPLE_ID`, `APPLE_APP_SPECIFIC_PASSWORD`, `APPLE_TEAM_ID`, `APPLE_API_KEY_BASE64`, `APPLE_API_KEY_ID` and `APPLE_API_ISSUER`. Without valid certificates and Apple notarization credentials, packages remain unsigned/notarized status is not guaranteed. Do not distribute unsigned production installers as trusted releases. Configure and verify platform signing secrets before public production distribution.

## Run

```sh
cd apps/desktop
npm install
npm run rebuild
npm start
```

An unpackaged development run still loads `https://odeistudio.vercel.app/?window=ide` by default. Set `ODEI_DESKTOP_URL=http://127.0.0.1:3002/?window=ide` to use the local Vite development server.

## Native capabilities

- Native window controls, local folder selection and workspace explorer.
- Repository status, staged/unstaged diff, stage, unstage and commit.
- Up to four interactive PTY sessions rooted in the selected workspace.
- Isolated browser view restricted to HTTP(S).

## Downloads and releases

The in-app **Downloads** entry reads published release assets directly from the official GitHub Releases API. Draft releases are intentionally not shown. Until the first release is published, the download centre explains that no public installer is available and links to the official release page.

Release artifacts include Windows NSIS, macOS DMG and Linux AppImage packages plus SHA-256 checksums. Verify the checksum before installation. The current workflow does not yet produce a PWA, Android APK, automatic updater, or signed/notarized installer.

## Security boundaries

The renderer receives a narrow `contextBridge` API. Node integration is disabled, context isolation and Chromium sandboxing are enabled, and IPC accepts only the configured application route. In packaged builds the trusted renderer must be inside the bundled `resources/web` directory; unrelated local files and remote origins cannot invoke desktop IPC. Embedded browser pages have no preload and no Node integration.

Terminal commands execute with the current desktop user's permissions. Only use this local desktop app with workspaces and commands you trust. The terminal is not exposed through the public ODEI web deployment. Git commits use the user's configured Git identity and normal Git hooks.
