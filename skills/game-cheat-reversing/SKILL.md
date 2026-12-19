---
name: game-cheat-reversing
description: Game memory hacking, entity lists, ESP overlays, anticheat evasion
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [game-hacking, cheat-engine, memory-scanning, anticheat, esp]
    related_skills: [heap-exploitation-basics, anti-reversing-bypass, binary-cracking]
---

# Game Cheat Reversing

## When to Use

Use when reversing game internals for cheats or research: Cheat Engine scans, pointer chain resolution, God Mode / infinite ammo / currency edits, AOB scans, code injection (Cheat Engine AA scripts, x64dbg), finding the entity list and iterating players (HP, team, coordinates), ESP / wallhack / radar overlays, Lua or Python automation of scans and writes, and anticheat evasion against EAC, BattlEye, or VAC (handle stripping, module hiding, external DMA).

Scope: THIS skill covers ONLY game internals — memory model (health/ammo/currency), entity systems, and anticheat evasion. heap-exploitation-basics / rop-techniques are exploit dev; binary-cracking is license cracking; anti-reversing-bypass is generic anti-debug/DRM.

## Workflow

1. **Classify the target.** Determine single-player vs multiplayer and which values are client vs server authoritative.
   *Check*: ping the game server or read netcode docs — HP/ammo/position in a server-authoritative multiplayer game cannot be memory-hacked; local-only edits desync and get rolled back. Verify before wasting scan time.

2. **Attach and scan for the target value.** In Cheat Engine: exact value scan when the value is visible (health 100 → 4 bytes or float); unknown initial value → decreased/increased when it is hidden (e.g. a health bar). Repeat scans as the value changes to narrow the candidate set.
   *Check*: candidate list shrinks monotonically; final set is small (< ~10) and the found address changes in-game when the value changes.

3. **Make the value persistent.** Two paths:
   - **Pointer chain**: right-click the address → "Find out what accesses this" → find the base pointer chain (e.g. `[[["game.exe"+0x01A2B3C]+0x28]+0x10]+0xF8`); resolve each level, verify the chain survives restart.
   - **AOB scan + offset**: capture ~20 bytes around the address including the mov instruction that references it, craft a unique signature, and compute the offset from the signature to the field. Survives updates better than hardcoded addresses.
   *Check*: after a full game restart, the resolved chain or AOB+offset still points at the correct live value.

4. **Edit behavior, not just data.** For God Mode / no-recoil, find the instruction that writes the value ("Find out what writes"), then either NOP the write or inject a check (`cmp` friendly state, e.g. only write damage when team != attacker) via a Cheat Engine AA template or x64dbg code cave.
   *Check*: injected code assembles at the right address, original bytes are preserved in the jump-back stub, and the game runs for 10+ minutes without crash.

5. **Map the entity system.** Find the player entity via your own HP, then locate the entity list: scan for your coordinates as float array, find what references the entity struct, walk up to a container (array/vector or linked list). Iterate entries, rebase known fields (HP, team id, x/y/z) across entities, and validate by killing the list on a bot server (count matches player count).
   *Check*: entity count equals live player count; each entity's HP/team/coords change plausibly in-game; entries remain valid after a respawn.

6. **Build the cheat loop.** Choose internal vs external:
   - **Internal** (injected DLL / CE Lua): direct pointer access, can hook rendering (D3D Present/EndScene) for ESP boxes — fastest data access, but everything runs inside the anticheated process.
   - **External** (separate process, ReadProcessMemory loop): draws a radar/ESP in its own window or via a D3D hook on an overlay; no code in the game process — safer against scans, but slower (read loops) and limited to reading.
   *Check*: the loop reads correct values at a stable tick rate and the overlay stays in sync with the game view (no offset drift when the camera rotates).

7. **Automate with Lua/Python.** Script CE Lua (`writeInteger`, `getAddress`, AOBScan) or Python (pymem/ReadProcessMemory) for repeatable scans, entity iteration, and value freezing.
   *Check*: the script reruns from scratch on a fresh game session and reproduces the same result without manual steps.

8. **Evade anticheat.** Layer by layer:
   - **VAC / usermode AC**: avoid patterned writes — freeze values via repeated legitimate-looking writes rather than a hardware-breakpoint-visible NOP; vary timing; keep external reads low-frequency.
   - **Handle stripping (EAC/BattlEye)**: usermode `OpenProcess` handles are stripped — go external, hide your module (unlink from PEB), hook `GetAsyncKeyState` if input is needed, or use a signed driver / DMA hardware (second PC reading PCIe memory) which the game's kernel driver cannot see.
   - **Kernel AC (EAC/BattlEye drivers)**: usermode tricks fail; move to DMA hardware or abandon the target.
   *Check*: the cheat runs across multiple game restarts and multiple sessions without bans or AC popups, and a vanilla client behaves identically alongside it.

## Pitfalls

- Multiplayer server-authoritative values: local edits are overwritten by the next packet — wasted effort. Check authority first.
- Pointer chains validated only in one session break on restart; always re-verify after relaunching the game.
- AOB signatures that include too few bytes or any instruction containing an absolute address (RIP-relative is fine, immediates pointing at data are not) fail after patches — keep signatures in the middle of the function, not near relocations.
- Freezing values with `*` (freeze) in CE can be detected by AC comparing write patterns; prefer NOP/injection for booleans, freeze only for research.
- 32-bit pointer chains read as 64-bit (or vice versa) silently give garbage — confirm process bitness before scanning.
- Float vs double vs int: a "100" health shown as `int` may actually be a float truncated for display — scan both types.
- Entity list entries move between sessions; never cache entity addresses, always re-walk the container.
- Writing to the entity list itself (not fields) corrupts the container and crashes the game.

## Verification (MANDATORY)

1. **Fresh-session reproduce**: restart the game and the whole pipeline (scan → resolve → edit/inject → read entity list) from scratch; raw output (scan count, resolved chain, entity HP readouts) must match the prior session's behavior.
2. **Negative control**: run the same scan against a non-target process (e.g. notepad) — it must return no valid match; the AOB signature must match exactly once in the target module (or a provably small, stable set); a wrong-entity write must not affect the player's own HP.
3. **Artifact check**: after applying edits, wait 60s and re-scan / re-read — values must still reflect the cheat (not silently reverted by the server or AC), injected code must still be at its address, and no new crash logs or AC popups appear.
4. **Verdict**: state CONFIRMED only if all three pass in the same session; otherwise REJECTED with the failing step.

## Handoff

- anticheat blocks usermode access or strips handles → anti-reversing-bypass for anti-debug / integrity-check neutralization.
- need code caves, ROP, or deeper memory-corruption technique → heap-exploitation-basics, rop-techniques.
- goal is license/DRM cracking rather than game internals → binary-cracking.
