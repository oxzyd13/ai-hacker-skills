---
name: binary-cracking
description: Crack desktop native binaries - license checks, keygens, patching
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, security, binary, reverse-engineering, cracking, keygen, crackme]
    related_skills: [heap-exploitation-basics, patch-diffing, dotnet-reversing, mobile-reversing]
---

# Binary Cracking (Desktop Native Binaries)

## When to Use
- Native PE/ELF/Mach-O with a license check, serial validation, trial timer, or nag screen to bypass or keygen.
- Crackmes and CTF reversing challenges; packed binaries (UPX, custom packers) needing unpacking.
- Tasks with x64dbg, IDA, Ghidra, Detect It Easy, UPX, Frida hooks on native libs, Cheat Engine memory patching, trial-vs-registered diffing, patching jumps.

## Procedure
1. **Static triage.** `file target.exe` + `Detect It Easy target.exe` (packer, compiler). Pull strings: `strings -n 6 target | grep -iE 'licen|regist|serial|key|trial|expire|invalid'`. List imports (objdump -p / pestudio): `GetProcAddress`, `IsDebuggerPresent`, `GetTickCount`, keyfile `CreateFile` calls hint at validation.
   *Check: packer/protector identified and a shortlist of suspicious strings/imports recorded.*
2. **Unpack if needed.** UPX: `upx -d target` (verify with DIE that section names changed from UPX0/UPX1). Custom packers: find OEP in x64dbg via ESP-trick (single-step past the stack push, `ESP` follow-in-dump, hardware breakpoint on access, run to OEP) then dump + rebuild imports with Scylla. Virtualized protectors (VMProtect/Themida) — don't devirtualize; hook at API boundaries instead.
   *Check: unpacked sample runs standalone and DIE/no packer signature remains.*
3. **Locate the check.** Cross-reference the suspicious strings in IDA/Ghidra (Search > Text, jump to xrefs) or x64dbg (Search for > All referenced strings). Typical patterns: `strcmp`/`memcmp`/custom char loop on input, result feeding a conditional jump (`jnz`/`jz`) to fail/success branches, or a `SetWindowTextA("Invalid")` call.
   *Check: the exact comparison instruction and both branch targets identified with addresses.*
4. **Patch the jump (fastest path).** In x64dbg: assemble `jnz fail → jz fail` (invert), or NOP the call (`90 90`) so the success branch always runs. For trial timers/days counters, patch the compare against the limit (e.g. `cmp eax, 0x1E` → `cmp eax, 0x7FFFFFFF`). Save with "Patch File". Apply the minimal byte diff — record original bytes for reverting.
   *Check: patched binary passes the check that failed pre-patch (re-run and confirm).*
5. **Keygen instead of patch.** Reconstruct the serial algorithm from the disassembly: transform chain (XOR loops, table lookups, checksums like `sum(chars)*const ^ 0xDEAD`), reimplement in Python, verify against known-good pairs extracted in the debugger. Keygenning survives updates and secondary re-checks a naive jump patch doesn't.
   *Check: generated serial accepted by the unpatched original binary.*
6. **Dynamic instrumentation with Frida.** When patching is awkward (self-checking binaries, packed code): hook the validator — `Interceptor.attach(Module.getExportByName(null, 'strcmp'), { onEnter(args){ ... } })` to dump arguments at runtime; replace return values with `Interceptor.replace`. Works equally on native libs inside apps.
   *Check: hook log shows the real comparison inputs and the altered outcome.*
7. **Memory patching (Cheat Engine).** For runtime state (money, lives, license flag in memory): scan for the known value, narrow by re-scanning after changes, find the code that writes it (`Find out what writes`), then either freeze the address or NOP the writer instruction.
   *Check: modified value persists and the game/app behaves accordingly.*
8. **Diff trial vs registered.** Run both variants, capture behavior differences (registry keys under HKCU\Software, license files read, network beacons, config files written) — with `procmon`/`strace`/`ltrace`. Diffing reveals the real activation path when patching the GUI check alone leaves secondary checks behind.
   *Check: every activation-relevant artifact (file/registry/network) enumerated.*

## Pitfalls
- Self-checksums: many crackmes CRC their own .text section — patching one jump then crashes. Patch at the comparison source or defeat the CRC check itself first.
- Multi-byte instructions: replacing `jnz short` (2 bytes) is fine; NOPping a 6-byte `jnz near` needs 6 NOPs — count instruction lengths, don't overwrite the next instruction.
- String comparisons are often not C `strcmp` — look for custom-length or weighted checks (sum of char codes, position-dependent XOR); stepping through in x64dbg beats guessing from strings alone.
- ASLR/rebase: breakpoints in x64dbg are on runtime addresses; IDA shows static addresses. Rebase or use module-relative offsets when translating.
- UPX with modified magic/header won't unpack with `-d`; manually rebuild or run the packed binary and dump from memory.
- 64-bit calling convention (RCX/RDX/R8/R9 on Windows, RDI/RSI/RDX on Linux) — arguments to the check function are in registers, not the stack.

## Verification (MANDATORY)
1. **Reproduce from zero:** in a fresh session, redo the chain on a practice crackme (`upx -d`, `strings`, x64dbg breakpoint, patch) quoting raw tool output (debugger log, keygen pair, Frida hook lines) — tool-UI summaries don't count.
2. **Negative control:** run the ORIGINAL unpatched binary with the same input and quote its failure output (`Wrong serial!`); a "keygen" that any input satisfies is a false positive — test 3+ wrong serials and confirm rejection.
3. **Artifact check:** verify the patched file on disk actually differs (compare bytes at the patched offset against the original, `cmp`/`sha256sum` before/after) and that the binary still launches after 60s — some checks re-validate on a timer or next start; re-run to confirm the bypass persists.
4. **Classify findings:** label each result CONFIRMED (with quoted evidence: serial pair, patch offset + original/new bytes) or REJECTED (reason: input rejected, crash, self-check trip); drop REJECTED findings from the final write-up.

## Handoff
- Memory-corruption angle on the same binary (heap smash, UAF) → **heap-exploitation-basics**
- Compare patched vs vendor-fixed builds to find the protection change → **patch-diffing**
