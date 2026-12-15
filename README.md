# AI Hacker Skills — 101 Security Skills for AI Agents
 
![License](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-lightgrey)
![Skills](https://img.shields.io/badge/skills-100-orange)
![Format](https://img.shields.io/badge/format-Markdown-lightgrey)
 
**Compatible with:**
 
![Claude](https://img.shields.io/badge/Claude-D97757?logo=claude&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-412991?logo=openai&logoColor=white)
![Cursor](https://img.shields.io/badge/Cursor-000000?logo=cursor&logoColor=white)
![Windsurf](https://img.shields.io/badge/Windsurf-00B4AB?logoColor=white)
 
AI agent lu asal declare vuln tanpa reproduksi? Report ketolak karena false positive? Ini kumpulan `SKILL.md` buat security testing end-to-end — recon → exploit → lapor — yang maksa agent lu verifikasi dulu sebelum klaim temuan. Plain markdown, prosedur bernomor, tinggal copy-paste ke agent apa pun.
 
## Daftar Skill (101)
 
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
| `skills/ssrf-cloud-deepdive` | SSRF ke cloud metadata (169.254.169.254), bypass filter, chaining ke RCE/data exfil |
| `skills/xss-deepdive` | XSS lanjutan: DOM clobbering, CSP bypass, mXSS, sink tracing, gadget chaining ke ATO |
| `skills/sqli-deepdive` | SQLi/NoSQL: blind boolean/time/OOB, WAF bypass encoding, second-order, xp_cmdshell ke RCE |
| `skills/auth-bypass` | OAuth/OIDC misconfig, reset poisoning, JWT confusion, MFA bypass, SAML, pre-ATO |
| `skills/container-escape` | Docker/K8s escape: capabilities, socket mount, service-account RBAC, kubelet 10250, runtime CVE |
| `skills/websocket-realtime` | CSWSH, origin bypass, frame tampering, pub/sub topic abuse, SSE |
| `skills/pdf-export-attacks` | SSRF via PDF/image converter, file:// read, headless-chrome auth reuse, ImageMagick/SVG XXE |
| `skills/rce-anything` | RCE end-to-end: command injection, SSTI, EL, webshell upload chain, LFI/SSRF-to-RCE, CVE fingerprinting |
| `skills/race-condition` | TOCTOU & limit overrun: payment double-spend, coupon reuse, OTP brute |
| `skills/deserialization` | Java/PHP/.NET insecure deserialization → RCE (ysoserial, POP chain, ViewState) |
| `skills/graphql-deepdive` | GraphQL: introspection abuse, batching/alias overload, mutation IDOR |
| `skills/cicd-pipeline-sec` | GitHub Actions/GitLab CI misconfig, workflow injection, secret leakage, runner abuse |
| `skills/dependency-supply-chain` | Typosquatting, dependency confusion, malicious package detection |
| `skills/duplicate-triage` | Cek Hacktivity & public disclosure sebelum submit biar gak kena duplicate |
| `skills/llm-app-pentest` | Prompt injection, jailbreak, RAG leakage, tool abuse di app LLM |
| `skills/mobile-app-api` | Intersepsi API app mobile: Frida + Burp, SSL pinning bypass, signature forging |
| `skills/aws-privilege-escalation` | AWS IAM privesc: sts get-caller-identity, PassRole, AssumeRole chain, attach policy, codebuild/glue, metadata creds, S3 enum, Pacu/pmapper |
| `skills/active-directory-lab` | AD: Kerberoasting, AS-REP, BloodHound, delegation abuse, ntlmrelayx, secretsdump |
| `skills/http-request-smuggling` | CL.TE/TE.CL/TE.TE detection, H2 desync, request queue theft, cache poisoning |
| `skills/xxe-deepdive` | OOB exfil via FTP/DNS, blind XXE di DOCX/XLSX/SVG, php wrappers, XXE-to-RCE chain |
| `skills/subdomain-takeover` | Dangling CNAME per-provider fingerprint (S3/Heroku/Azure/CF/GH), claim proof, nuclei + manual |
| `skills/prototype-pollution` | Client/server prototype pollution, gadget chaining ke RCE/XSS, class pollution |
| `skills/cors-misconfig` | Origin reflection, null origin, suffix/prefix bypass, credentialed data theft chain |
| `skills/host-header-attacks` | Reset poisoning, routing bypass, duplicate Host, cache key confusion, Host-based SSRF |
| `skills/cache-poisoning` | Web cache poisoning/deception, Param Miner, unkeyed headers, per-CDN behavior |
| `skills/file-upload-deepdive` | Per-stack upload bypass (nginx/Apache/IIS/PHP), polyglot, metadata, AV race |
| `skills/rate-limit-bypass` | Header trust, keying analysis, method/content-type switch, throughput proof buat triager |
| `skills/saml-oidc-deepdive` | XSW 1-8, WS-Attacker/SAML Raider, XXE di assertion, SLO abuse, RelayState, OIDC aud/azp |
| `skills/jwt-deepdive` | kid injection deep, jku/x5u/JWKS, cracking strategy (hashcat 16500), jti/iat claims, jwt_tool |
| `skills/oauth-device-flow-abuse` | Device-code phishing, polling race, consent confusion, cross-device takeover |
| `skills/session-management-deepdive` | Token entropy, invalidation matrix, cookie Domain scope, refresh token family |
| `skills/mfa-bypass-advanced` | Backup-code math, push fatigue, OTP/TOTP replay, state machine, step-up gaps |
| `skills/account-recovery-abuse` | OTP logic, recovery code entropy, change-then-recover race, support-assisted gaps |
| `skills/password-reset-poisoning` | Header matrix (Host/XFP/XOU), token entropy math, reset-of-reset, mass reset |
| `skills/sso-token-confusion` | Cross-IdP replay, audience confusion, IdP-initiated SAML, RFC 8693 exchange abuse |
| `skills/oauth-pre-account-takeover` | Email-merge race, pre-occupy slot, verify ordering, login CSRF chain |
| `skills/webauthn-passkey-attacks` | RP ID binding, origin/attestation bypass, UV flag, signCount clone, downgrade |
| `skills/linux-privesc-deepdive` | SUID/GTFOBins, sudo misconfig, cron wildcard, capabilities, kernel CVE |
| `skills/windows-privesc-deepdive` | Service misconfig, UAC bypass, Potato family, DLL hijack, LAPS |
| `skills/kerberos-attacks` | Golden/silver ticket, RBCD/S4U delegation, pass-the-ticket |
| `skills/adcs-attacks` | ESC1-8, certipy, shadow credentials, relay ke certsrv, DCSync via cert |
| `skills/database-exploitation` | Default creds per engine, UDF/xp_cmdshell/COPY RCE, Redis write, lateral creds |
| `skills/backup-artifacts-hunting` | .git/.env/.svn/.swp/.bak, git-dumper, dump parsing, cloud storage dumps |
| `skills/ssh-misconfig` | ssh-audit, AuthorizedKeysFile abuse, agent hijack, command= escape, key hunting |
| `skills/vpn-pivot-advanced` | OpenVPN/WireGuard misconfig, split-tunnel route/DNS leak, cert extraction |
| `skills/proxychains-socks-mastery` | Multi-hop socks, reverse chisel, DNS through tunnel, tool compatibility |
| `skills/network-sniffing-lab` | Capture placement, BPF, ARP spoof, cred extraction, mitmproxy TLS |
| `skills/firewall-evation-basics` | Nmap evasion: fragmentation, decoys, source-port, idle scan, IPv6 blind spot |
| `skills/azure-privilege-escalation` | Graph API abuse, managed identity token, role self-elevation, ROADrecon |
| `skills/gcp-misconfig` | SA impersonation/actAs, metadata 0.0.0.0, GCS allUsers, GKE workload identity |
| `skills/cloud-metadata-deepdive` | IMDSv2 bypass, GCP 0.0.0.0, Azure MSI chain, multi-provider wire format |
| `skills/kubernetes-rbac-abuse` | Escalation verb matrix, nodes/proxy, admission gaps, etcd path |
| `skills/terraform-state-abuse` | State secrets, backend misconfig, plan injection, workspace separation |
| `skills/serverless-abuse` | Function URL/auth gaps, event tampering, cold-start leaks, cost impact |
| `skills/cloud-storage-exploitation` | Bucket enum + policy matrix, SAS abuse, bucket takeover, object recovery |
| `skills/ios-advanced-reversing` | IPA unpack, Frida, ObjC hook, keychain dump, repack+re-sign, pinning bypass |
| `skills/android-keystore-abuse` | KeyStore extraction, attestation gap, SQLCipher key, biometric bypass |
| `skills/electron-app-hacking` | asar unpack, IPC abuse, webview config, updater hijack, fuses/CVE |
| `skills/browser-extension-hacking` | CRX unpack, manifest review, content script exfil, message flaws, MV2/MV3 |
| `skills/react-native-flutter-deepdive` | Hermes/JSC decompile, Dart snapshot, AsyncStorage, Flutter pinning bypass |
| `skills/dotnet-reversing` | ILSpy/dnSpy, ConfuserEx deobf, string decrypt, serialization gadget |
| `skills/go-binary-analysis` | pclntab symbol recovery, GoReSym, Go noise, embed.FS assets |
| `skills/rust-binary-analysis` | v0 mangling, monomorphization noise, musl static, serde reconstruction |
| `skills/heap-exploitation-basics` | UAF, tcache poisoning, safe-linking, house-of-* per glibc version |
| `skills/rop-techniques` | ROPgadget, ret2libc/SROP/ret2csu, movaps alignment, seccomp chains |
| `skills/fuzzing-methodology` | AFL++/libFuzzer harness, sanitizer pairing, crash triage, protocol fuzz |
| `skills/ghidra-decompiler-mastery` | Scripting, headless analyzeHeadless, type recovery, FID/FLIRT |
| `skills/patch-diffing` | BinDiff/Diaphora, root-cause derivation, 1-day scaffolding |
| `skills/agent-tool-abuse` | MCP injection, function-call result steering, memory poisoning |
| `skills/rag-pipeline-attacks` | Document poisoning, retrieval hijack, tenant leakage, citation bypass |
| `skills/adversarial-ml-basics` | Model extraction, evasion, membership inference, ART tooling |
| `skills/jailbreak-methodology` | Technique taxonomy, defense layers, marker-based eval harness |
| `skills/voice-cloning-deepfake-attacks` | Cloning pipeline, detector benchmarking, liveness gaps |
| `skills/quantum-crypto-awareness` | PQC migration audit, hybrid KEX probe, HNDL framing |
| `skills/crypto-attacks` | Padding oracle, length extension, ECB/CBC bit-flip, weak PRNG |
| `skills/threat-modeling` | STRIDE/LINDDUN, DFD, attack tree, gap analysis, prioritization |
| `skills/security-contact-discovery` | security.txt (RFC 9116), CSIRT/PSIRT mapping, abuse@ WHOIS, route card, disclosure routing |
| `skills/crlf-injection` | Header injection, response splitting, log poisoning, Set-Cookie fixation |
| `skills/csp-bypass-advanced` | Nonce hijack, strict-dynamic loaders, trusted-types gaps, directive matrix |
| `skills/idor-methodology` | ID inventory, UUID/hashid decode, two-account diffing, tenant chain |
| `skills/swagger-openapi-automation` | Spec discovery, auth comparison, schema abuse, schemathesis probing |
| `skills/waf-evasion-methodology` | Fingerprinting, parser-chain obfuscation, HTTP-layer divergence |
| `skills/web-cache-deception` | Path confusion variants, cacheability analysis, 3-phase attack chain |
| `skills/report-writing-mastery` | CVSS justification, triage-proof structure, appeal templates, metrics |
## Pipeline: recon → exploit nyambung
 
Skill-skill ini dirancang nyambung, bukan dipake lepas-lepasan. Contoh alur nyata:
 
```
bug-bounty-recon   → nemu subdomain + endpoint API baru
        ↓ (notes "verified" jadi handoff)
api-hacking        → test JWT abuse & mass assignment di endpoint tadi
        ↓ (temuan CONFIRMED jadi handoff)
bug-bounty-reporting → tulis report + CVSS scoring
```
 
Section **Handoff** di tiap skill langsung nunjuk skill berikutnya (`recon-passive` → `web-exploitation` → `api-hacking` → `cloud-sec` → `network-pivot` → `password-attacks` → dst.). Fase exploit mulai dari hasil yang udah diverifikasi, bukan dari nol.
 
## Fitur utama: Re-Validation Loop
 
Agent AI gampang "halu" nemu vuln padahal cuma cache artifact atau token expired. Tiap skill punya section **Verification (MANDATORY)** yang maksa:
 
1. **Reproduksi dari nol** — ulang request/command di sesi baru, kutip raw output (output UI tool gak dihitung).
2. **Negative control** — uji kondisi "seharusnya aman" buat buktiin temuan bukan false positive.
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
 
**Tips:** jangan pasang SEMUA skill sekaligus di system prompt (makan token) — pasang yang relevan dengan task, atau gabung max 3-4 skill.
 
## License
 
[CC BY-NC-SA 4.0](LICENSE.md) — bebas dipake, dimodif, dan di-share (dengan kredit), **tapi dilarang dijual atau dipakai komersial**. Lihat [LICENSE.md](LICENSE.md) buat detail lengkap.
 


Lihat `README_matrix.md` untuk skill matrix per attack phase, dan `graph.json` untuk skill chaining graph.
