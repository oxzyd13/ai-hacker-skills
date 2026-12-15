---
name: crypto-attacks
description: "Crypto attacks: padding oracle, length extension, ECB shuffle."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, crypto, ctf, bug-bounty, padding-oracle, ecb, prng]
    related_skills: [password-attacks, ctf-playbook, web3-smart-contract]
---

# Crypto Attacks

- Misused crypto in web apps, APIs, and CTF challenges: CBC padding oracles, hash length extension, ECB block manipulation, CBC/IV bit-flipping, weak PRNG seed recovery, key reuse.

## When to Use
- A token, cookie, or API parameter is base64/hex ciphertext that changes with input (encrypted session state); a signature is `H(secret || data)` rather than `HMAC(k, m)`.
- Distinguishable errors ("bad padding" vs "bad MAC") or decryption-dependent timing; repeated plaintext blocks encrypt identically.
- RNG outputs are exposed and state must be predicted (tokens, resets, shuffles).

## Procedure
1. **Fingerprint the construction.** Decode every opaque token; note cipher (block size from alignment), guessable plaintext (encrypt a known long value, diff lengths), and integrity placement (separate MAC vs embedded). Two encryptions of similar plaintexts with repeated blocks ⇒ ECB.
   *Check: table per token: encoding, block size, ECB-vs-CBC evidence, MAC construction guess.*
2. **Padding oracle (CBC).** Find a decryption differential: distinct error pages, status codes, or timing (some stacks re-encrypt after padding failure). Byte-at-a-time: for target block B, craft preceding block P so `P' = P xor D(B)` recovers `D(B)` byte-by-byte by forcing valid padding; XOR with the real previous block for plaintext. Automate with `padbuster` (`padbuster URL encrypted_cookie 16 -encoding 0 -error <regex>`); throttle to keep responses distinguishable. Once the oracle exists you can also encrypt arbitrary plaintext.
   *Check: padbuster log or script output with recovered plaintext; the oracle differential (responses or timing delta) captured.*
3. **Hash length extension.** Applies ONLY to raw `H(secret || data)` over MD5/SHA1/SHA256 — NOT HMAC (keyed twice internally, immune). For signature = `SHA256(secret || "user=guest&amount=10")`, use `hash_extender` (`--data ... --signature ... --append "&amount=99999" --secret-length N`) to forge a valid signature without the secret; iterate secret-length guesses until the server accepts.
   *Check: forged signature accepted with appended payload active; secret-length recorded; explicit note scheme is NOT HMAC.*
4. **ECB manipulation and CBC bit-flipping.** ECB: blocks are independent — shuffle/copy blocks to duplicate or reorder fields, aligning input so target data starts on a block boundary. CBC/IV: XOR the IV or prior block to flip plaintext of the next block (`IV ^ desired ^ current`), e.g. recompute the IV so padding stays valid. Flipping corrupts the flipped block — prefer IV flips (ciphertext untouched) when the IV is client-controllable.
   *Check: before/after decrypted plaintext (via oracle or server behavior) showing the altered field active.*
5. **Weak PRNG seed recovery.** Collect consecutive outputs (tokens, reset codes, shuffles). Mersenne Twister: feed 624 consecutive 32-bit outputs to `randcrack` (`submit()` then `predict_nextbit()`) — covers PHP `mt_rand`, unseeded/time-seeded Python `random`; JS `Math.random` needs V8-specific tools. Time-seeded PRNGs: brute the seed window around a timestamp leaked in response headers (also for timestamp-derived salts/keys, `hashcat`).
   *Check: predicted value confirmed against the target (token accepted / next code guessed); seed window and output count recorded.*
6. **Key/nonce reuse.** Same key or keystream across two ciphertexts ⇒ two-time pad: `known ^ ct1 ^ ct2` recovers the other plaintext (also when the key doubles as IV, or one cipher's material attacks another). Key = hash(password) → pivot to `password-attacks`.
   *Check: recovered plaintext verified against a known value; the reuse documented.*

## Pitfalls
- HMAC is NOT length-extension vulnerable: verify the scheme is single-pass `H(secret||data)` by behavior before spending time on hash_extender.
- Padding oracle payloads fired too fast collapse the timing differential or trip WAF rate limits — throttle and re-baseline the differential mid-run.
- ECB shuffle silently produces garbage if fields aren't block-aligned — pad controlled input to an exact block edge.
- randcrack needs outputs from ONE generator instance in order; mixing sessions/seeds poisons the state.
- CTF crypto usually reuses one vuln across stages — export recovered key/plaintext in the next stage's exact format (hex vs base64 vs raw).

## Verification (MANDATORY)
1. **Fresh reproduce:** from a clean session (new cookie/proxy run, fresh RNG collection), re-run the full attack and capture raw evidence: recovered plaintext, accepted forged signature, or confirmed predicted token. Remembered results are not evidence.
2. **Negative control:** run the same tooling against a secure variant — HMAC token (extension must FAIL), properly MACed ciphertext (oracle indistinguishable), CSRNG tokens (prediction diverges). Success against secure crypto means your construction assumption is wrong.
3. **60s artifact check:** re-submit the forged signature / forged ciphertext / predicted token after 60 seconds — acceptance that dies within a minute (expiry, rotation, single-use) is REJECTED; record the replayed acceptance timestamps.
4. **Classify:** mark each finding CONFIRMED (raw request/response or recovered plaintext quoted) or REJECTED (reason: construction immune, rate-limited, token rotated). Delete every REJECTED item from the report before handoff.

## Handoff
- Password-derived/crackable key → `password-attacks`; CTF crypto stage → `ctf-playbook`
- On-chain misuse (ECDSA nonce reuse, weak signature schemes) → `web3-smart-contract`
- Report write-up and severity → `bug-bounty-reporting`
