---
name: anti-reversing-bypass
description: "Bypass anti-debug, anti-dump, integrity and VM checks."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [reversing, anti-debug, anti-dump, packers, frida, android, integrity-check]
---

# Anti-Reversing Bypass

## When to Use

Use when a target binary or app actively resists analysis: `IsDebuggerPresent`, `PEB BeingDebugged`, `NtQueryInformationProcess`, `CheckRemoteDebuggerPresent`, RDTSC/timing checks, `OutputDebugString` tricks, TLS callbacks running before `main`, SEH/VEH-based debug detection, debugger window/`FindWindow` scans, CRC/integrity self-checks, anti-dump IAT scrambling, packers and protectors (VMProtect, Themida, UPX variants), .NET obfuscators (ConfuserEx, Dotfuscator), PyInstaller executables, Android root/Frida detection (Magisk DenyList, `frida-server` port scans, `su` binary checks), and emulator detection. Keywords: anti-debug, IsDebuggerPresent, TLS callbacks, VMProtect, Themida, integrity check, SEH, ScyllaHide.

## Procedure

1. **Fingerprint the protection.** Inspect with `die` / `Detect It Easy`, PE-bear, `strings -a`, and check section names (`vmp0/.vmp1`, `.themida`, `.winlice`, high-entropy sections), TLS directory callbacks, and overlay data.
   *Check*: protector/packer and compile target (native/.NET/PyInstaller/Electron) identified and written down.

2. **Map every anti-debug site.** In x64dbg/OllyDbg/ghidra search imports for `IsDebuggerPresent`, `NtQueryInformationProcess`, `CheckRemoteDebuggerPresent`; scan for direct `gs:[0x60]`/`fs:[0x30]` PEB reads (`mov eax, fs:[0x30]` then offset `+0x02`), `rdtsc` pairs, `int 2d`/SEH-based traps, and TLS callback entries in the data directory.
   *Check*: list of detection sites with addresses exists before any patching.

3. **Bypass generically with ScyllaHide.** Load ScyllaHide into x64dbg with the full profile (PEB, NtQueryInformationProcess, NtSetInformationThread thread hiding, OutputDebugString, block-input, heap flags). Re-run.
   *Check*: process reaches `OEP`/`main` under the debugger without terminating.

4. **Patch residual checks.** For each remaining site: patch `IsDebuggerPresent` call sites to `xor eax,eax; ret 4` (or NOP the branch), zero `PEB.BeingDebugged` via x64dbg's `peb` command (`BeingDebugged=0`, `NtGlobalFlag=0`), replace `rdtsc` pairs with `xor eax,eax`, or route `NtQueryInformationProcess` to return 0 via a hook. For TLS callbacks, set `TLS.callback` count to 0 in PE-bear or breakpoint the first callback and skip.
   *Check*: process runs to the function of interest with the debugger attached; no exit breakpoints fire.

5. **Handle timing checks.** If RDTSC/QPC deltas are checked, patch the compare, use x64dbg's `TimeWarp`/ScyllaHide RDTSC emulation, or hook `QueryPerformanceCounter` to return a consistent scaling.
   *Check*: repeated runs take the same path regardless of step pauses.

6. **Defeat integrity/CRC self-checks.** Diff memory vs. file (`x64dbg`: compare loaded image to on-disk in a mapped copy), or use a CRC-check finder (search for crc32/md5 constants, `CMP` on checksum result). Once located, either patch the stored expected constant, NOP the conditional jump, or patch after the check. Re-hash-modified-file workflows: keep a pristine copy for the checker and patch only memory-resident copies.
   *Check*: binary still runs after all patches; checksum path never triggers exit.

7. **Unpack / devirtualize.** For UPX use `upx -d`; for VMProtect run to OEP (ScyllaHide + breakpoints on `VirtualAlloc`/`GetSystemTimeAsFileTime` tail-jumps), dump with Scylla, rebuild IAT (Scylla "IAT Autosearch" + "Fix Dump"). Themida/WinLicense typically needs an OEP-finding script plus Scylla; .NET targets go through de4dot/UnConfuserEx; PyInstaller targets through `pyinstxtractor` + `uncompyle6`/`pycdc`.
   *Check*: disassembler shows clean, named code at OEP; dumped binary opens in ghidra/IDA with correct imports.

8. **Mobile: defeat root/Frida/emulator detection.** Frida: rename `frida-server` to a random name, use gadget mode or `-l` stealth scripts (hide exports, hook `libc.so` `open`/`fopen` on `/proc/self/maps`), patch `libfrida-gadget` strings. Root: Magisk DenyList + Shamiko, hide Magisk app, sanitize `/system/bin/su`, ro.build props. Emulator: spoof `qemu.hw.mainkeys`, build props (`ro.kernel.qemu=0`), sensor/telephony mocks. Common sites: `TestClientDetections`, Play Integrity shims, libEmulator-detect.
   *Check*: app launches past its splash/integrity screen on the configured device; `frida -U -f pkg` attaches without the app exiting.

9. **Automate with Frida.** Write a JS hook for `IsDebuggerPresent`/`NtQueryInformationProcess` returning 0/STATUS_SUCCESS, hook `CheckRemoteDebuggerPresent` to zero `pbDebuggerPresent`, and stub timing APIs. Prefer dynamic hooks over file patches when integrity checks make patching hard.
   *Check*: injected script logs each blocked check once; target continues normally.

## Pitfalls

- Bypassing PEB flags but not `NtGlobalFlag` (0x70 heap debug flags) — heap corruption crashes that look like failures elsewhere.
- Patching a file that carries a CRC self-check produces an instant crash on launch; neutralize the checker before saving patches.
- ScyllaHide profiles differ per plugin (x64dbg vs. IDA); a bypass in one tool does not transfer automatically.
- Dumping before OEP yields garbage imports; always fix the IAT after the runtime unpacker finishes, with proper section virtualization kept in mind.
- VMProtect virtualized functions cannot be "unpacked" — only dump/fix, then patch or devirtualize targeted funcs; don't chase full devirtualization.
- Android: Frida's default port 27042 and thread names (`gmain`, `gum-js-loop`) are detection vectors; stock `frida-server` fails against hardened targets.
- Some protectors check the debuggee's own window/`CS_PROCESS` via `FindWindow` for known tool windows — rename tool windows if detection persists.

## Verification (MANDATORY)

1. **Reproduce from zero.** On a fresh VM/container run the documented commands against the target and quote raw output, e.g.:
   ```
   $ x64dbg -p target.exe   # ScyllaHide full profile loaded
   > bp IsDebuggerPresent
   > run
   Breakpoint hit, EAX=0 after patch -> process continues, no terminate log
   ```
   and for Android:
   ```
   $ frida -U -f com.example.app -l stealth.js
   [*] script loaded; app spawned; no root/Frida detection exit
   ```
   Reproduction requires: same tool versions recorded, no prior patched artifacts reused, same output text.

2. **Negative control.** Run the identical procedure with bypasses disabled (ScyllaHide off, plain `frida-server`): the target must exit or misbehave, proving the checks are real and the bypass is what changed the outcome. Quote both runs.

3. **Artifact check.** Confirm artifacts exist and match the work: x64dbg `.dd32`/save database or Frida script file, Scylla-fixed dump + rebuilt-IAT file, patched file hash, trace log. Timestamps must postdate the session; no fabricated output.

4. **Classify.** CONFIRMED only if all of: original crash/termination reproduced, bypass applied, target now reaches the previously blocked state in ≥2 runs, artifacts present. Otherwise REJECTED and record which step failed and why — no partial credit.

## Handoff

- `binary-cracking` — after unpacking, license/key checks and keygen targets.
- `ghidra-decompiler-mastery` — deep static analysis of the now-clean dump, virtualized function triage.
- `mobile-reversing` — deeper Android/iOS extraction once detection is neutralized.
