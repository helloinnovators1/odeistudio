# ODEI Studio Desktop Host

The desktop distribution bundles the ODEI Studio web renderer inside the Electron application. Once installed, the IDE shell opens locally and does not depend on the hosted Zuri OS route to render its interface.

## Build a local desktop package

Prerequisites: Node.js 22, npm 10+, Git, and the platform's native build tools required by `node-pty`.

From the repository root:

```sh
cd apps/web
npm ci
VITE_DESKTOP_BUILD=true npm run build
cd ../desktop
npm install
npm run rebuild
npm run dist
```

Artifacts are written to `apps/desktop/dist`. Windows produces an NSIS installer, macOS produces a DMG for Intel and Apple Silicon, and Linux produces an x64 AppImage.

## Run

```sh
cd apps/desktop
npm install
npm run rebuild
npm start
```

An unpackaged development run still loads `https://zurios.vercel.app/odeistudio?window=ide` by default. Set `ODEI_DESKTOP_URL=http://127.0.0.1:3002/?window=ide` to use the local Vite development server.

## Native capabilities

- Native window controls, local folder selection and workspace explorer.
- Repository status, staged/unstaged diff, stage, unstage and commit.
- Up to four interactive PTY sessions rooted in the selected workspace.
- Isolated browser view restricted to HTTP(S).

## Security boundaries

The renderer receives a narrow `contextBridge` API. Node integration is disabled, context isolation and Chromium sandboxing are enabled, and IPC accepts only the configured application route. In packaged builds the trusted renderer must be inside the bundled `resources/web` directory; unrelated local files and remote origins cannot invoke desktop IPC. Embedded browser pages have no preload and no Node integration.

Terminal commands execute with the current desktop user's permissions. Only use this local desktop app with workspaces and commands you trust. The terminal is not exposed through the public ODEI web deployment. Git commits use the user's configured Git identity and normal Git hooks.
