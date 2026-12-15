---
name: fuzzing-methodology
description: Fuzzing: AFL++, libFuzzer, coverage-guided strategy
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [fuzzing, afl++, libfuzzer, sanitizers, crash-triage, coverage]
    related_skills: [ctf-playbook, dotnet-reversing, malware-analysis]
---

# Fuzzing Methodology

Coverage-guided fuzzing finds memory-safety and parser bugs faster than any other technique, but only when the harness, seed corpus, and instrumentation are set up correctly. This skill covers the full loop: build an instrumented target, fuzz, triage crashes, and close coverage gaps.

## When to Use

- Testing a file-format parser, protocol parser, or native library for memory-safety bugs.
- CTF pwn/re challenges that ship a binary parsing untrusted input.
- Digging into a library used by malware or unpackers (see malware-analysis) where malformed inputs trigger hidden code paths.
- Any target where you can feed arbitrary bytes to a function and observe crashes or sanitizer reports.

## Procedure

1. **Set up the harness.** For libFuzzer, write `LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)` that copies `data` into a fixed buffer or calls the target parser directly; avoid globals that leak state between iterations unless persistent state is the point. For AFL++ persistent mode, wrap the parse call in `AFL_FOREACH` / `while (__AFL_LOOP(1000))` so one process handles many inputs. For parsers expecting structured input (lengths, magic bytes, checksums), fix up header fields in the harness or use a custom mutator (AFL++ `AFL_CUSTOM_MUTATOR`, libFuzzer `LLVMFuzzerCustomMutator`). Build the fuzz target from source with a supported compiler; if only a binary exists, use `afl-gcc-fast`/`afl-clang-fast` retrowriting or QEMU mode (`-Q`) / Frida mode for closed-source binaries. *Check:* `./fuzzer -runs=100` (libFuzzer) or a 30s AFL++ run with a seed produces `cov:` counts > 0 and no "no instrumentation detected" error.

2. **Instrument and pick a sanitizer pairing.** Compile with `afl-clang-fast` (AFL++ LLVM instrumentation) or `-fsanitize=fuzzer` (libFuzzer). Pair ASAN (`-fsanitize=address`) with UBSAN (`-fsanitize=undefined -fno-sanitize-recover=all`) for general memory/UB bugs; use MSAN (uninitialized memory, libc++ rebuilt with MSAN) or TSAN (races) as separate builds — sanitizer runtimes cannot coexist. ASAN slows the target ~2x, so fuzz first in a fast non-ASAN build for coverage, then re-verify findings under ASAN, or just fuzz the ASAN build directly for short budgets. *Check:* the binary links the sanitizer (`ldd`/`nm | grep __asan`) and a deliberately-overflowing test input aborts with a sanitizer report.

3. **Build the corpus and dictionary.** Seed with valid samples of the format (docs, captures, regression files, project test suites) — coverage from seeds is far richer than mutation alone. Generate a dictionary (`-dict=fmt.dict` for libFuzzer, `-x fmt.dict` for AFL++) of format tokens: magic strings, section names, length-field markers, enum values. Run short campaigns with `-deterministic` (AFL++: full deterministic mutations) or libFuzzer `-runs=...` on a small corpus first; then switch to parallel jobs (`afl-fuzz -M/-S` master/secondaries, libFuzzer `-jobs=N -workers=N`) with `-rss_limit_mb=2560` and `-timeout=5`. *Check:* `afl-whatsup` or the libFuzzer `NEW`/`cov:` counters show monotonic coverage growth after the first minutes; crashes exist in `crashes/` or `crash-*` files.

4. **Triage and minimize crashes.** Minimize each input with `afl-tmin -i crash -o crash.min -- ./target` or libFuzzer `-minimize_crash=1 -runs=...`. Dedupe by crash site: run each minimized crash under a debugger and extract the top stack frames, or use `afl-cmin`/`-merge=1` for corpus and cluster crashes by sanitizer report type + frame hash. Classify: NULL deref (often low impact), heap-buffer-overflow (note READ vs WRITE), use-after-free, stack overflow via recursion (check depth limits), OOM/timeout (config, not vuln). Confirm reproducibility: each crash must reproduce deterministically or with the recorded seed/flags. *Check:* every crash in the report has (a) minimized input, (b) sanitizer report text, (c) dedupe key, (d) classification.

5. **Close coverage gaps.** Inspect `cov:` stagnation or run coverage profiling (`-print_coverage=1`, `afl-showmap`, llvm-cov on collected corpus). Blocked paths usually mean: checksum/validation you must satisfy (patch or custom mutator), encrypted/compressed payloads (fuzz the decompressed layer or supply plaintext via harness), stateful protocols needing a handshake. Expand the corpus with `afl-cmin` dedupe, re-seed from newly reached paths, and add grammar/structure awareness for text protocols. For socket-based network targets, use boofuzz (protocol session definition, monitors for crashes) or proxy-fuzz the protocol with AFL++ via a shim harness. *Check:* re-running coverage after corpus expansion shows paths that were previously unreached now hit.

6. **Run campaigns and report.** Fuzz in parallel for a bounded budget (hours for CTF, days for research), saving corpus checkpoints. Log flags, build commands, commit hashes, and environment — findings must be reproducible by anyone with the writeup. Aggregate deduped crashes into a ranked list before writing any report. *Check:* a draft report lists each finding with input, sanitizer output, build config, and classification.

## Pitfalls

1. Fuzzing an uninstrumented or non-sanitizer binary: AFL++ aborts with "no instrumentation" and you burn time mutating blind; libFuzzer on a plain binary silently finds almost nothing.
2. A harness that copies input into an undersized stack buffer itself — you fuzz your harness bug, not the target. Parse `data` directly; never `memcpy` into a guessed fixed size.
3. Seed corpus of one empty file: coverage stays near zero; seeds drive everything.
4. Treating OOM/timeout/livartifacts as vulnerabilities — those are fuzzing config artifacts, filter by sanitizer report type, not directory contents.
5. MSAN without an MSAN-instrumented libc++ produces false positives everywhere; rebuild dependencies or the reports are noise.
6. Crashes that only fire under ASAN but not the fast build — verify every finding in the sanitizer build before classifying.

## Verification (MANDATORY)

1. **Reproduce from zero:** in a fresh session, re-run the recorded build command and re-run the crashing input; quote the raw sanitizer/libFuzzer output verbatim in the notes. Tool-UI summaries (afl-fuzz status screen, dashboard counts) do not count as evidence.
2. **Negative control:** run a known-good valid input (or 10k clean corpus runs) under the same sanitizer build and confirm zero reports — proves the crash is input-specific, not build-environment breakage.
3. **Artifact check:** after 60 seconds, re-run the crashing input and confirm the same crash reproduces (not a flaky/ASLR-only hit); confirm minimized crash files still exist and are smaller than the originals.
4. **Classify findings:** mark each finding CONFIRMED (reproduces from zero + negative control passed) or REJECTED (cannot reproduce, harness bug, OOM/timeout artifact, or uninstrumented build). Delete every REJECTED finding from the report draft before delivery.

## Handoff

- **ctf-playbook:** fuzzing cracks parser-based pwn/re challenges; hand over minimized crashes plus harness source as exploit input.
- **patch-diffing (new):** when a target ships security patches, diff them to find fixed bug classes, then write a harness aimed at the pre-patch code to find unfixed siblings.
- **malware-analysis:** fuzz unpackers and malware parsers to expose decompression/parser code paths; feeds into malware-analysis for behavior triage of the code reached.
