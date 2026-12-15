---
name: browser-extension-hacking
description: Browser extensions: content script abuse, storage, XSS
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
tags: [browser, extensions, chrome, xss, content-script, csp, manifest-v3]
related_skills: [mobile-reversing, xss-deepdive, osint-deepdive]
---

# Browser Extension Hacking

Audit installed or distributed browser extensions (Chrome/Chromium primary, Edge/Brave same engine, Firefox close enough) for over-broad permissions, DOM abuse via content scripts, insecure message passing, and extension-side XSS.

## When to Use

- Bug bounty programs covering a vendor's browser extension.
- Reviewing an extension before install (store listing only gives you a zip URL).
- Post-exploitation: inspecting extensions found on a target machine for data exfil capability.
- Assessing MV2 vs MV3 migration gaps (legacy MV2 builds still shipped in enterprise).

## Procedure

### 1. Unpack the CRX

CRX3 (Chrome) or plain zip (Firefox xpi).

```bash
# From the store: strip headers manually (CRX3 header = 4B magic + version + header len) or use a tool
python3 - <<'EOF'
data=open('ext.crx','rb').read()
assert data[:4]==b'Cr24'
hlen=int.from_bytes(data[8:12],'little')
import zipfile,io
open('ext.zip','wb').write(data[12+hlen:])
EOF
mkdir src && cd src && unzip ../ext.zip
```

- `*Check:*` the unpacked tree contains `manifest.json`, `background.js`/service worker, content scripts, `_locales`, `popup.html`. Missing files = obfuscated or partially remote-loaded.
- Extension ID only? Pull: `https://clients2.google.com/service/update2/crx?response=redirect&prodversion=120.0&acceptformat=crx2,crx3&x=id%3D<ID>%26uc`.

### 2. Analyze minified bundles

Grep for sinks and endpoints instead of reading bundles linearly:

```bash
grep -oE "https?://[a-zA-Z0-9./_-]+" src -r | sort -u     # exfil endpoints
grep -rn "innerHTML\|outerHTML\|document.write\|eval\|Function(" src
grep -rn "chrome\.\(storage\|runtime\.sendMessage\|tabs\.sendMessage\|cookies\)" src
grep -n "sourcemap" src/*.js   # shipped .map files give you original source
```

- Shipped `.map` files: extract `sourcesContent` — unminified original source beats any grep.
- `*Check:*` you can name every remote endpoint and what triggers each call.

### 3. Manifest review — the whole attack surface in 200 lines

Read `manifest.json` and answer each question:

- **permissions**: `tabs` (all URLs/titles), `<all_urls>`/broad host patterns (fetch anywhere, read any DOM), `cookies`, `webRequest`, `nativeMessaging`, `clipboardRead`, `downloads`. Broad host grants are the #1 finding.
- **content_scripts.matches**: `<all_urls>` = code runs in every page incl. banking/email. Check `run_at`, `all_frames`.
- **externally_connectable**: any `matches` entry lets that site call `chrome.runtime.sendMessage(EXT_ID, ...)`. Wildcards = arbitrary sites drive the extension.
- **web_accessible_resources**: files any website can iframe/fetch — reach `chrome-extension://<id>/` pages from a malicious page.
- **update_url**: store builds point at Google. Self-hosted/dev update_url = update hijack: silently pulls whatever that server serves.
- `*Check:*` every permission maps to a UI feature. Unjustified `tabs` + `<all_urls>` + remote endpoint = exfil path at manifest level.

### 4. Content script DOM abuse and data exfil

Content scripts share page DOM with full privileges. Trace:

- What does the content script read from every page (forms, inputs, URL, text) and where does it send it (`fetch`/`XHR`/`chrome.runtime.sendMessage` → background → external endpoint)?
- Background worker forwarding page data to a remote host = clean exfil chain: page → content script → background → endpoint.
- `*Check:*` canary reproduce: serve `http://127.0.0.1:8000/canary.html` with a distinctive string, load unpacked (`chrome://extensions` → Developer mode → Load unpacked), visit the canary, watch the service worker console Network tab for the canary leaving the machine.

### 5. Message passing and extension XSS

- **onMessage sender checks**: does the handler validate `sender.id`/`sender.url`/`sender.tab`? If not, any content script in any page triggers privileged actions. For `onMessageExternal`, is the action safe for *any* caller extension?
- **Extension page XSS**: popup/options using `innerHTML` with message-driven data (`out.innerHTML = msg.body`). Trigger from a page the extension reads (tab title, notification, API response). At origin `chrome-extension://<id>` you get every granted `chrome.*` API — cookies, storage, all tabs.
- **chrome.storage secrets**: `chrome.storage.local.get(null, d => console.log(d))` dumps tokens/session blobs — also plaintext on disk at `~/.config/google-chrome/Default/Local Extension Settings/<id>/` (LevelDB; `strings` it).
- `*Check:*` XSS confirmed via `alert(chrome.runtime.id)` (proves extension origin), then name one sensitive API it enables.

### 6. MV2 vs MV3 deltas

- MV2: background page with full DOM, `eval` allowed, inline injection free. Deprecated but common in enterprise force-installs.
- MV3: service worker (no DOM, dies idle), `eval`/`new Function` and remote code banned, CSP locked. Remaining surface: `scripting.executeScript({code: ...})` fed from messages/storage (eval-equivalent), broad host perms, `web_accessible_resources` gaps.

## Pitfalls

- CRX3 header lengths differ (Edge add-ons) — parse the header-length field, not a fixed offset.
- No `externally_connectable` ≠ no external messaging: also grep for `onMessageExternal` and `onConnectExternal`.
- MV3 service workers die after ~30s idle; global state resets — bugs may only reproduce on a cold worker.
- Firefox: `browser.*` APIs and manifest keys differ from Chrome — don't port conclusions blindly.
- Verify the pulled CRX version string matches the store listing — stores update listings.

## Verification (MANDATORY)

1. **Fresh reproduce**: clean Chrome profile + only the extension loaded unpacked; replay the full chain end-to-end (canary page → exfil or XSS).
2. **Negative control**: repeat with a benign extension (uBlock Origin) — must NOT show the same behavior; rules out harness artifacts.
3. **60s artifact check**: within 60s, capture durable evidence — screenshot of the exfil request with canary string in body, or `alert` showing `chrome.runtime.id`, plus HAR/Burp capture.
4. Verdict: **CONFIRMED** (evidence present, negative control clean) or **REJECTED**; on REJECTED delete all canary artifacts, unpacked copies, and captures.

## Handoff

- **xss-deepdive**: popup/options DOM-XSS chains and CSP bypass on extension origins.
- **osint-deepdive**: mapping extension IDs, store history, developer identities, and update_url infrastructure.
- **bug-bounty-reporting**: scope check (many programs exclude extensions — verify before reporting), PoC packaging, severity rationale.
