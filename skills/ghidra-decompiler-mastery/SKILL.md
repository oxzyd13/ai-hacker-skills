---
name: ghidra-decompiler-mastery
description: Ghidra decompiler workflow: analysis tuning, scripting, types, headless, diffing
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
tags: [ghidra, reversing, decompiler, headless, binary-analysis, scripting]
related_skills: [malware-analysis, firmware-iot, ctf-playbook]
---

# Ghidra Decompiler Mastery

## When to Use
- Reverse engineering a stripped binary (ELF/PE/Mach-O), firmware blob, or sample where static analysis is the main lever.
- Bulk-triaging many binaries at once (batch decompilation, symbol recovery, diffing builds).
- Recovering structs/signatures, renaming en masse, or exporting decompiled C for an agent/LLM workflow.
- Tracking differences between binary versions or matching library functions (FID/FLIRT).

## Procedure
1. **Set up the project and tune analysis.** `File > New Project` (non-shared) or headless. Before first analysis, open `Analysis > Auto Analyze` and tune: enable `Decompiler Parameter ID` (needed for correct call signatures; slow but worth it on focused targets), `Demangler` (GNU/C++), `Function ID` (loads FID databases), `Embedded Media`, disable heavy passes you don't need (e.g. `ASCII Strings` is cheap, keep it; `Shared Return Calls` off on obfuscated code). Analysis levels: for quick triage use the decompiler's on-the-fly analysis (`Decompiler > Analyze all open`); for deep work run full analysis once and save the project — incremental reanalysis on reopening is fast.
   *Check:* `Window > Symbol Table` shows non-trivial function count; the Decompiler window produces C on a named function without parameter-ID warnings.
2. **Script the repetitive work.** Script Manager (`Window > Script Manager`), Python (Jython) scripts against the flat API: find cross-refs to a string via `getReferencesTo(addr)` after `findBytes`/string search; bulk rename with `getFunctionAt(addr).setName(name, ghidra.program.model.symbol.SourceType.USER_DEFINED)`; dump data types with `currentProgram.getDataTypeManager()`. Keep scripts under the user scripts dir (`~/.ghidra/.ghidra_<ver>/Scripts`) so they persist; pass args via script arguments.
   *Check:* script console prints counts matching what you see in the UI (e.g. XREF count for a known string).
3. **Recover types.** Define structs from memory access patterns: spot `*(base + 0x18)` patterns, create the struct in the Data Type Manager, then `Edit > Variable/Struct` retype pointers — decompiler output collapses to `->field` immediately. Apply function signatures (`Edit Function Signature` or scripting with `Function.setCustomVariableStorage` off) so callers display argument names. Extract derived headers with `File > Export Program > C/C++ header` and share via an archive.
   *Check:* decompiled callers of a retyped struct show field names, not raw offsets; no `undefined8` on the signatures you fixed.
4. **Diff versions.** Use `Tool > Version Tracking > Version Tracking Wizard` (program diffs) to correlate functions across two builds; accept matched functions to propagate renames/types. For quick assessment, script a compare: export decompiled C for all functions of both builds, then diff per function name/address. Known-good alternative flow: Binja/Ghidra-assisted patch-diffing — see `patch-diffing` skill.
   *Check:* version tracker match list shows high-confidence function matches; renamed function in the source propagates to the destination after accept.
5. **Run headless for batches.** `analyzeHeadless <proj_dir> <proj_name> -import <bin> -postScript <script.py> -scriptPath <dir> [-analysisTimeoutPerFile N] -deleteProject` for one-shots; reuse a project (`-process <bin> -noanalysis`) when re-running scripts on analyzed programs. Chain scripts with repeated `-postScript`. Set `-max-cpu` on shared hosts. Export decompiled C headlessly via a post-script using `DecompInterface` (each function → `decompile(f)`), writing one `.c` per binary for downstream agent pipelines.
   *Check:* headless log ends with `INFO  ANALYZING changes`/no exceptions, and the exported `.c` file is non-empty and parseable.
6. **Match known libraries.** Load FID databases (`FunctionID > Set FunctionID Patterns`) to auto-name statically linked library code; import community FLIRT signature sets via a `.sig`-to-FID conversion (Ghidra's FID importer or third-party tooling) for compiler runtime functions (MSVCRT, libc variants).
   *Check:* Function ID panel lists matches; previously unnamed `FUN_004xxxxx` functions get real names like `_snprintf`.

## Pitfalls
- **Jython is Python 2.** No f-strings, no pathlib niceties; or write Java/Ghidra-Rust bridges. Check `print sys.version` in the script console before writing 20 lines of Py3-only code.
- **Decompiler Parameter ID is expensive.** On huge binaries it can multiply analysis time; run it selectively (script it per-function with `DecompilerParameterIdAnalyzer`) rather than globally on a 50MB firmware image.
- **Headless `-process` without `-noanalysis` re-analyzes everything.** Slow and unnecessary; pass `-noanalysis` when the program was saved already analyzed.
- **Renaming via `setName` without `SourceType.USER_DEFINED`** silently keeps the default symbol source and may be overwritten on reanalysis.
- **Big-endian / raw firmware blobs need a loader spec.** Use `Language Compiler` option in import (`-processor`) or a Ghidra loader script; the default ELF/PE loaders won't fire on bare blobs.
- **FID/FLIRT signatures are compiler+version specific.** Wrong signature DB gives confidently wrong names; verify a handful of matched functions before trusting the batch.
- **Version tracker matches on stripped non-PIE builds only** if base addresses align; rebase one program first or matches will look empty.

## Verification (MANDATORY)
1. **Fresh reproduce:** rerun the exact pipeline (analysis command + post-scripts) in a new scratch project from the raw binary; compare exported decompiled C / renamed symbol count to the original run's numbers.
2. **Negative control:** run the same script against a binary known NOT to contain the target pattern (e.g. wrong arch or unrelated sample); it must report zero matches, not crash and not fabricate results.
3. **60s artifact check:** within one minute, confirm the produced artifacts exist, are non-empty, and open cleanly: decompiled `.c` parses as C (quick `gcc -fsyntax-only` or eyeball the top), FID/FIDB file present if used, project file opens headlessly with `-process ... -noanalysis`.
4. Verdict: if fresh output matches the original and negative control is clean → **CONFIRMED**. Any mismatch or fabricated-looking result → **REJECTED**: delete the rejected artifacts and redo from the raw binary; do not ship unverified exports.

## Handoff
- **go-binary-analysis** (new): Go binaries — Ghidra Go symbol recovery scripts feed into its Go-specific workflow.
- **rust-binary-analysis** (new): Rust binaries — decompiler output here is input to its Rust idiom/type recovery.
- **patch-diffing** (new): binary diff workflows — hand off version-tracker matches and exported C there.
- **malware-analysis**: deep triage of samples; Ghidra exports and type recovery are the upstream step.
- Related: `firmware-iot` (bare-blob loading, embedded targets), `ctf-playbook` (time-boxed reversing).
