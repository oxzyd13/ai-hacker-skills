---
name: rust-binary-analysis
description: Rust binary analysis: monomorphization noise, decompile
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
tags: [rust, reversing, ghidra, mangling, decompilation, static-analysis, serde]
related_skills: [malware-analysis, ctf-playbook, firmware-iot]
---

# Rust Binary Analysis

## When to Use

- Reversing a stripped/stripped-ish Rust ELF/PE/MachO (CTF, malware sample, firmware blob).
- Recovering structs/enums from serde-serialized traffic or embedded config blobs.
- Analyzing statically linked musl binaries where libc anchors (strcpy, printf) are absent.

## Procedure

1. **Fingerprint the toolchain.** Run `strings -n 8 target | grep -E 'rustc|/rust/|cargo/registry'` and check `src/main.rs` paths embedded in panic messages (e.g. `src/main.rs:142`). These give module layout, rustc version, and crate names without symbols. If a repo is available, **Check:** the included `Cargo.lock` — it is a full dependency inventory with exact versions (`name = "aes" version = "0.8.3"`), far better version intel than strings. Extract crate list → map to known vuln versions (cargo-audit DB).

2. **Demangle symbols.** Detect mangling scheme: legacy (`_ZN17crate_name8function17hHASH_E`) vs v0 (`_RNvCs7uKpVaE9Sy_17crate_name8function`). v0 (rustc 1.59+) encodes generics, paths, and constants — recover far more. Tools: `rustfilt`, `rustc-demangle` crate, Ghidra Demangler GNU extension (legacy; install a v0 demangler script from ghidra-rust extensions), IDA rust plugins. Apply demangling across the symbol table, then label demangled names on all functions. **Check:** at least the `main` and panic handler (`core::panicking::panic`) are demangled; if nothing demangles, you are fully stripped — rely on panic strings + monomorphization shapes.

3. **Handle monomorphization noise.** Every generic instantiation is a separate copy: `core::fmt::write`, `serde_json::ser::Formatter`, `Vec<T>::push` appear dozens of times, inflating function count 5–20x. Strategy: group functions by demangled path stem, mark one canonical instance, and *ignore* duplicates. Build a noise denylist first (core::fmt, alloc::, core::ptr, panicking, hashbrown, serde internals) so only logic functions remain. **Check:** filtered function count is tractable (<200 for a typical CTF binary); otherwise widen the denylist.

4. **Decompile around panic paths.** Rust panics produce huge dead-end branches (`if !cond { panic(...) }` compiled as bail-outs to `core::panicking::panic_*`). In decompiler output: ignore every basic block that ends in a panic call; the remaining path is the success flow. Prioritize `unwrap`/`expect` sites — `core::result::Result` unwraps mark real data-flow boundaries. Signature heuristics: three-arg functions with a `&mut fmt::Formatter` arg are `Display`/`Debug` impls — skip them. Focus on functions calling crypto/syscall/serde entry points. **Check:** the main logic (parse → transform → output) is visible within a handful of decompiled functions.

5. **Static binaries (musl).** No PLT calls to libc means no free function-name anchors. Recover structure via: syscall numbers in inline `syscall` instructions (`mov eax, N; syscall` — map N to names), panic strings ("called `Option::unwrap()` on a `None` value" reveals types), and cross-references from demangled Rust symbols that DO remain even in static musl builds unless fully stripped. For stripped statics, anchor on the panic-message table: each string's xrefs point into the function that knows its types.

6. **Reconstruct serde structures.** Serde derive generates `serialize`/`deserialize` visitors with field names as string literals. Extract adjacent string constants from the deserialize visitor function — that is your struct field list, in declaration order. Types come from the visitor's `visit_*` calls (`visit_u64`, `visit_str`, `visit_seq` → Option/Vec). Map generics: `#[derive(Serialize)]` on an enum produces variant-name strings + match arms. **Check:** re-serialize a crafted input in the guessed struct layout and confirm the target accepts it, or byte-diff against a captured sample.

## Pitfalls

- Legacy demanglers mangle v0 symbols into garbage; confirm scheme before trusting names (`_RN` prefix = v0, `_ZN` = legacy).
- Hash suffixes (`17h4f2a9d1e8b3c7a6fE`) differ per build; match functions by path, not full mangled name, across two binaries of the same crate.
- Panic-string grep yields hundreds of `core::` noise; grep for `src/<crate>` paths only for module intel.
- LTO + `panic=abort` removes unwinding branches, making control flow flatter but merging functions — beware over-sized decompiled functions.
- `memcpy`/`bcmp` appear inlined everywhere in optimized Rust; do not treat their callers as crypto without confirming constants.
- Monomorphized duplicates can make identical logic look like different algorithms.

## Verification (MANDATORY)

- **Fresh reproduce:** re-run the full analysis pipeline on the target from scratch in a clean workspace; demangle → filter → decompile → struct guess must reproduce the same conclusions.
- **Negative control:** apply the same pipeline to a known Rust binary (e.g. `ripgrep` release build) — demangling, panic filtering, and noise-denylist must behave as expected there; failure means tooling is broken, not the target.
- **60s artifact check:** within 60s confirm every artifact is real: demangled names exist in the binary's symbol/panics data, serde field strings appear verbatim in the binary, guessed struct serializes to a byte-diff-verified match.
- Verdict: **CONFIRMED** (reproduce + artifact checks pass) or **REJECTED** — on REJECTED, delete the conclusions and artifacts; do not keep unverified struct guesses or attributed crates.

## Handoff

- **ghidra-decompiler-mastery:** script the monomorphization denylist and v0 demangler as Ghidra analysis passes.
- **malware-analysis:** Rust malware families (BlackCat/ALPHV, Chaos) — same monomorphization triage applies.
- **ctf-playbook:** Rust pwn/reversing challenges; serde struct recon for protocol challenges.
