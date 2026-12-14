---
name: deserialization
description: "Insecure deserialization RCE: Java gadget chains, PHP POP, .NET ysoserial.net"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, web, rce, java, php, dotnet]
    related_skills: [web-exploitation, api-hacking, ctf-playbook]
---

# Insecure Deserialization

Turning serialized blobs into RCE: Java gadget chains (ysoserial), PHP object injection + POP chains, .NET (ysoserial.net / ViewState), Python pickle, Node `node-serialize`. Use when a request carries an opaque base64/binary blob, a `viewstate`, a signed session cookie, or a `__PHP_Incomplete_Class`-shaped body.

## When to Use
- Cookies/params like `rO0AB` (Java serialized, base64 of `AC ED`), `O:8:"stdClass"` in PHP, `AAEAAAD///` (.NET BinaryFormatter), `gASV` (pickle), `{"rce":"_$$ND_FUNC$$_..."}` (node-serialize), Java `ViewState` / JSF `javax.faces.ViewState`.

## Procedure
1. **Fingerprint the format.** Decode base64 and check magic: `AC ED 00 05` Java, `AA EA` .NET, `80 04 95` pickle (proto4 starts `\x80\x04`), PHP `O:<n>:"<Class>"`, `a:<n>:{`. Note the library and language version from error pages — magic-byte mismatch errors leak package names.
   Check: exact format + runtime recorded.
2. **Confirm the deserialize sink.** Flip one byte / truncate the blob: a 500 with a deserialization stacktrace = vulnerable sink. For Java also try URLDNS: `java -jar ysoserial.jar URLDNS "http://<collab>"` — the DNS hit happens during `readObject` even before a chain works.
   Check: callback received from the target (DNS for Java, HTTP otherwise) → arbitrary-object deserialization confirmed.
3. **Build the chain by classpath.** Java: `ysoserial` commonscollections1/3/5, `Spring1/2`, `BeanShell1`, `JRMPClient`, `Groovy1`; if a library is known from error output, prefer a chain for that exact lib. PHP: enumerate available classes via error messages / leaked source / composer.json, then assemble a POP chain (magic methods `__wakeup`/`__destruct`/`__toString` → gadget). .NET: `ysoserial.net -g TypeConfuseDelegate -f BinaryFormatter`, or ViewState with leaked `machineKey` (use `viewgen`).
   Check: one chain executes a benign command (`id`, `whoami`, or a callback) — quote output.
4. **Deliver the payload past filters.** Wrap into base64 / gzip / hex if the app re-encodes; for signed cookies copy the signature scheme (often a fixed key or `none`). Then escalate: reverse shell, or short command exfil (curl out) if egress is open.
   Check: command output captured from the target, or reverse shell established once.
5. **Map blast radius:** does the same blob appear in other services (shared session store)? A library-level deserialization bug often hits every microservice reading the same cookie.

## Pitfalls
- ysoserial chains fail on newer JDKs (module restrictions); try multiple chains before concluding "no RCE" — URLDNS alone proves the sink.
- PHP: `unserialize()` of `__PHP_Incomplete_Class` means the class isn't autoloaded → hunt a different gadget, or use a library class present in vendor/.
- A 500 on corrupted input can just be a parser error, not deserialization — the callback in step 2 is what discriminates.
- Don't test this against a shared prod service without a non-destructive command; a failed `readObject` can crash the worker.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session; quote the raw payload request and the target's raw response/callback log line (not "tool said success").
2. Negative control: send the same payload to a parameter that is NOT deserialized (e.g. an unrelated endpoint taking base64) — no callback; and send a random garbage blob to the vulnerable param — no callback. Both prove your detector isn't firing on noise.
3. Artifact check: re-fire the callback 60s later to confirm the target's DNS/HTTP resolution is live and not a CDN/cache artifact; re-login if the payload was session-bound.
4. Classify each finding CONFIRMED (command output or callback quoted) or REJECTED (reason: only a parse error, callback from the wrong host). Delete rejected items.

## Handoff
Foothold → `network-pivot`. Source review of gadget libraries → `ctf-playbook`/`malware-analysis` if binaries involved. Impact statement → `bug-bounty-reporting`.
