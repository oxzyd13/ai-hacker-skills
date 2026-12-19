---
name: mobile-crack-frida
description: Frida runtime hooking to bypass Android license gates
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [android, frida, hooking, license-bypass, objection, runtime, crack]
    related_skills: [mobile-reversing, mobile-app-api, ios-advanced-reversing]
---

# Android Runtime License/Premium Bypass with Frida

## When to Use

Use when you need to hook a license check, premium unlock, subscription bypass, or
signature check in an Android app **at runtime** — i.e. the decision happens in a live
process and you want to flip it without repacking the APK. Keywords: Frida, objection,
hook license check, premium unlock, subscription bypass, root detection, signature
check, android app crack, spawn vs attach, trial expiry, Play Billing, Play Integrity,
JNI native check.

Scope line: `mobile-reversing` = static APK analysis (decompile, smali, repack); 
`mobile-app-api` = network interception (Burp/mitmproxy on API traffic); THIS skill 
covers ONLY runtime hooking with Frida on Android. Link the other two instead of 
duplicating them.

## Steps

1. **Set up Frida on the device.**
   - Rooted device/emulator: `adb push frida-server /data/local/tmp/`, `chmod 755`,
     run `/data/local/tmp/frida-server &`; verify with `frida-ps -U`.
   - Non-rooted: repackage the APK with the Frida **gadget** injected (see
     mobile-reversing for the repack itself), or patch a loader class in smali.
   *Check*: `frida-ps -U` lists the target app's package name.

2. **Choose spawn vs attach.**
   - `frida -U -f com.target.app` (spawn) when the gate runs early — license init,
     root checks at startup, static blocks.
   - `frida -U -n com.target.app` (attach) when the gate fires later — premium
     unlock buttons, subscription renewals.
   *Check*: script console prints onAttach and you can see loaded classes.

3. **Find the check.** Static pass with mobile-reversing first (jadx on
   `isPremium`, `isValidLicense`, `hasSubscription`). If obfuscated, enumerate at
   runtime:
   ```js
   Java.perform(() => {
     Java.enumerateLoadedClasses({ onMatch: c => console.log(c), onComplete: () => {} });
   });
   ```
   *Check*: candidate classes/methods listed in console output.

4. **Override the return value.**
   ```js
   Java.perform(() => {
     const License = Java.use('com.target.app.lic.LicenseManager');
     License.isPremium.implementation = function () { return true; };
     License.isValidLicense.overload('java.lang.String').implementation = function (s) { return true; };
   });
   ```
   *Check*: app UI shows unlocked feature; log prints on invocation.

5. **Rewrite boolean fields** when the state is stored, not computed:
   ```js
   Java.choose('com.target.app.User', {
     onMatch: i => { i.isSubscribed.value = true; },
     onComplete: () => {}
   });
   ```
   *Check*: field reflected in app state (account screen).

6. **Tamper at the boundary** if the app trusts server responses: hook the client
   wrapper for billing verify / entitlement refresh and rewrite the parsed result
   (premium=true, expiry=far future). For network-level control pair with
   mobile-app-api. Common gates and their hooks:
   - **Google Play Billing**: hook `BillingClient.queryPurchasesAsync` result or the
     app's own `PurchasesUpdatedListener`; `com.android.billingclient` wrappers.
   - **Play Integrity / SafetyNet**: hook the response accessor to return the
     success verdict string.
   - **Trial expiry**: hook `System.currentTimeMillis` (return early epoch) or the
     SharedPreferences getter returning first-run/expire timestamps.
   - **Signature check**: hook `PackageManager.getPackageInfo` /
     `GET_SIGNATURES|GET_SIGNING_CERTIFICATES` accessors to return the original
     signature bytes.
   *Check*: gate code path no longer blocks the UI.

7. **Trace to find the check when nothing matched.** Use `Java.enumerateMethods`
   filtered on `!*!*licen*`, `!*!*premium*`, or Stalker / `Interceptor` for native
   flows. JNI checks: resolve the native function and
   `Interceptor.attach(Module.getBaseAddress(libso) + offset, { onLeave: r => r.replace(1) })`.
   *Check*: the hooked function's backtrace shows the gate caller.

8. **Bypass root/Frida detection** if the app refuses to run under instrumentation —
   follow the dedicated anti-reversing-bypass skill (magisk hide, `/proc` hooks,
   map string hiding).

## Pitfalls

- Attach too late: the gate already ran and cached `isPremium=false` in a field or
  SharedPreferences — spawn instead, or hook the cache read too.
- `overload()` errors: the method is overloaded; list overloads via
  `Method.overloads` and match exact signatures.
- Classes not yet loaded at spawn: wrap in `Java.perform` and retry, or hook
  `ClassLoader.loadClass` to catch lazy loads.
- Native checks ignore Java hooks entirely — drop to `Interceptor`/Stalker on the
  `.so`.
- Client-side only bypasses: if entitlements are enforced server-side, flipping
  local state yields a UI unlock but broken features; the real gate must be
  reproduced at the API layer (see mobile-app-api).
- Play Integrity verdicts may also be validated remotely — local verdict spoofing
  is not always sufficient.

## Verification (MANDATORY)

1. **Fresh-session reproduce**: kill the app, run `frida -U -f <pkg> -l script.js`
   from a clean session, and paste the raw console output plus the unlocked UI
   screenshot/log.
2. **Negative control**: run the identical script against an *unhooked* process or
   launch the original app without the script — the hook must NOT fire and the
   app must still show the paywall/gate. A hook that "works" without Frida means
   the change came from something else.
3. **Artifact check**: re-run the script after 60 seconds and after an app cold
   restart — the gate must still be bypassed; transient patching that decays on
   restart is not confirmed.
4. Verdict: **CONFIRMED** only if all three pass; otherwise **REJECTED** and note
   which step failed.

## Handoff

- Need the app to also accept forged server entitlements end-to-end? Hand to
  **mobile-app-api** (API interception and replay).
- iOS target? Hand to **ios-advanced-reversing** (Frida on IPA, Cydia Substrate).
- Detection was the blocker (anti-Frida, anti-root, obfuscation)? Hand to
  **anti-reversing-bypass**.
