---
name: patch-diffing
description: Patch diffing: 1-day hunting via BinDiff/Diaphora
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
tags: [reversing, binary-analysis, 1day, bindiff, diaphora, exploit-dev]
related_skills: [ctf-playbook, rce-anything, malware-analysis]
---

# Patch Diffing

Turn a vendor advisory into a working exploit hypothesis by diffing patched vs vulnerable binaries.

## When to Use

- A CVE advisory lands (Patch Tuesday, Chrome/Firefox/WebKit release) with no public PoC.
- You have, or can build/download, both patched and unpatched versions of the affected binary.
- You want root cause + a trigger, not just "use-after-free in Blink".

## Procedure

### 1. Advisory -> Binary Mapping

Parse the advisory: CVE ID, affected versions, component, bug class if stated. Map the component to the exact binary that ships it (`mshtml.dll` for IE, `chrome.dll` renderer for Chrome, `ntoskrnl.exe` for kernel). If open-source, get the fix commit — it names the changed functions and often the root cause class.

- *Check:* You can name the affected binary, its version range, and where to obtain old/new builds. For open source, diff the git commit first.

### 2. Build Reproduce

Build the vulnerable version from source at the pre-fix commit and the patched version with identical toolchain/flags — or download both vendor binaries; use public PDBs when published, else FLIRT for libc symbols.

- *Check:* Both binaries load in IDA/Ghidra with enough symbol coverage that same-named functions line up; if not, run Diaphora's Best-Match first.

### 3. BinDiff / Diaphora Workflow

Export .BinExport / .sqlite for both versions (IDA: `File > Produce file > BinExport`; Diaphora: `Export > save .sqlite`). Diff:

- BinDiff: focus on *matched functions with similarity < 1.0 and changed BB counts*. Small changed helpers are often the added guard itself.
- Diaphora: *Best-Match* + "Unmatched in the new version" (new functions = new attack surface); its decompiled-diff view shows added code inline.
- Shortlist: changed functions in the affected module containing new checks, new flags, or reordered frees.

- *Check:* Shortlist is <= ~20 functions and includes at least one whose decompiled output shows an added bounds check, null/flag check, or moved free.

### 4. Old-vs-New Decompile Diff

For each shortlisted function, read the two decompilations side by side. Focus on:

- **Bounds checks added**: new `if (idx < N)` guard -> OOB read/write; the index source is the trigger.
- **New flags/enum values**: a new state flag often guards a UAF/type-confusion ("freed" or "wrong type" marker).
- **Moved/duplicated frees or refcount ops**: UAF/refcount bug; added `AddRef`/`Release` pairs are the tell.
- **Added casts/is-a checks**: type confusion; note which types were previously interchangeable.

- *Check:* You can state the root cause class (bounds / UAF / refcount / type confusion / uninitialized) and the exact condition the patch prevents. If not, the function you picked is a collateral edit — go back.

### 5. Narrowing When Noisy

Huge binaries: pick function names first from advisory wording, fix commit message, or a crash stack, then diff only those. For closed source, grep the new binary for new assert strings — they often name the added invariant ("index out of range", "unexpected type").

- *Check:* Diff surface reduced to <= 5 candidate functions, each with a one-line hypothesis.

### 6. Exploit Derivation & 1-Day Scaffolding

Work backwards:

1. Root cause class -> primitive: bounds -> OOB r/w with controllable index; UAF -> dangling object with reclaim window; type confusion -> reinterpretation.
2. Identify attacker-controlled data reaching the faulty site (network parse, JS API, file format, ioctl).
3. 1-day scaffolding: write a minimal harness for the vulnerable path (fuzz harness, JS PoC, ioctl caller), assert the pre-patch binary reaches the faulty code (breakpoint/coverage) and the patched binary blocks it. Then reason controllability -> crash -> R/W chain (heap-exploitation-basics, rop-techniques).

- *Check:* A runnable PoC reaches the vulnerable code on the vulnerable build.

### 7. Patch Timing

Exploitability window is Patch Tuesday -> deployment. "Exploited in the wild" tags mean defenders patch within days; low-profile fixes (printer drivers, SMB clients) lag weeks. A credited researcher without a public PoC is a fresh 1-day target. Track advisory feeds and queue diffs same-day.

## Pitfalls

- **Collateral changes**: refactors, strings, version bumps all show as diffs. Filter by "adds a check" semantics.
- **Compiler noise**: different flags/timestamps make everything look changed. Compare pseudocode, not bytes.
- **Missing the caller**: the patched function may be a helper; the exploitable path is in its caller.
- **Patch ≠ root cause**: vendors may fix the symptom only; a check may be bypassable via integer overflow above it.
- **Version mismatch**: wrong base version produces garbage matches — confirm file version metadata first.
- **Open-source shortcut missed**: for Chromium/WebKit/FFmpeg/kernel, the git commit diff is faster and more precise than binary diffing.

## Verification (MANDATORY)

MANDATORY before claiming a 1-day finding:

1. **Fresh reproduce**: rerun the PoC in a clean environment (ASLR on, no debugger) on the vulnerable binary — must reach the faulty code.
2. **Negative control**: the identical PoC on the *patched* binary must NOT reach the faulty code; if it does, the root cause is wrong.
3. **60s artifact check**: PoC, diff notes, version strings exist on disk and are consistent; do not cite anything you cannot produce within 60 seconds.
4. Verdict: write **CONFIRMED** (PoC path + vulnerable/patched version strings) or **REJECTED** (reason), then **delete REJECTED artifacts** — no half-validated claims in notes.

## Handoff

- **rop-techniques**: with a memory-write primitive on a mitigated binary, chain ROP for code execution.
- **heap-exploitation-basics**: UAF/type-confusion primitives need heap grooming — hand off dangling-object details for reclaim strategy.
- **rce-anything**: full 1-day -> RCE chains.
- **bug-bounty-reporting**: products to test: convert CONFIRMED PoC into a report with root cause and patch reference.
