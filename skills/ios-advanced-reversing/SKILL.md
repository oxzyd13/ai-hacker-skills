---
name: ios-advanced-reversing
description: iOS reversing: Frida, ObjC hooks, IPA repack, keychain
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [ios, frida, objc, ipa, keychain, repack, ssl-pinning, mobile]
    related_skills: [mobile-reversing, mobile-app-api, bug-bounty-reporting]
---

# iOS Advanced Reversing

Deep-dive tooling for iOS applications: unpacking IPAs, hooking Objective-C
and Swift code with Frida, dumping the keychain, bypassing SSL pinning, and
repacking/re-signing a modified app for non-jailbroken devices. Linux and
Windows hosts can do static work; dynamic instrumentation needs macOS tools
or a jailbroken device reachable over the network.

## When to Use

- Analyzing a cracked/downloaded `.ipa` for secrets, hidden endpoints, or weak crypto.
- Hooking ObjC methods at runtime (Frida) to trace `objc_msgSend`, swizzle methods, or dump arguments.
- Extracting keychain items, plist preferences, or `NSUserDefaults` from an app sandbox.
- Repacking a modified IPA and re-signing it (codesign/ldid + provisioning profile) for sideloading.
- Defeating SSL pinning, jailbreak detection, or obfuscated ObjC/Swift code.

## Procedure

1. **Unpack the IPA.** An IPA is a zip: `unzip app.ipa -d app/` gives
   `Payload/<App>.app`. Dump headers with `class-dump-z Payload/App.app/App`
   (ObjC only) or `ipsw macho info Payload/App.app/App`; for Swift use
   `strings`/`otool -ov` and check for embedded frameworks and
   `Frameworks/*.framework`. Grep plists and assets for secrets before any
   dynamic work. *Check:* class dump produced header files and `otool -L`
   lists the binary's linked frameworks — not just an unzip listing.

2. **Set up Frida access.** Jailbroken device: install Cydia repo
   `https://build.frida.re`, then `frida -U -f com.example.app` or attach by
   name. Non-jailbroken: unpack the IPA, insert `FridaGadget.dylib`
   (download matching arch), patch Mach-O load commands with
   `insert_dylib`/`optool install -c load -p "@executable_path/FridaGadget.dylib"`,
   re-sign (step 5), and sideload. Verify with `frida-ps -U`. *Check:*
   `frida-ps -U` lists the target process and `frida -U -n App -e "Process.id"`
   returns a PID from the device, not from a local spawn.

3. **Hook ObjC runtime.** Swizzle or trace with Frida:
   `ObjC.classes.NSURLSession['- dataTaskWithRequest:']` wrappers for network,
   `ObjC.classes` enumeration for discovery, and
   `Interceptor.attach(Module.findExportByName(null,'objc_msgSend'))` with a
   resolver-style tracer only when targeted tracing is too slow. For Swift
   methods, resolve via `ObjC.classes` only if exposed with `@objc`; otherwise
   attach by symbol with `Module.getBaseAddress` + offsets from the dumped
   binary. Handle obfuscation by matching selectors at runtime
   (`ObjC.classes[c].$ownMethods`) instead of guessing static names. *Check:*
   hooks fire on real user actions (log shows method entry/args during the
   actual in-app flow, twice, not just at launch).

4. **Dump keychain, plists, and NSUserDefaults.** On-device:
   `keychain-dumper > kc.txt` (needs entitlement tweak on jailbroken devices;
   sign it with the app's entitlements if items are filtered). Pull app data:
   `ssh root@device` then
   `/var/mobile/Containers/Data/Application/<UUID>/Library/Preferences/<bundle>.plist`
   — convert with `plistutil -i file.plist`; `NSUserDefaults` lives in that
   plist. On non-jailbroken use `frida` scripts against
   `NSUserDefaults.standardUserDefaults` or a backup-extracted sandbox. *Check:*
   dumped plist/keychain values decrypt or map to observed app behavior
   (e.g., a token works when replayed), not just plausible-looking strings.

5. **Repack and re-sign.** Modify assets/plists/binary as needed, then:
   `ldid -S<entitlements.plist> Payload/App.app/App` or full
   `codesign -f -s "iPhone Developer" --entitlements ent.plist Payload/App.app`
   (macOS required). Bundle a provisioning profile as
   `embedded.mobileprovision` matching the signing identity and bundle ID;
   verify `codesign -vv --deep Payload/App.app`. Zip back:
   `zip -r app.ipa Payload/`. *Check:* `codesign -vv --deep` reports
   "valid on disk" and the app launches on-device (or `ideviceinstaller -i app.ipa`
   succeeds and the app opens past startup).

6. **Bypass pinning and abuse entry points.** Prefer app-specific hooks
   (`NSURLSession` delegates, `TrustKit`/`AFSecurityPolicy` classes found in
   the class dump) over generic scripts; fallback to `frida-ios` pinning
   bypass scripts that hook `SecTrustEvaluateWithError`/`SSL_CTX_set_custom_verify`.
   For URL schemes: inspect `Info.plist` `CFBundleURLTypes` and test
   `x-crash://`-style handlers with `open <scheme>://payload` or
   `NSWorkspace`/`xcrun simctl openurl` — check for unvalidated parameters,
   exported `cordova`/`deeplink` handlers. *Check:* a proxied HTTPS request
   with a self-signed CA cert appears in Burp/mitmproxy (decrypted body, not
   just a CONNECT line) and the scheme payload produced a concrete app state
   change or error trace.

## Pitfalls

- Signing mismatch: `ldid`-signed binaries dropped into a `codesign`-signed
  bundle fail intermittently — sign the whole bundle, not just the binary.
- Frida gadget arch mismatch (arm64 vs arm64e) crashes silently at launch;
  match the slice of the app binary, and use `iOS 14+`-aware gadget versions.
- class-dump fails on apps with obfuscated metadata or Swift-only classes;
  fall back to runtime enumeration with Frida instead of static headers.
- Encrypted (App Store) IPAs still need decryption via `frida-ios-dump` or a
  jailed dump tool — static analysis of `LC_ENCRYPTION_INFO`-marked binaries
  yields garbage.
- Keychain dumps are empty because `keychain-dumper`'s entitlements don't
  include `com.apple.security.application-groups` or the target access group.

## Verification (MANDATORY)

1. Reproduce the finding from zero in a fresh Frida session/device state,
   quoting raw tool output (hook logs, keychain dump lines, decrypted HTTP
   bodies). IDE console output, screenshots of tool UI, or remembered results
   do not count as evidence.
2. Negative control: run the same hook/dump against a control app (or the
   same app without the triggering action) and confirm the finding does not
   appear — proves the signal is app-specific, not tooling noise.
3. Artifact check: re-extract the artifact (re-dump keychain, re-pull plist,
   re-capture the request) after 60 seconds and after a full app re-login;
   values must reproduce consistently, and time-limited tokens should be
   re-validated to distinguish secret vs. ephemeral data.
4. Classify every finding CONFIRMED or REJECTED; delete REJECTED items from
   the report draft before handoff — do not ship unverified hooks, dumps, or
   scheme payloads.

## Handoff

- `mobile-reversing` — general APK/IPA unpacking, binary triage, and
  platform-neutral reversing basics.
- `mobile-app-api` — once endpoints/auth flows are extracted, map them into
  API-level testing (token replay, IDOR, mass assignment).
- `bug-bounty-reporting` — write up confirmed findings with reproduction
  steps and impact per program requirements.
