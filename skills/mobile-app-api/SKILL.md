---
name: mobile-app-api
description: "Mobile API interception: Frida + Burp setup, SSL pinning bypass, API testing"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, mobile, api, frida, burp]
    related_skills: [mobile-reversing, api-hacking]
---

# Mobile App API Interception

Spin-off of mobile-reversing focused on the API traffic only: get Burp between the app and its backend, defeat pinning, harvest endpoints/keys, then test the API like a web target. No deep binary analysis needed — reversing is only pulled in when the API is opaque.

## When to Use
- Any mobile app with a backend API; especially when the app is thin and the interesting logic lives server-side.

## Procedure
1. **Set up interception.** Android: rooted device/emulator (Genymotion/AVD with Google APIs) + Burp CA in the system store (Android 7+ needs user certs moved to system via Magisk module). iOS: jailbroken device or Corellium with `SSL Kill Switch 2`; otherwise Frida gadget repackaging.
   Check: arbitrary app HTTPS traffic visible in Burp history.
2. **Bypass pinning with Frida.** Universal scripts (objection `android sslpinning disable`, frida-multiple-unpinning) cover OkHttp/CertificatePinner, TrustManager, Conscrypt, Flutter's `ssl_verify` (needs the Flutter-specific bypass), and WebView pinning. Spawn the app with `frida -f <pkg> --no-pause -l script.js`.
   Check: pinned app's traffic now proxied; note which bypass script worked.
3. **Harvest the API surface.** From captured traffic: list endpoints, auth headers (Bearer tokens, custom `X-Signature`), request signing schemes, and any hardcoded endpoints in the binary (`strings`/`apktool` if traffic only covers the happy path). Diff signed vs unsigned requests to reverse the signature algorithm (often HMAC over sorted params with a key embedded in the app → extract with Frida hooking the hash function).
   Check: endpoint list + signature algorithm documented (or "unsigned" verdict).
4. **Replay & forge.** Replay captured requests in Burp Repeater; change object IDs (IDOR), pagination, role fields; test rate limits on OTP/password endpoints; try stale tokens. If a signature is required, generate it via a small local script reusing the extracted key or by calling the app's own function through Frida RPC.
   Check: one unauthorized successful response (cross-user data or a state change) — quote request/response.
5. **Attack the non-HTTP channels too:** gRPC (Burp gRPC support / `grpcurl` from the captured proto), WebSocket pushes (Burp WS), MQTT/Socket.io found in traffic.
   Check: each channel either tested or noted as absent.

## Pitfalls
- Flutter apps ignore the system trust store AND use Dart's own TLS — standard unpinning scripts fail; use the Flutter-specific Frida hook or set a proxy env var if the build honors it.
- Some apps verify response signatures too — tampering 404s but replays of ORIGINAL requests still work for logic tests.
- `X-Signature` with timestamps: capture the full request within the timestamp window or the replay fails for the wrong reason.
- Modern AVDs (Play Store images) are unrootable — pick the Google APIs image.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session; quote raw request/response pairs from Burp (curl equivalent) for each claim — not the mobile UI's behavior.
2. Negative control: replay a request with the auth header removed — it must be rejected, proving the endpoint actually enforces auth; and run your bypass script against an app with no pinning — traffic must still flow, proving the script didn't just break TLS.
3. Artifact check: re-fire the winning request after 60s (mobile tokens rotate fast, push-based sessions expire) and re-login the app session before finalizing.
4. Classify each finding CONFIRMED (raw response quoted) or REJECTED (reason: request unsigned by design, data was public, signature window expired legitimately). Delete rejected items.

## Handoff
Hard app internals (packing, obfuscation) → `mobile-reversing`. API findings at scale → `api-hacking`. Impact → `bug-bounty-reporting`.
