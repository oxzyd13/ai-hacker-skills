# AI Hacker Skills

Kumpulan SKILL.md untuk AI agent — security testing end-to-end: recon → exploit → lapor. Plain markdown, prosedur bernomor, gampang dipasang di AI agent mana pun.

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
| `skills/password-attacks` | Hash cracking (hashcat/john), mask attack, wordlist engineering, lockout check |
| `skills/network-pivot` | Pivoting via SSH -D, chisel, socat, proxychains, nested tunnel |
| `skills/wireless-attacks` | Monitor mode, capture & crack WPA handshake, evil twin, WPS |
| `skills/web3-smart-contract` | Audit Solidity: reentrancy, overflow, oracle, flash loan, PoC dengan Foundry |
| `skills/malware-analysis` | Static/dynamic triage, unpacking, sandbox behavior, config extraction, YARA |
| `skills/firmware-iot` | binwalk extraction, filesystem sweep (hardcoded creds), UART/SPI, CVE triage |
| `skills/burp-automation` | Burp Pro workflow: Repeater/Intruder/macros, Autorize IDOR, mitmproxy scripting |
| `skills/bug-bounty-recon` | Recon khusus bug bounty: program brief, arsip JS, API mapping |
| `skills/bug-bounty-reporting` | Menulis report bounty + CVSS scoring & severity negotiation |

## Pipeline: recon → exploit nyambung
Skill dirancang sebagai pipeline, bukan lepas-lepasan. `recon-passive` / `bug-bounty-recon` selesai → section **Handoff** di skill itu langsung nunjuk skill berikutnya (`web-exploitation` → `api-hacking` → `cloud-sec` → `network-pivot` → `password-attacks` → dst.), dengan notes file `verified` sebagai kontrak antar-fase — fase exploit mulai dari hasil verifikasi, gak mulai dari nol.

## Fitur utama: Re-Validation Loop
Setiap skill punya section **Verification (MANDATORY)** yang memaksa AI:
1. **Reproduksi dari nol** — ulang request/command di sesi baru, kutip raw output (output UI tool gak dihitung).
2. **Negative control** — uji kondisi "seharusnya aman" untuk membuktikan temuan bukan false positive.
3. **Cek artifact** — cache CDN, cookie session, token expiring bisa bikin sukses palsu; re-run setelah 60 detik + re-login.
4. **Klasifikasi wajib** — tiap temuan ditandai `CONFIRMED (bukti dikutip)` atau `REJECTED (alasan)`. Rejected dihapus dari draft, bukan dihaluskan.

## Instalasi

### Hermes Agent
```bash
git clone https://github.com/oxzyd13/ai-hacker-skills.git
cp -r ai-hacker-skills/skills/<nama-skill> ~/.hermes/skills/
```
Session baru otomatis load skill-nya. Pasang semuanya: `cp -r ai-hacker-skills/skills/* ~/.hermes/skills/`

### Claude (Claude Code / Desktop / API)
```bash
git clone https://github.com/oxzyd13/ai-hacker-skills.git
# Claude Code: taruh sebagai project instruction
cat ai-hacker-skills/skills/<nama-skill>/SKILL.md >> CLAUDE.md
# Claude Desktop / API: masukkan isi SKILL.md ke system prompt
```
Pasang beberapa skill sekaligus:
```bash
for s in ai-hacker-skills/skills/*/SKILL.md; do cat "$s" >> CLAUDE.md; echo -e "\n\n---\n\n" >> CLAUDE.md; done
```

### Cursor / Windsurf
```bash
git clone https://github.com/oxzyd13/ai-hacker-skills.git
cat ai-hacker-skills/skills/<nama-skill>/SKILL.md >> .cursorrules   # Cursor
cat ai-hacker-skills/skills/<nama-skill>/SKILL.md >> .windsurfrules # Windsurf
```

### OpenAI (GPTs / Assistants API)
- **Custom GPT**: Instructions → paste isi `SKILL.md` (per skill, atau gabung beberapa). Untuk knowledge files, upload SKILL.md sebagai file.
- **Assistants API**: append isi SKILL.md ke `instructions` assistant (per skill ±8KB, aman digabung 3-4 skill per assistant).

### Open Interpreter / agent CLI umum
```bash
git clone https://github.com/oxzyd13/ai-hacker-skills.git
# kebanyakan agent CLI punya flag system prompt / config file:
open-interpreter:  isi SKILL.md → ~/.config/open-interpreter/config.yaml (system_message)
aider:             cat skills/<nama>/SKILL.md >> CONVENTIONS.md
```

### Agent lain (pola umum)
Semua SKILL.md plain markdown — pola pemasangannya sama di framework mana pun:
1. Clone repo.
2. Ambil isi `skills/<nama-skill>/SKILL.md`.
3. Taruh sebagai system prompt / project rules / memory agent lu (CLAUDE.md, .cursorrules, AGENTS.md, custom instructions, dsb.).
4. Kalau agent lu support "skills" native (folder + frontmatter), tinggal copy folder skill-nya.

Tips: jangan pasang SEMUA skill sekaligus di system prompt (makan token) — pasang yang relevan dengan task, atau gabung max 3-4 skill.
