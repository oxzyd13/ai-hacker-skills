---
name: mobile-reversing
description: "APK/IPA analysis: static unpacking, API endpoint extraction, tampering."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [android, apk, reverse-engineering, frida]
    related_skills: [api-hacking, ctf-playbook]
---

# Mobile Reversing Skill

## When to Use
- Analyzing an APK/IPA from a bug bounty program or CTF app: find hidden endpoints, hardcoded secrets, client-side checks to bypass.

## Android (APK) — procedure
1. **Unpack**: `apktool d app.apk -o out/` (resources + smali) and `unzip` for raw assets/libs. Note `AndroidManifest.xml`: exported components, `debuggable`, `allowBackup`, custom permissions. *Done = manifest summary with exported activity list.*
2. **Strings/secrets sweep**: grep the whole tree + `assets/` + `res/values/strings.xml` for `http(s)://`, `/api/`, `firebase`, `AKIA`, `AIza` (Google keys), `secret`, `token`, JWT shapes (`eyJ`). Firebase misconfig check: `curl https://<project>.firebaseio.com/.json` if a Realtime DB URL appears. *Done = endpoint + secret candidate list.*
3. **Decompile to Java**: `jadx -d jadx-out app.apk`; read the network layer first (Retrofit/OkHttp interfaces = endpoint map), then auth/token logic, then certificate-pinning and root-detection implementations. *Done = annotated notes on where each check lives (class.method).*
4. **Bypass client-side checks (for dynamic testing)**: 
   - Root detection: patch smali (`const/4 vX, 0x0` over the check's result) and rebuild with `apktool b`, or hook with Frida (`Java.use` on the check method, return false).
   - Cert pinning: Frida universal-pin-bypass script against okhttp/TrustManager before proxying traffic.
   - Debugger/backup flags: flip in manifest at unpack stage.
5. **Dynamic**: run app in emulator, proxy through Burp/mitmproxy, exercise every screen and log the API traffic — this traffic becomes input for the `api-hacking` skill. Frida scripts to trace: `frida-trace -U -j '*!*secret*' <package>`.
6. *Done per step = artifact produced (rebuilt APK installs, proxy shows decoded HTTPS traffic).*

## iOS (IPA)
- `class-dump-z` / Hopper on the decrypted binary (need a decrypted dump from the device first). Info.plist for ATS exceptions (arbitrary loads allowed = proxyable). Weak pinning and hardcoded keys same sweep as Android.

## Verification (MANDATORY)
1. Every claimed "hidden endpoint" must be hit with a real request from `api-hacking` playbooks and respond — a string in the binary that 404s forever is not a finding.
2. A claimed bypass (root/pinning) is confirmed only when the app's protected behavior actually runs (screenshot/emulator log).
3. Secrets: verify the key is live against its own API (one test call only, e.g. Google API key via a harmless Maps geocode request) before reporting; dead keys = rejected.
4. Tag `CONFIRMED` / `REJECTED` as usual; quote the evidence line/class.method for each.

## Pitfalls
- Obfuscated apps (R8/ProGuard): endpoint strings survive; class names won't — anchor notes on string constants, not class names.
- Flutter apps: Dart code compiles to native lib (`libapp.so`), not jadx-able — grep the snapshot for strings and hook at the network/socket layer instead.
- Frida vs emulator mismatch (x86 vs arm) breaks native hooks — use an arm64 emulator image or a physical device.

## Handoff
- Extracted endpoints/secrets → `api-hacking` on the backend.
- Bypassed checks (root/pinning) → proxy traffic into `burp-automation` workflow.
- Secrets found → `cloud-sec` if they are cloud keys.
