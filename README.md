# AI Hacker Skills

Kumpulan SKILL.md untuk AI agent — security testing end-to-end: recon → exploit → lapor. Format skill Hermes Agent, kompatibel dengan pola umum agentic skills lain (plain markdown, prosedur bernomor).

## Daftar Skill (17)

| Skill | Isi |
|---|---|
| `skills/recon-passive` | Recon pasif: crt.sh, TLS SAN, mining arsip & live JS, OSINT, scope discipline |
| `skills/web-exploitation` | IDOR, XSS, SQLi, SSRF, file upload — playbook testing aktif dengan negative control |
| `skills/api-hacking` | REST/GraphQL API: JWT abuse, mass assignment, NoSQL injection, WebSocket |
| `skills/infra-pentest` | Enumerasi nmap, triage service, privesc Linux/Windows di lab |
| `skills/mobile-reversing` | APK unpacking, jadx, Frida bypass (root/pinning), Firebase misconfig |
| `skills/cloud-sec` | S3/GCS/Azure blob misconfig, metadata SSRF, IAM escalation path |
| `skills/osint-deepdive` | Passive DNS, subdomain takeover, breach/repo secrets, CTF OSINT |
| `skills/ctf-playbook` | Strategi per-kategori CTF: web, crypto, pwn, reverse, forensics |
| `skills/bug-bounty-recon` | Recon khusus bug bounty: program brief, arsip JS, API mapping |
| `skills/password-attacks` | Hash cracking (hashcat/john), mask attack, wordlist engineering, lockout check |
| `skills/network-pivot` | Pivoting via SSH -D, chisel, socat, proxychains, nested tunnel |
| `skills/wireless-attacks` | Monitor mode, capture & crack WPA handshake, evil twin, WPS |
| `skills/malware-analysis` | Static/dynamic triage, unpacking, sandbox behavior, config extraction, YARA |
| `skills/firmware-iot` | binwalk extraction, filesystem sweep (hardcoded creds), UART/SPI, CVE triage |
| `skills/burp-automation` | Burp Pro workflow: Repeater/Intruder/macros, Autorize IDOR, mitmproxy scripting |

## Fitur utama: Re-Validation Loop
Setiap skill punya section **Verification (MANDATORY)** yang memaksa AI:
1. **Reproduksi dari nol** — ulang request/command di sesi baru, kutip raw output (output UI tool gak dihitung).
2. **Negative control** — uji kondisi "seharusnya aman" untuk membuktikan temuan bukan false positive.
3. **Cek artifact** — cache CDN, cookie session, token expiring bisa bikin sukses palsu; re-run setelah 60 detik + re-login.
4. **Klasifikasi wajib** — tiap temuan ditandai `CONFIRMED (bukti dikutip)` atau `REJECTED (alasan)`. Rejected dihapus dari draft, bukan dihaluskan.

## Instalasi (Hermes Agent)
```bash
cp -r skills/<nama-skill> ~/.hermes/skills/
```
Session baru otomatis load skill-nya.

## Instalasi (agent lain)
SKILL.md ini plain markdown dengan prosedur bernomor — masukkan sebagai system prompt / project instruction sesuai framework yang dipakai.


