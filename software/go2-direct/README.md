# Go2 Direct · SILEX edition

[Setup and use](../../Software.md) · [Import into Scriptable](Go2-Direct.scriptable) · [Single-file JavaScript](Go2-Direct.js)

This is a public derivative of the workshop's 1.3.1 iPhone app. A four-character serial selector replaces the single workshop robot. Only an unambiguous match from the signed-in account is accepted. It currently recognises the 16-character B42D format. This is experimental software. First verify it in view-only mode on a bare robot.

## Build

Use Node.js 22 or later and npm in this folder.

```sh
npm ci
npm test
npm run build
```

The build bundles the TypeScript controller and local HTML into the Scriptable shell. It writes both distribution files and an untracked air.html for preview. The HTML alone needs the Scriptable bridge. Tests use fictional paired devices and never drive a robot.

- **pilot.ts, selection.cjs and surface.html** implement the interface and device selection.
- **shell.js** owns Keychain storage, the restricted network bridge and local captures.
- **terrain.ts** draws the LiDAR view. **storage.ts** supplies in-memory browser storage.
- **upstream/** contains the imported subset of [Unitree UI at 870c21a](https://github.com/legion1581/unitree_ui/tree/870c21ac9e1c30d3aaff88987ecb02c64b702778) by Konstantin Severov, under its [MIT license](upstream/LICENSE).

Review the native request allowlist before modifying the app. Never commit a paired profile, account data, device QR, network credentials or captures. The app does not control the ElRobot arm. Changes to the pairing service or robot firmware can break this build.
