---
name: electron-app-hacking
description: Electron apps: nodeIntegration, preload injection, asar.
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [electron, asar, preload, ipc, contextbridge, webview, rce, desktop]
    related_skills: [mobile-reversing, dependency-supply-chain, bug-bounty-reporting]
---

# Electron App Hacking

Targets Electron desktop apps: the renderer↔main boundary (nodeIntegration, contextIsolation, preload, IPC, contextBridge) — one renderer gadget usually reaches desktop RCE via IPC. Covers asar, update hijack, version CVEs.

## When to Use

- Target ships as an Electron app (`.app`/`.exe`/AppImage) — look for `app.asar` or `resources/`.
- App renders remote content or ingests untrusted files/links; you have an XSS in rendered content and need escalation to host compromise.

## Procedure

1. **Unpack and inventory the app bundle.** Find `app.asar` under `resources/` (macOS: `<App>.app/Contents/Resources/`; Windows/Linux: `<install>/resources/`). Extract: `npx @electron/asar extract app.asar app_unpacked/`. Check also `app.asar.unpacked` (native modules) and a plain `app/` dir (asar bypassed — edit directly). Pretty-print bundled main JS (`npx js-beautify`, or sourcemaps); map per-window `webPreferences`, all `ipcMain.handle/on` channels, and the `exposeInMainWorld` surface.
   *Check: extraction yields real JS; notes table of every window → config flags + every IPC channel name.*

2. **Classify each window's config against the boundary.** Dangerous shapes, in exploitability order:
   - `nodeIntegration: true` + remote/untrusted content → renderer JS is Node: `require('child_process')` RCE directly.
   - `contextIsolation: false` + preload → prototype pollution can hijack preload-exposed globals into main.
   - `contextIsolation: true` but fat `contextBridge` → audit each bridged method as a *capability*: file paths, URLs, shell commands, or arbitrary objects into `ipcRenderer.invoke` are the usual RCE.
   - `sandbox: false` multiplies all of the above; `webSecurity: false` → file:// reads + cross-origin fetches (XSS → local file exfil).
   *Check: exact file/line per risky config plus a reachable content-injection point (URL param, file import, webview navigation).*

3. **Abuse the IPC surface from a compromised renderer.** With renderer JS (XSS or config above), enumerate handlers (`Object.keys(require('electron').ipcRenderer)`; with isolation, bridged APIs only) and drive:
   - `ipcRenderer.send/invoke('<channel>', ...)` against every step-1 channel — `open-file`, `run-cmd`, `read-config` handlers often accept arbitrary args.
   - `executeJavaScript`-style handlers; `shell.openExternal` with crafted URIs (Windows: `file://\\attacker`, `search-ms:`); handlers writing attacker-controlled paths (zip-slip → persistence).
   - `nodeIntegrationInWorker: true` → Workers get Node too; run payload from a Worker to bypass main-thread hooks.
   *Check: one channel invocation produces a host-verifiable main-process side effect (file created, process spawned, outbound connection).*

4. **Audit webview and navigation policy.** Grep for `<webview` and `webContents` listeners:
   - webview with `nodeintegration`, `nodeintegrationinsubframe`, or `webpreferences="webSecurity=0"` on an influenceable `src` = full Node in a frame.
   - Missing `will-navigate`/`setWindowOpenHandler` guards: navigation to `file://` (local file read) or attacker `http` page. Find any input reaching `loadURL`, `webview.src`, or `window.open`.
   - `allowpopups` on webviews: popups inherit dangerous prefs.
   *Check: a crafted input forces navigation to attacker-chosen origin or `file://` (screenshot + log/pcap).*

5. **Review update and integrity mechanisms.** Find `electron-updater`/`autoUpdater` config:
   - `setFeedURL` to plain `http://`, attacker-registerable domain, or feed URL from writable config/localStorage → feed hijack if signatures unverified (Windows Squirrel: no default check; check `verifyUpdateCodeSignature` overrides).
   - User-writable update staging dir (`%LOCALAPPDATA%\<app>-updater`) → swap the staged binary.
   - Read fuses (`npx @electron/fuses read` on the shipped binary): `runAsNode`, `enableNodeCliInspectArguments`, `onlyLoadAppFromAsar` enabled are persistence/injection vectors even in hardened apps.
   *Check: feed URL attacker-influenceable or signature verification absent; fuses output saved.*

6. **Map Electron version CVEs.** Get the exact version (`<binary> --version`, `process.versions`, or `version` file) and diff against the Electron CVE list (notable: `<17` CVE-2022-29257 webview, `<15` default nodeIntegration inheritance, `9.x` CVE-2019-19730 contextIsolation bypass, recurring `webContents.send` sanitization bugs). Cross-reference Chromium against public renderer-escape exploits when 2+ majors behind stable; prioritize CVEs matching the step-2 config class.
   *Check: version→CVE table matched to reachable attack surface, or explicit "up-to-date" with version string captured.*

## Pitfalls

- `contextIsolation: true` does NOT protect against a fat contextBridge — the bridge is a permanent capability hole; audit the bridge, not just the flags.
- Minified bundles hide `webPreferences`; grep `webPreferences`, `nodeIntegration`, `contextIsolation`, `sandbox`, `webSecurity` across all files incl. sourcemaps — windows may be created dynamically with user-controlled URLs.
- asar extraction can fail on patched archives; fall back to manual header offsets or `app.asar.unpacked`.
- Preload wrappers may validate args but `ipcMain` handlers may not — call channels directly from the renderer console.
- Fuses differ between dev and shipped binaries; read them from the installed binary.
- Feed hijack fails silently if a pubkey is pinned in `app-update.yml` — check before claiming.

## Verification (MANDATORY)

1. **Fresh reproduce:** re-run the winning chain from a clean process: relaunch the app, deliver the payload fresh (new XSS / IPC invocation), capture raw payload + host effect (spawned process, written file, network callback) verbatim.
2. **Negative control:** run a benign variant (log-only payload, or IPC call with invalid args) — must NOT produce the host effect. If it also triggers, investigate before claiming.
3. **Artifact check (60s):** evidence files exist non-empty: extracted `app_unpacked/` tree, config table, payload script, host-effect capture, version→CVE table.
4. **Verdict:** CONFIRMED only if all three pass; otherwise REJECTED and delete rejected payload/capture files before handoff.

## Handoff

- **mobile-reversing** — same packaged-app unpacking mindset (asar ≈ APK resources).
- **dependency-supply-chain** — Electron apps are npm trees; pivot for vulnerable transitive deps or malicious postinstall.
- **bug-bounty-reporting** — write the impact narrative (host compromise from a web XSS) to vendor-triage standard.
