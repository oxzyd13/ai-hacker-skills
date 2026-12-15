---
name: rop-techniques
description: "ROP: gadget hunting, chain building, ROPgadget workflow"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [pwn, rop, binary, libc, ctf]
    related_skills: [ctf-playbook, infra-pentest]
---

# ROP Techniques

## When to Use
- Stack overflow with NX enabled: no shellcode, so hijack control flow with existing code fragments (gadgets).
- Any binary/libc challenge where you must build a chain: ret2libc, ret2plt, SROP, ret2csu, one_gadget.
- Choosing between techniques when gadget supply is scarce or seccomp blocks `execve`.

## Procedure

1. **Recon the gadget supply.** `checksec ./bin`; note arch. Then `ROPgadget --binary ./libc.so.6 > gadgets.txt` and `ropper --file ./bin`. x86 (32-bit) is gadget-dense (density ≈ 1 byte `ret`, `pop; ret` everywhere); x86-64 is sparser because instructions decode differently and `00` bytes break addresses. Also dump `objdump -d ./bin | grep -A2 ret` for hand-found chains in `main`/`win` helpers.
   *Check: gadgets.txt contains at least one `pop rdi; ret` (64-bit) or a way to control the first stack arg (32-bit).*

2. **Pick the chain strategy in order of cheapness.**
   - **ret2plt**: if PIE is off and PLT entries exist, call `puts(puts@got)` to leak libc, return to `main`, re-overflow with computed libc base. No libc knowledge needed beyond version solve (libc-database / `LibcSearcher`).
   - **ret2libc with leak**: leak a libc function address (`puts(u32/got)`), subtract its offset (`libc.symbols['puts']`), then `system("/bin/sh")` using `bin_sh = next(libc.search(b'/bin/sh\x00'))`.
   - **SROP** when gadgets are scarce: one `sigreturn`-capable gadget (`syscall; ret` + `pop rax; ret` with `rax=15`, or `/bin/sh` already in a register) forges the whole register file — `SigreturnFrame()` in pwntools builds rt_sigcontext for you.
   - **ret2csu** for rare gadgets: `__libc_csu_init` gives `rbx/rbp/r12(rdi)/r13(rsi)/r14(rdx)` via `pop` then a `mov`+`call` gadget; classic fix for missing `rdx` control on x64.
   - **32-bit vs 64-bit calling convention**: x64 args go `rdi, rsi, rdx, rcx, r8, r9` — you need gadget chains just to fill them. x86 args are pushed on the stack in reverse order: `p32(system) + p32(ret_dummy) + p32(binsh)`; the dummy after `system` is the fake return address for `system`'s own frame.
   *Check: chain layout written as a pwntools script before firing; offsets verified with `cyclic`.*

3. **Find the overflow offset with a cyclic pattern.** `payload = cyclic(200)`; on crash read the value `rsp`/`eip` points to (`cyclic_find(0x...)` in pwntools or `cyclic -l <pattern>` offline in gdb). Never hand-count stack layout.
   *Check: `cyclic_find` returns a stable integer; re-overflow with `'A'*off + p64(0xdeadbeef)` lands exactly.*

4. **Handle bad characters.** Zero bytes kill 32-bit addresses (addresses contain `\x00`) and break `strcpy`-based overflows; `\x0a` terminates `fgets`/`gets`-adjacent reads, `\x20` breaks `scanf "%s"`, `\x00` breaks `read`-into-string paths. Enumerate with a `cyclic`-style probe of all 256 bytes. Workarounds: partial overwrite (only low 2 bytes of a libc address — leak's base + nibble guessing under ASLR), finding alternate gadgets without bad bytes (`ROPgadget --badbytes "00,0a"`)
   *Check: `send(payload)` then re-read the input echo/second read to confirm every byte survived; no truncation.*

5. **Stack alignment (x64 `movaps` SIGSEGV).** `system()` runs SSE instructions (`movaps xmm0, [rsp+...]`) requiring `rsp % 16 == 0` at the `call`. A misaligned chain crashes inside `system` (segfault in `do_system`) even though the address is right. Fix: prepend one extra `ret` gadget (8 bytes shift) before the `system` call.
   *Check: gdb `x/gx $rsp` at the `system` entry shows 16-aligned; or just add/remove a `ret` and retest.*

6. **Constrained environments.**
   - **one_gadget**: `one_gadget ./libc.so.6` lists `execve("/bin/sh",...)` single addresses with their constraints (`[rsp+0x40] == NULL` etc.). Verify constraints in gdb before trusting; try each with a small `ret`-padding slider if constraints are "almost" met.
   - **seccomp** (check via `seccomp-tools dump ./bin`): if `execve` is killed, build `open("flag.txt",0); read(3,buf,0x100); write(1,buf,0x100)` chains — need `pop rdi/rsi/rdx` or ret2csu for `rdx`; SROP can set the whole frame at once.
   - **ASLR without full leak**: partial overwrite — overwrite only the low 1–2 bytes of a saved libc pointer; low 12 bits are page-offset and never randomize, so 4–8 bits of brute (≈16–256 tries) is practical.
   *Check: `seccomp-tools dump` syscall allowlist matches the syscalls your chain uses.*

## Pitfalls
- Forgetting `p64()` vs raw `int` — pwntools payloads must be bytes; flat() everything.
- Sending the leak-read stage and second-stage payload in one `send` — server may read them as one input; interleave with `recvline`/`recvuntil` matching the program's actual prompts.
- Assuming libc base from the leak without re-solving symbols per remote libc — remote libc ≠ local libc unless explicitly given.
- x64: `pop rdi` exists but the binary is PIE and you reused a local non-PIE address.
- Bad char `\x0a` in a `p64` gadget address silently truncates under `gets`/`fgets` — the crash then looks like "chain does nothing".
- one_gadget constraint `rsp+0x40 == NULL` ignored: gadget runs but execve fails with no visible error.

## Verification (MANDATORY)
1. **Fresh reproduce**: delete all artifacts, re-run `ROPgadget`, re-run the exploit script from a clean shell. Local shell/flag obtained.
2. **Negative control**: send the same payload with offset-4 garbage (or one byte flipped) — must NOT yield a shell/flag; confirms the chain, not luck.
3. **60s artifact check**: within 60s, confirm interactive shell (run `id`/`cat flag`) or flag content matches the event format; quote the exact command and output path in notes.
4. Verdict **CONFIRMED** only if all three pass; otherwise **REJECTED** and delete the notes/chain claiming success. Re-verify remote with only host/port changed.

## Handoff
- Heap-based control flow (UAF/tcache → fake chunks) → `heap-exploitation-basics`.
- Full challenge triage and general CTF flow → `ctf-playbook`.
- Turning a working chain into real remote code execution on a target → `rce-anything`.
