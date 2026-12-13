---
name: password-attacks
description: "Hash cracking, wordlists, credential testing on owned lab systems."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [hashcat, john, cracking, passwords]
    related_skills: [infra-pentest, ctf-playbook]
---

# Password Attacks Skill

## When to Use
- Cracking hashes from CTF challenges, lab machines, or dumps from assets you control; testing password policy strength on your own systems.

## Hash identification & cracking
1. **Identify**: `hashid <hash>` / hashcat mode search (`hashcat --example-hashes | grep <label>`). Test the guess: hashcat with `-m <mode>` on a known-plaintext pair validates the mode choice before wasting GPU time. *Done = mode number confirmed.*
2. **Crack order (cheapest first)**:
   - RockYou + rules (`hashcat -m X hash.txt rockyou.txt -r best64.rule`)
   - Mask attack for policy-shaped passwords (`?u?l?l?l?l?l?d?d?s` = 6+2+1 pattern; derive the pattern from the org's password policy or cracked samples)
   - Combinator/hybrid only for known word patterns (brand + year).
3. **John** fallback when hashcat fails on exotic formats (`john --wordlist=rockyou.txt --format=<fmt>`), and `unshadow` for system passwd/shadow pairs.
4. **Salted & slow hashes**: bcrypt/argon2/WMK — check whether the challenge intends cracking at all; often the intended path is a different attack (hash length extension, padding oracle) instead of brute force.
5. *Done = cracked plaintext recorded with mode + wordlist used.*

## Online credential testing (lab systems only)
- Test one service at a time, small targeted lists (default creds for the discovered service version, top-100 passwords), never full rockyou against a login form.
- Check for lockout behavior FIRST: 3 failed attempts on a test account; if lockout exists, stop — report "lockout present" as a finding instead.
- *Check = successful login demonstrated on the lab box, command quoted.*

## Wordlist engineering
- Build target-specific lists: scrape the website/app for words (cewl), combine with year/leetspeak mangling (`hashcat rules`), and use company naming conventions from OSINT.
- Keep lists in `wordlists/` with a provenance note (source + date).

## Verification (MANDATORY)
1. Every cracked hash re-verified: hashcat `--show` or re-run john to confirm the plaintext reproduces the original hash. Tool logs alone don't count — quote the final line.
2. Claimed lockout/rate-limit behavior needs the failed-attempt sequence quoted.
3. Mode mismatches are the #1 false crack: verify plaintext sanity (readable string, matches challenge hints) before celebrating.
4. Tag `CONFIRMED` (hash + plaintext pair quoted) / `REJECTED` in notes.

## Pitfalls
- GPU-less workenv: hashcat falls back to CPU and is slow — budget accordingly or prefer wordlist sizes ≤ 15M entries.
- Some hashes have 1M+ iterations (BitLocker, KeePass with high KDF) — cracking may be infeasible; pivot to the intended vector.
- RockYou path varies by distro (`/usr/share/wordlists/rockyou.txt.gz` needs gunzip) — check before blaming hashcat.

## Handoff
- Cracked creds → replay them in `infra-pentest` (SSH/SMB/WinRM) to prove access, then `network-pivot`.
- Hashes from AD → domain attack paths before brute force.
