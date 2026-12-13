---
name: ctf-playbook
description: "Strategy playbooks for CTF challenges: web, crypto, pwn, rev, forensics."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [ctf, web, crypto, pwn, reverse]
    related_skills: [web-exploitation, infra-pentest]
---

# CTF Playbook Skill

## When to Use
- Solving CTF challenges (Jeopardy format).
- Don't use for: attacking other teams' infrastructure, scoring bots, or anything outside the event's rules.

## General strategy
1. Read the challenge description AND every hint fully before touching anything — most "stuck" states are missed wording.
2. Triage by expected effort: web/forensics usually fast; pwn/rev budget extra time. If 30 min with no progress, rotate and come back.
3. Keep `ctf_notes.md` per challenge: what you tried, exact commands, responses. Win/lose info lives there, not in your head.
4. The flag format is a leak: `flag{...}` / `CTF{...}` tells you where you're aiming and lets you grep confidently.

## Web
- Inspect source + network tab first: comments, `/robots.txt`, `/.git/`, `/.env`, source maps, JS endpoints.
- Test flags of misconfig in order: exposed admin panel with default creds → JWT with `alg:none`/weak secret (decode, forge, verify server accepts) → IDOR on any numeric/uuid ID → SSRF on any URL param → prototype pollution in JSON bodies (`__proto__`).
- Client-side "encryption" of the flag is usually just obfuscation: find the decrypt function in JS and call it with the debugger, don't reverse the algorithm by hand.
- When stuck, diff the challenge against a normal app: what did the author add? The added part IS the vuln.

## Crypto
- Identify the primitive first (base64 vs hex vs AES vs RSA vs XOR). `python3` one-liners beat tools here.
- RSA: small `e` (no padding, flat message), shared primes across moduli (`gcd(n1,n2)`), small modulus, `d` leaks via Wiener when `e` is large. Compute with Python `pow(c, d, n)`.
- AES ECB on structured data = block-shuffling attacks. Repeating-key XOR: solve single-byte first, then frequency analysis.
- "Custom cipher" = implement exactly what the code says, then invert it step by step. No brute force until the structure is understood.
- *Check = flag decrypts/verifies to the declared format; re-run the full script fresh.*

## Pwn
- Recon: `checksec` (NX/PIE/Canary/RELRO), file type, and the source if given. The vuln is almost always: overflow, format string, UAF, or an obvious logic bug the code screams about.
- Buffer overflow without canary/PIE: find offset (cyclic pattern), ret2win if a `win()` exists, else ret2libc with leaks.
- Format string: `%n`/`%p` enumeration first; leak canary/libc, then overwrite return address.
- Test locally with gdb (`pwndbg`) before firing at the remote — remote attempts should be assembly-line copies of a locally working exploit.
- *Check = shell/flag locally first, then the same script against remote with only host/port swapped.*

## Reverse
- Run `strings -n 8` and `file` first — many easy challenges are solved here.
- For binaries: decompile (Ghidra/IDA/objdump), read `main` fully before tracing anything else. The check function usually encodes a transformation you can invert.
- Dynamic beats static: run under gdb/ltrace/strace, watch what's compared to what, patch the check or dump the transformed flag.
- *Check = flag extracted matches the format and the binary accepts it when re-fed.*

## Forensics / misc
- `file` everything (magic bytes lie in the extension). `binwalk -e` for embedded data, `zsteg` for PNG LSB, `exiftool` for metadata.
- PCAP: filter by protocol, follow TCP streams in Wireshark; credentials and file transfers are the usual payload.
- Logs: grep for the flag format, then for anomaly keywords (`error`, `admin`, timestamps around the incident in the description).
- *Check = flag found in a concrete extracted artifact, path quoted.*

## Verification (MANDATORY)
- A flag is confirmed ONLY when it passes the event's checker or matches the format after being re-derived by an independent path (e.g. found via strings AND reproduced by the intended exploit).
- Before submitting, re-run the winning script/command once from scratch in a fresh terminal. First-try successes that can't be repeated are usually artifacts.
- Record in notes: final flag, the exact reproduction command, and one-line root cause per solved challenge.

## Handoff
- Web challenges deep-dive → `web-exploitation` playbooks apply directly.
- Binary exploitation beyond the basics → ROP/heap detail belongs in dedicated pwn study; the playbook here covers the standard ret2win/ret2libc path.
- Crypto math → implement in Python; no external tool dependency.
