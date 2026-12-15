---
name: firmware-iot
description: "IoT/firmware analysis: binwalk extraction, UART, hardcoded creds, CVEs."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [iot, firmware, binwalk, embedded]
    related_skills: [mobile-reversing, infra-pentest, malware-analysis]
---

# Firmware / IoT Skill

## When to Use
- Analyzing device firmware images (router, camera, IoT gadgets) from a vendor's download page, bug bounty program, or IoT CTF challenges.

## Procedure
1. **Acquire & fingerprint**: download the official firmware image; `file` it, note format (TRX, U-Boot, SquashFS inside, encrypted container?). Compute hashes. Check known CVE databases for the exact device/model + firmware version. *Done = `firmware_notes.md` with version + known-CVE list.*
2. **Extract**: `binwalk -Me image.bin` (recursive extraction). If binwalk finds nothing: check magic bytes manually (`hexdump -C | head`), try `unsquashfs` directly with the right offset, or the image is encrypted → find the decryption routine in the bootloader/SDK (vendor GPL dumps on their website are gold). *Check = `sqashfs-root/` or similar filesystem tree exists.*
3. **Filesystem sweep (the money step)**:
   - Hardcoded creds: grep `etc/shadow`, `etc/passwd`, and whole tree for `password|passwd|admin|root` — then TEST each candidate credential against the live device (own device) via its web UI/SSH.
   - Crypto keys: private keys (`*.pem`, `*.key`), hardcoded WPA secrets, SSH host keys baked into every shipped device.
   - Services: `/etc/init.d/` + `rcS` for what starts on boot (telnet, debug shells, undocumented daemons).
   - Web stack: `/www/` or `/home/httpd/` — CGI binaries and PHP/JS often have authless endpoints (run `web-exploitation` logic against them).
   - *Done = findings list with file paths quoted.*
4. **Binary triage**: busybox-based binaries — run `strings` + cross-reference; for suspicious daemons, decompile in Ghidra and trace the web request handlers (`websGetVar`-style input parsing = classic overflow sites). Match functions against known CVE patches to see whether the shipped build still has the bug.
5. **Hardware interface (on your own device)**: open the case, find UART pads (4 pins: VCC, GND, TX, RX — measure with multimeter), attach a USB-TTL adapter at 115200 baud (`screen /dev/ttyUSB0 115200`), and look for bootloader access (U-Boot interrupt) or a root shell without login. SPI flash chips can be dumped with a clip + `flashrom` for offline analysis.
6. *Done = `iot_report.md`: findings, affected firmware version, proof quotes.*

## Verification (MANDATORY)
1. Every hardcoded credential claim verified against the shipped filesystem path (file + line quoted) AND, when a live device is available, one successful login attempt quoted.
2. "Vulnerable to CVE-X" claims: the vulnerable code path must be located in the extracted binary (function/offset) — version-string-only matches stay `candidate`.
3. Extracted filesystem re-checked: `binwalk -Me` output quirks (false positives, partial extraction) vs actual mounted structure — quote the directory listing.
4. Tag `CONFIRMED` / `REJECTED` in notes.

## Pitfalls
- SquashFS images made with non-standard block size/offsets fail plain extraction — pass `-o <offset>` or try `sasquatch` (handles vendor-mangled SquashFS).
- Grep the extracted tree with `search_files`-style tooling, not `grep -r` on the raw image — binary blobs bury plaintext.
- Vendor firmware download pages serve "encrypted upgrades" for some models; check the vendor's GPL/source portal before assuming the image is unpackable.
- UART RX/TX swapped = garbage output — swap the wires before blaming the device; wrong baud rates also garble text (try 9600/57600 too).

## Handoff
- Hardcoded creds found → `skills/password-attacks`.
- Web UI on device → `skills/web-exploitation`.
- Update mechanism → `skills/dependency-supply-chain`.
