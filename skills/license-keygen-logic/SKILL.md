---
name: license-keygen-logic
description: Recover serial/license algorithms and write working keygens
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [reversing, keygen, serial, crackme, license, z3, angr]
    related_skills: [binary-cracking, ghidra-decompiler-mastery, crypto-attacks]
---

# License Keygen Logic

## When to Use

Use when the goal is a keygen: recovering the serial / registration / license algorithm from a crackme or licensed binary and writing a generator that produces keys accepted by the original validator. Covers locating the serial-validation routine via string xrefs, reversing input transforms and checksums, distinguishing hash validation from symmetric crypto, and inverting the check with Z3, angr, or other constraint solving. This skill does NOT cover generic patching, unpacking, or jump-nop tricks — for bypassing the check without understanding it, hand off to binary-cracking. For heavy decompiler navigation, use ghidra-decompiler-mastery. For the crypto primitives themselves (custom hashes, block ciphers in license schemes), use crypto-attacks.

## Procedure

1. **Locate the validation routine.** Run the target once with a deliberately wrong serial and note the failure string ("invalid serial", "wrong key", "license expired"). In Ghidra/IDA, search strings, then list xrefs on the failure string; the caller is the validator. Also xref `strcmp`, `memcmp`, and any hash-finalize calls nearby.
   *Check*: You can name the function containing the compare and its address.

2. **Recon the input contract.** Determine the expected format (length, charset, checksum char, dashes, case) from the parser before the math. Feed a series of controlled serials and observe where rejection happens (breakpoint on the compare or instrument with a debugger). Distinguish format checks from math checks.
   *Check*: A written input spec: length, charset, structure (e.g. 4 groups of 5).

3. **Reverse the algorithm.** From the decompilation, trace every transform applied to the input: table lookups (base32/base64 alphabets, S-boxes), arithmetic on magic constants (0x1F123BB5-style seeds), rotations, mod operations on segments, and how the computed value is compared (full equality? nibble match? hash prefix?). Identify which parts depend on user name / hardware ID and which are constant.
   *Check*: Pseudocode of the full algorithm written down and matching the binary on 3 traced examples.

4. **Classify the check: hash vs symmetric vs invertible.**
   - Invertible arithmetic (checksums, modular equations, XOR, table transforms): invert directly or with Z3.
   - Symmetric cipher with a key embedded in the binary: extract the key and decrypt/encrypt as the validator does.
   - Hash-only (MD5/SHA/custom digest of the name, no stored key): keygen must search the preimage — feasible for short/truncated digests (e.g. first 4 bytes), infeasible for full digests.
   *Check*: A one-line classification with the deciding evidence.

5. **Invert with constraint solving.** For non-obvious inversions, model the validator in Python or Z3: encode each transform as a constraint with the expected output fixed, and `solve()` for the input. For opaque or heavily-optimized checks, use angr with `find=` the success address and `avoid=` the failure address; seed the symbolic serial with the correct format. Keep bitvectors exact (no floats) and constrain charset/length up front.
   *Check*: The solver produces a serial for a known user name that the original binary accepts.

6. **Write the keygen.** Implement the recovered algorithm natively (not a solver loop) so it's fast and deterministic. Parameterize by user name / machine ID. Then VALIDATE AGAINST THE ORIGINAL: generate N serials for N different inputs and run each through the untouched binary's validator (scripted via CLI or debugger automation). Self-consistency of your reimplementation is not proof — the original validator is the oracle.
   *Check*: 5+ generated serials for 5+ distinct names accepted by the original binary.

7. **Handle hardware-locked keys.** If the serial embeds a machine fingerprint (MAC, disk serial, CPUID), recover how the fingerprint is derived, compute or spoof it for the target machine, and make the keygen accept the fingerprint as a parameter.
   *Check*: A key generated for the real fingerprint validates on the target machine.

8. **Detect impossibility and fall back.** If validation involves a server round-trip, a salt stored outside the binary (online activation, per-user secret, asymmetric signature with public-key verify), a correct keygen from the binary alone is impossible. Confirm the entropy source is genuinely external, then stop and hand back to binary-cracking for a patch-based bypass instead of burning time on an unsolvable preimage.
   *Check*: Documented evidence (network capture, non-binary secret reference) that no offline keygen exists.

## Pitfalls

- Validating the keygen against your own reimplementation only — your reimplementation can share the same bug as your decompilation. The original binary is the only oracle.
- Reading signed/unsigned wrong on a mod or comparison silently produces keys that fail on some inputs but pass on your test cases.
- Magic constants may be seed data for a table (Mersenne twister, LCG) generated at init — reversing the loop beats reversing the constant.
- Format checks after the math check can mask a correct algorithm; trace which check rejected, in order.
- Angr's default exploration can thrash on wide charset symbolic serials; constrain length and charset, and use concrete prefixes where the format is fixed.
- A "hash" that's actually a truncated digest (first 4–8 bytes) is keygen-able; don't classify as impossible until you've confirmed full-digest comparison.
- Multiple validation paths (trial vs full license) may use different algorithms — keygen for the wrong tier.

## Verification (MANDATORY)

1. **Fresh-session reproduce**: In a clean shell (new process, no leftover state), run the keygen to produce a serial for a test name and feed it to the original validator. Paste the raw keygen output and the validator's acceptance output verbatim.
2. **Negative control**: Feed the validator 3+ deliberately bad serials (wrong length, wrong charset, corrupted checksum digit) — all must be REJECTED. Also feed the keygen wrong-format inputs and confirm it fails loudly or produces serials the validator rejects; a keygen that "accepts" anything is broken.
3. **Artifact check**: The repo contains (a) the keygen source, (b) the recovered-algorithm writeup with the validator address and classification, and (c) at least one capture/log of the original validator accepting a generated key.
4. **Classification**: Mark CONFIRMED only if step 1 and 2 both pass on the original validator; REJECTED if any generated key is refused or any bad key is accepted. State the verdict explicitly with the evidence.

## Handoff

- binary-cracking: generic patching, unpacking, and bypass when a keygen is impossible (online check, external salt) or unnecessary.
- ghidra-decompiler-mastery: deep decompiler workflow for opaque validation routines.
- crypto-attacks: custom hashes, block ciphers, or signature schemes inside the license format.
