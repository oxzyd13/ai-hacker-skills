---
name: dotnet-reversing
description: .NET reversing: ILSpy, ConfuserEx deobf, serialization chain
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, windows, macos]
tags: [dotnet, ilspy, dnspy, confuserex, de4dot, binaryformatter, clickonce, licensing]
related_skills: [malware-analysis, deserialization, ctf-playbook]
---

# .NET Reversing

## When to Use
- Analyzing .NET assemblies (.exe/.dll): C#, VB.NET, F# binaries with CLR metadata.
- Recovering source from obfuscated apps (ConfuserEx, .NET Reactor, SmartAssembly, Dotfuscator).
- Hunting deserialization gadgets (BinaryFormatter/TypeNameHandling) in app code.
- Decrypting ASP.NET config sections, inspecting ClickOnce manifests, testing license checks.

## Procedure

1. **Identify and decompile.** Check the CLR header (`file`, `ILDasm`) and detect runtime (framework vs Core/5+). Decompile with ILSpy (`ilspycmd -p -o out dir.dll`) or dotPeek; load into dnSpy for interactive work.
   *Check:* decompiler output shows real namespaces/classes; if "invalid image" or garbled names appear, the binary is obfuscated or packed — go to step 2.

2. **Deobfuscate.** Identify protector via entropy, section names, or `de4dot --detect-obfuscator file.dll`. ConfuserEx variants: first strip anti-tamper (constants module is encrypted; runtime PE unpacking means you must dump after JIT/Assembly load — use MegaDumper or manual memory dump), then run de4dot-cex with the correct `--type` (constants decryption, control-flow, symbol renaming). Legacy protectors: plain de4dot. If de4dot fails (new ConfuserEx forks), deobfuscate manually in IDA/dnSpy: find the decryptor method, extract its key/algorithm, and run it against the constant blob yourself.
   *Check:* decompiled output now has readable strings and control flow; method bodies resolve.

3. **Decrypt strings and resources.** Locate the string-decryption helper (single method referenced everywhere); replicate its algorithm in a C# scratch project or let de4dot's `--strtyp`/`--strkey` handle known schemes. Extract embedded resources (`ILSpy` resource tree, `Assembly.GetManifestResourceNames` via PowerShell reflection) — configs, payloads, and keys often hide in resource streams; decompress `GZip/Deflate` streams before analysis.
   *Check:* all string references resolve to plaintext; resource streams extracted and identified (magic bytes).

4. **Debug dynamically.** Attach dnSpy to the running process (works for framework apps; for .NET Core use dnSpy 64-bit variant), set breakpoints at license checks, decryption routines, and serialization entry points. Patch IL directly in dnSpy (Edit Method → save module) to force returns — e.g. `ldc.i4.1; ret` over a license validation. For self-integrity-checking apps, patch the checksum verifier or NOP the comparison.
   *Check:* breakpoint hits with expected call stack; patched binary passes the check.

5. **Find serialization chains.** Grep decompiled code for `BinaryFormatter`, `TypeNameHandling`, `NetDataContractSerializer`, `LosFormatter`, `ObjectStateFormatter`. Trace reachable gadget classes in app assemblies: classes with setters executed during deserialization (IDictionary ctors, `ObjectDataSource`, `SettingsProperty`, `Func<T>`/`Delegate` fields, `TemplateFunc` patterns). Build the chain to a gadget that executes (e.g. `WindowsIdentity`, `ActivitySurrogateSelector` variants or app-specific gadgets) and hand off to the deserialization skill for payload crafting (ysoserial.net).
   *Check:* a concrete path exists: attacker-controlled bytes → formatter → gadget type load → execution, with each hop named in decompiled code.

6. **Config and deployment artifacts.** ASP.NET `web.config` encrypted sections: `aspnet_regiis -pdf "connectionStrings" <dir>` on the target machine with matching key container, or extract and decrypt with the RSA key from the machine. ClickOnce: rename `.application` → parse deployment/manifest XML (`mage.exe -cc`), download referenced assemblies from the codebase URL, inspect them as step 1. Application `.exe.config` / `user.config` files: check for `EncryptedData`, DPAPI blobs (`ProtectedData.Unprotect` under the same user context).
   *Check:* decrypted config yields connection strings/keys; ClickOnce assemblies decompile cleanly.

## Pitfalls
- ConfuserEx anti-tamper variants load a second encrypted module at runtime — static de4dot output is junk; dump from memory instead.
- .NET 5+ single-file bundles: extract inner assemblies first (`ILSpy` bundle support or `dotnet-bundle` extractors) before decompiling.
- AOT/ReadyToRun/NativeAOT binaries have no IL — treat as native reversing (IDA).
- Removing ConfuserEx protections out of order (rename → constants → ctrl flow → anti-tamper) corrupts output.
- License checks often hash machine IDs; patching the comparison beats faking inputs.
- ClickOnce/shadow-cached binaries load from a different path than the install dir — patch the copy that actually runs.

## Verification (MANDATORY)
- **Fresh reproduce:** from clean state (extracted/deobfuscated output deleted), re-run extraction → deobfuscation → decompile and confirm the claimed finding (gadget chain, decrypted string, license bypass) appears again.
- **Negative control:** apply the same procedure to a known-unprotected assembly or a build without the claimed weakness; confirm the tooling reports no such finding (guard against tool false positives).
- **60s artifact check:** within 60s of the claim, verify on-disk artifacts: decompiled file contains the gadget/decrypted string, patched DLL has the modified IL, dumped module loads.
- Verdict: **CONFIRMED** only if reproduce + negative control + artifact check all pass; otherwise **REJECTED** and delete unverified claims and artifacts.

## Handoff
- **malware-analysis:** extracted resource payloads and dumped modules for behavioral triage.
- **deserialization:** confirmed gadget chains and formatter entry points for ysoserial.net payload crafting.
- **password-attacks:** recovered hashes/keys from configs and license blobs for cracking.
- **bug-bounty-reporting:** write up confirmed findings with repro steps and impact.
