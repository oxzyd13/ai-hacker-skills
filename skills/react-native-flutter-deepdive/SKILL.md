---
name: react-native-flutter-deepdive
description: "RN/Flutter: Hermes/JSC bundle, snapshots, API extraction"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [react-native, flutter, hermes, mobile-security]
    related_skills: [mobile-reversing, mobile-app-api, api-hacking]
---

# React Native / Flutter Deep Dive

## When to Use
- APK/IPA is a React Native app (`assets/index.android.bundle`, `Payload/*.app` JS bundle) — JS logic, endpoints, secrets live in one bundle file.
- APK contains `libapp.so` + `libflutter.so` — Flutter app; Dart AOT snapshot needs snapshot-specific tooling, not standard string grep.
- Standard mobile-reversing string extraction returned nothing useful: the logic is not native Java/Kotlin/ObjC.

## Procedure

### 1. Confirm framework and pull the artifact
1. Unzip APK: `unzip app.apk -d app_out`. Presence of `assets/index.android.bundle` (RN) or `lib/*/libapp.so` (Flutter) decides the track.
2. RN: copy `index.android.bundle`. iOS: `Payload/App.app/main.jsbundle`.
3. *Check: file exists and is non-empty; `file` it (plain text/JS vs Hermes bytecode starting with magic `0x1F 0x1B` or "Hermes").*

### 2. RN bundle decompilation
1. If Hermes bytecode: `hbctool dump` or `hbc-decompiler` (needs matching `hermes` version — check `libhermes.so` version in the APK; wrong version fails to parse). Fallback: `hermes-dec` (works on more versions, produces pseudo-JS).
2. If plain JS: `js-beautify index.android.bundle > bundle.js`. Minified Metro output keeps function names of your own modules; obfuscators may not.
3. JSC (older iOS): extract strings via `strings` on the bundle, or run `jsc`/`ios-decrypt`-style extraction; HBC-to-JSC fallback is rarely needed on modern apps.
4. *Check: output contains readable JS (look for `fetch(`, `axios`, `AsyncStorage`).*

### 3. RN API/secret extraction
1. Grep the beautified bundle for endpoints and keys:
   `grep -Eo 'https?://[a-zA-Z0-9./_-]+' bundle.js | sort -u > endpoints.txt`
   `grep -Ein '(api[_-]?key|secret|token|bearer|firebase|aws|sentry|bugsnag)' bundle.js`
2. Also grep base64-looking literals and `API_URL`/`BASE_URL` consts; check Firebase config blocks (apiKey, projectId) and hardcoded third-party SDK keys.
3. AsyncStorage data (rooted device/emulator): `adb pull /data/data/<pkg>/files/` and inspect `RKStorage` SQLite (`/data/data/<pkg>/files/ReactNativeStore` or via `android-async-storage` naming) — tokens/sessions are frequently stored plaintext in `catalyst_v1` tables.
4. Metro dev server exposure: if release build left `adb reverse tcp:8081 tcp:8081` and `ReactServerHost` enabled, `curl http://localhost:8081/index.bundle?platform=android&dev=true` returns full source with dev flags. *Check = HTTP 200 JS payload from a release-signed app.*
5. *Check: endpoints.txt has live hosts; note any key that looks like a credential.*

### 4. Flutter snapshot analysis
1. Identify Flutter engine version from `libflutter.so` (`strings libflutter.so | grep -E '^[0-9]+\.[0-9]+.*\(stable\)'`).
2. `reFlutter`: patch the APK (`reflutter -i app.apk`) to force traffic through a proxy and disable cert checks, rebuild, resign, install.
3. `Blutter` (needs matching Dart version): `blutter lib/arm64-v8a out_dir` — recovers Dart class names, function names, strings from `libapp.so` AOT snapshot.
4. Fallback string sweep: `strings libapp.so | grep -Eo 'https?://...'`, plus `grep -aiE '(api.?key|secret|token)'`. AOT snapshots keep most string literals intact.
5. *Check: Blutter output contains app package names / route class names (e.g. `package:myapp/...`); endpoints list is non-empty.*

### 5. Flutter SSL pinning bypass & platform channels
1. Frida: load the well-known `disable-flutter-tls-verification` script (badCert verify override) — requires `libflutter.so` symbol offsets matching the engine version; the community script ships a version table, pick the row matching step 4.1.
2. If symbols don't match (custom Flutter build), locate `ssl_verify_peer_cert` / `session_verify_client_cert` via `frida-trace` on `libflutter.so` and hook the returned boolean to `1`.
3. Verify with reFlutter alternative: patched build already routes traffic — pick one method, not both (they conflict).
4. Platform channel tampering: hook `MethodChannel` invoke handlers (`FlutterEngine`/`PlatformChannel`) with Frida to fake native responses (e.g. `isRooted=false`, biometric `success`) — inspect the Java side for channel names first (`grep -r 'MethodChannel(' jadx_out`).
5. *Check: mitmproxy/Burp shows decrypted Flutter API traffic; a hooked channel returns your spoofed value to Dart.*

## Pitfalls
- Hermes bytecode is version-locked: `hbctool` fails on newer HBC versions; use `hermes-dec` or build matching hermes from source (`--passes=...` defaults differ).
- Flutter release builds strip Dart symbols; only string literals and Blutter's snapshot parsing recover names. Don't expect Jadx-level readability.
- Two RN bundle locations: `assets/index.android.bundle` (Android) vs `main.jsbundle`/`Frameworks` (iOS). Don't grep the wrong artifact.
- Android 10+ blocks direct `/data/data` reads on non-debuggable apps without root or a debuggable patch (`apktool d` + `android:debuggable=true` + resign).
- reFlutter rebuild breaks SafetyNet/Play Integrity; test on emulator or accept losing that check.
- Secrets in RN bundles are client-visible by design — a "secret" found there only matters if the backend accepts it without additional binding.

## Verification (MANDATORY)
1. **Fresh reproduce**: from a clean shell, re-run the chosen extraction chain on the same APK; outputs must match (same endpoints/keys) and be reproducible in `notes.md` with exact commands.
2. **Negative control**: run the same tooling on an app/framework you know is empty (e.g. a native-only APK against Hermes tooling, or a bare Flutter hello-world) — must produce no false endpoints/keys; if it "finds" secrets there, your greps are too loose.
3. **60s artifact check**: within 60 seconds confirm every claimed finding is visible in the raw artifact — quoted string in bundle.js / Blutter output / mitmproxy capture, with file and offset.
4. Verdict: `CONFIRMED` only if the endpoint/key/behavior was reproduced and shown in raw output; otherwise `REJECTED` and **delete the claim and any generated notes referencing it**. No CONFIRMED without the raw quote.

## Handoff
- `mobile-reversing`: APK unpacking, Frida setup, rooting prerequisites.
- `mobile-app-api` / `api-hacking`: once endpoints/auth are extracted, test the backend (IDOR, auth bypass, replay).
- `bug-bounty-reporting`: report format, impact framing, scope check before disclosure.
