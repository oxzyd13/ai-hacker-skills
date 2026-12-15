---
name: go-binary-analysis
description: "Go binary analysis: pclntab, symbol recovery, IDA/Ghidra tips"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [go, golang, reverse-engineering, pclntab, ida, ghidra, malware, symbols, goroutine, embed]
    related_skills: [malware-analysis, ctf-playbook, firmware-iot]
---

# Go Binary Analysis

Reverse-engineer Go (Golang) binaries: recover function names from stripped builds, tame Go-specific decompiler noise (string structs, goroutines, interfaces, defer), locate embedded assets, and fingerprint the toolchain for CVE relevance.

## When to Use
- A binary strings out as Go (`go:buildid`, `go1.xx`, `runtime.main`, `pclntab`) and needs symbol recovery.
- Go-specific artifacts: goroutines, channels, panic/recover, `embed.FS`, `go-bindata` payloads.
- Diffing Go builds (patch-diffing) where symbol recovery is the prerequisite.

## Procedure

1. **Fingerprint and triage.** `file <bin>`; `go version -m <bin>` — prints the Go toolchain version AND module/build info (module paths, dependency versions, build settings) unless stripped. Fall back: strings grep for `go1\.[0-9]+\.[0-9]+`, `go:buildid`. Go strings are (ptr,len) structs, NOT null-terminated — plain `strings` yields merged blobs; split with go-string-extractor/FLOSS. Map dependency versions from `go version -m` (or module paths in strings) against osv.dev/Go vulndb for CVE relevance. *Check: Go version, build mode, and dependency list (or their absence, proving stripping) recorded verbatim.*
2. **Locate pclntab and recover symbols.** Go binaries always carry `runtime.pclntab` (older: `runtime.gopclntab`) — the PC→function-name table — anchored by `runtime.moduledata`. Even with `-s -w`, symbols are recoverable from it. Automated: redress/go-redict, IDA GoReSym (Mandiant: names, types, interfaces from stripped builds), Ghidra Golang analyzer, JEB Go module. Manual anchor: magic `\xf1\xff\xff\xff\x00\x00` (go1.20+: `\xf0\xff...`) at the pclntab header, parse `pcHeader` (minLC, ptrSize, nfunc), walk `funcnametab` — all function names live there. Validate against xrefs to `runtime.main`/`main.main`. *Check: function count > 0 from pclntab parse; `main.main` located and named in the disassembler.*
3. **Configure the disassembler.** IDA: GoReSym plugin; set calling convention (Go 1.17+ register ABI vs older stack ABI — mixed ABIs confuse decompilers). Ghidra: GolangAnalyzerExtension (bundled analyzer mislabels pre-1.16/1.18+ layouts) — match Ghidra version to Go version. Point the analyzer at the recovered pclntab address if auto-detect fails. *Check: decompiler output for a known function (e.g. `runtime.main`) reads coherently; recovered names appear in call graphs.*
4. **Analyze logic through Go noise.** Key artifacts: (a) goroutines = `runtime.newproc(fn)` with closures as separate unnamed functions — `newproc` callers are spawn points; (b) channels = `makechan`/`chansend1`/`chanrecv1` — map C2/worker patterns from these; (c) `defer` = `deferproc`/`deferreturn` (pre-1.14) or open-coded inline (1.14+) — not logic; (d) interfaces hide types behind `runtime.convT2X`/itab — GoReSym type dump resolves them; (e) strings appear as (ptr,len) + `runtime.stringtoslicebyte` — rejoin via step 1 extraction; (f) `panic`/`recover`/`runtime.panicindex` bounds checks litter every function — filter before reading control flow. *Check: main logic functions identified with notes mapping each runtime artifact to its source construct.*
5. **Extract embedded assets and configs.** `go:embed` builds: `embed.FS` file table near moduledata/`.rodata` — use go-embed-extract or binwalk for file magics. Legacy `go-bindata`: recover via its `data*` tables. UPX'd builds break pclntab resolution — `upx -d` BEFORE symbol recovery. C2 URLs/keys/join strings sit in the step-1 string blob. *Check: at least one embedded asset or config blob extracted to disk with hashes recorded.*
6. **Document and diff.** Write the symbol map (name → address) to notes; annotate renames in the IDB/Ghidra project. For build comparisons, export function lists from both pclntabs and diff by name — Go names are stable across minor builds, cheaper than fuzzy matching. *Check: symbol map file exists; every renamed function has a one-line purpose note.*

## Pitfalls
- Stripped ≠ symbolless: `-s -w` removes DWARF/symtab but pclntab remains; only garble/custom obfuscators break name recovery (and garbled names still order by call graph).
- Wrong Ghidra/Go version pairing silently misnames functions — verify against `runtime.main` output.
- pclntab header layout changed at go1.18 (fields) and go1.20 (magic nibble); use a maintained parser, not fixed offsets.
- C-string tools merge/split Go strings wrongly; cross-check extracted strings against xrefs before treating one as config.
- `upx -d` packed Go samples first or pclntab scans fail.
- Go 1.17+ register ABI: stack-convention decompilers misassign arguments.

## Verification (MANDATORY)
1. **Fresh reproduce:** re-run fingerprint → pclntab recovery → symbol load in a new session from zero; quote raw `go version -m` and the function count verbatim — cached IDB/Ghidra projects don't count.
2. **Negative control:** run symbol recovery on a garbled/non-Go binary and confirm the check reports failure/zero names — a check that always passes detects nothing.
3. **Artifact check (60s):** re-hash dumped assets and re-quote the symbol map 60s later and after reopening the project — stale in-memory state fakes recovery.
4. **Classify:** each finding (name, asset, config string, CVE match) CONFIRMED (raw output: xref count, hash, version string) or REJECTED (reason, e.g. string with no logic-code xref) — delete REJECTED items from the report draft.

## Handoff
- Recovered malware behavior (C2, persistence, packing) → `malware-analysis`.
- Version/config diffing across builds → `patch-diffing` (new) and `ghidra-decompiler-mastery` (new).
- Embedded firmware component or IoT payload found inside the binary → `firmware-iot`.
- Crackme/rev challenge conclusions with flag path → `ctf-playbook`.
- Verified notes file (symbol map + asset hashes + CONFIRMED items) is the contract between phases.
