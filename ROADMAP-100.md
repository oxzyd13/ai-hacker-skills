# ROADMAP — 100 Skills (Master Plan)

> Target: 100 skill di repo `oxzyd13/ai-hacker-skills`
> Status per HEAD — **101 skill terpasang** ✅ + AGENT_CONDUCT.md (conduct rules) + graph.json + scripts
> Format standar setiap skill: `When to Use` + `Procedure` (4–6 langkah, tiap langkah ada *Check:*) + `Pitfalls` + `Verification (MANDATORY)` + `Handoff`. Minimum ~4KB — skill tipis = gak kepakai agent.

---

## ✅ EXISTING — 33 skill (done)

### Recon & OSINT
- [x] **recon-passive** — Passive recon and attack-surface mapping.
- [x] **osint-deepdive** — Deep OSINT: domains, breach data, people, social pivots.

### Bounty Workflow
- [x] **bug-bounty-recon** — Hunting a bug bounty program: passive recon first.
- [x] **bug-bounty-reporting** — Writing or appealing bug bounty reports.
- [x] **duplicate-triage** — Checking findings for duplicates before reporting.

### Web & API
- [x] **web-exploitation** — XSS, SQLi, IDOR, SSRF di web app in-scope.
- [x] **api-hacking** — REST/GraphQL auth & logic flaws.
- [x] **xss-deepdive** — DOM clobbering, CSP bypass, mXSS.
- [x] **sqli-deepdive** — Blind/OOB, WAF bypass, second-order, NoSQL.
- [x] **graphql-deepdive** — Introspection, batching bypass, IDOR, DoS.
- [x] **websocket-realtime** — CSWSH, origin bypass, topic abuse.
- [x] **pdf-export-attacks** — SSRF, local file read, RCE via converter.
- [x] **race-condition** — TOCTOU payments, coupons, quota.
- [x] **rce-anything** — SSTI, webshell, upload, LFI, known CVEs.
- [x] **ssrf-cloud-deepdive** — Cloud metadata, filter bypass, RCE chaining.
- [x] **deserialization** — Java gadgets, PHP POP, .NET.

### Auth
- [x] **auth-bypass** — OAuth, SAML, reset poisoning, JWT confusion.

### Infra & Cloud
- [x] **infra-pentest** — Lab pentest: enumeration, misconfigs, privesc.
- [x] **cloud-sec** — S3/Azure/GCP buckets, metadata SSRF, IAM.
- [x] **container-escape** — Docker/K8s escape: privileged, socket mount, capabilities.
- [x] **network-pivot** — SSH/chisel/socat tunnels, proxychains.
- [x] **cicd-pipeline-sec** — GitHub Actions/GitLab CI misconfig, secrets.

### Mobile
- [x] **mobile-reversing** — APK/IPA unpack, secrets, endpoints.
- [x] **mobile-app-api** — Frida/Burp, pinning bypass.

### Misc
- [x] **ctf-playbook** — Web, crypto, pwn, reverse, forensics.
- [x] **password-attacks** — Hash cracking & credential testing (owned lab).
- [x] **wireless-attacks** — WiFi handshakes, WPA cracking, evil twin.
- [x] **web3-smart-contract** — Reentrancy, overflow, flash loans.
- [x] **malware-analysis** — Unpacking, sandbox behavior, YARA.
- [x] **firmware-iot** — Binwalk, UART, hardcoded creds.
- [x] **burp-automation** — Burp Suite & mitmproxy workflows.
- [x] **dependency-supply-chain** — Typosquatting, dep confusion, poisoning.
- [x] **llm-app-pentest** — Prompt injection, RAG leakage.

---

## 🆕 NEW — 67 skill (todo)

> ⭐ = prioritas batch pertama (paling dicari, belum ke-cover skill manapun)

### Web & API (15) → jadi 48
- [x] **subdomain-takeover** — CNAME dangling (S3/Heroku/Azure/CF/GH Pages), DNS rebinding, wildcard cert abuse.
- [x] **xxe-deepdive** — OOB exfil via FTP/DNS, blind XXE di DOCX/XLSX upload, PHP wrapper chains, jar parsing.
- [x] **prototype-pollution** — Client & server-side (merge libs, Express), gadget → RCE/XSS.
- [x] **cors-misconfig** — Origin reflection, null origin, credentialed CORS chaining ke data theft.
- [x] **http-request-smuggling** — CL.TE, TE.CL, HTTP/2 downgrade, desync → cache poisoning/RCE.
- [x] **host-header-attacks** — Routing bypass, reset poisoning detail, cache key confusion.
- [x] **cache-poisoning** — Web cache poisoning/deception (Akamai/Cloudflare behaviors), header key mismatches.
- [x] **file-upload-deepdive** — Per-stack bypass (nginx/IIS/Apache), polyglot, metadata, .htaccess/web.config.
- [x] **idor-methodology** — ID enumeration, GUID prediction, role chain, bulk testing.
- [x] **rate-limit-bypass** — IP rotation, X-Forwarded-For trust, endpoint tricks + cara buktiin ke triager.
- [x] **csp-bypass-advanced** — Khusus CSP: nonce hijack, strict-dynamic abuse, trusted types gaps.
- [x] **waf-evasion-methodology** — General (bukan cuma SQLi): fingerprinting, payload obfuscation, chunked/unicode tricks.
- [x] **swagger-openapi-automation** — Parse OpenAPI docs jadi test plan otomatis, pairing dengan `api-hacking`.
- [x] **web-cache-deception** — Path confusion tricks (`.css`/`;`/url-encoded), sensitive data caching.
- [x] **crlf-injection** — Header injection, log injection, response splitting.

### Auth & Identity (10) → 58
- [x] **saml-oidc-deepdive** — XML signature wrapping, XXE di SAML, SLO abuse, RelayState injection.
- [x] **jwt-deepdive** — Kid injection, jku/x5u, rotating keys, secret cracking strategy.
- [x] **oauth-device-flow-abuse** — Device code phishing, polling races, cross-device takeovers.
- [x] **session-management-deepdive** — Fixation, invalidation gaps, concurrent sessions, token rotation.
- [x] **mfa-bypass-advanced** — Backup code brute, skip params, remember-device pre-set, push fatigue.
- [x] **account-recovery-abuse** — Security questions, OTP logic, recovery code brute.
- [x] **password-reset-poisoning** — Standalone deep dive: host header, token entropy, mass reset.
- [x] **sso-token-confusion** — Cross-IdP token replay, audience confusion, IdP-initiated flow abuse.
- [x] **oauth-pre-account-takeover** — Email-verification merge races, signup/verify ordering flaws.
- [x] **webauthn-passkey-attacks** — Origin binding edge cases, attestation bypass (fresh area, jarang di-research).

### Infra & Privesc (12) → 70
- [x] **active-directory-lab** — Kerberoasting, AS-REP roast, BloodHound, relay. *Paling laris di sisi lab.*
- [x] **linux-privesc-deepdive** — SUID, sudo misconfig, cron, capabilities, LD_PRELOAD.
- [x] **windows-privesc-deepdive** — Service misconfig, UAC bypass, AlwaysInstallElevated, token impersonation.
- [x] **kerberos-attacks** — Golden/silver ticket, delegation abuse, AS-REP details.
- [x] **adcs-attacks** — Certificate Authority: ESC1–ESC8.
- [x] **database-exploitation** — Default creds, UDF RCE, lateral DB → host.
- [x] **backup-artifacts-hunting** — .git exposure, .env, backup dumps, wordlist strategy.
- [x] **ssh-misconfig** — Weak algos, authorized_keys abuse, agent forwarding, tunnel tricks.
- [x] **vpn-pivot-advanced** — OpenVPN/WireGuard abuse, split-tunnel attacks, lanjutan `network-pivot`.
- [x] **proxychains-socks-mastery** — Multi-hop chains, dynamic/static/reverse socks, DNS through tunnels.
- [x] **network-sniffing-lab** — tcpdump/wireshark, ARP spoof, traffic analysis (lab-safe).
- [x] **firewall-evation-basics** — Nmap evasion, fragmentation, decoys, timing.

### Cloud (8) → 78
- [x] **aws-privilege-escalation** — Policy confusion, role chaining, sts tricks.
- [x] **azure-privilege-escalation** — Graph API abuse, managed identity, role assignments.
- [x] **gcp-misconfig** — Service account impersonation, token scopes, IAM gaps.
- [x] **cloud-metadata-deepdive** — Metadata v2 (GCP/Azure/Alibaba), IMDSv2 bypass attempts, IAM escalate chain.
- [x] **kubernetes-rbac-abuse** — RBAC escalation paths, node/proxy permissions, admission bypass.
- [x] **terraform-state-abuse** — State file secrets, remote backend misconfig, plan injection.
- [x] **serverless-abuse** — Lambda, SQS, API Gateway logic flaws, event source tampering.
- [x] **cloud-storage-exploitation** — S3/GCS/Azure bucket enumeration, policies, takeover.

### Mobile & Desktop (5) → 83
- [x] **ios-advanced-reversing** — Frida iOS, ObjC runtime hook, IPA repack, keychain dump.
- [x] **android-keystore-abuse** — KeyStore extraction, attestation gaps, encrypted storage bypass.
- [x] **electron-app-hacking** — nodeIntegration, preload injection, asar unpacking.
- [x] **browser-extension-hacking** — Content script abuse, chrome.storage, permission misconfig, extension XSS.
- [x] **react-native-flutter-deepdive** — Hermes/JSC bundle inspection, Flutter snapshot analysis.

### Binary & Exploit Dev (8) → 91
- [x] **dotnet-reversing** — ILSpy/dnSpy, ConfuserEx deobfuscation, .NET serialization chaining ke `deserialization`.
- [x] **go-binary-analysis** — Struktur binary Go, IDA/Ghidra tips spesifik Go, symbol recovery.
- [x] **rust-binary-analysis** — Panics, monomorphization noise, decompiling strategy.
- [x] **heap-exploitation-basics** — UAF, tcache poisoning (lab-safe).
- [x] **rop-techniques** — Gadget hunting, chain building, ROPgadget workflow.
- [x] **fuzzing-methodology** — AFL++, libFuzzer, coverage-guided strategy general.
- [x] **ghidra-decompiler-mastery** — Scripting, type recovery, cross-ref workflow.
- [x] **patch-diffing** — 1-day hunting via bin-diff (BinDiff/Diaphora), patch analysis.

### AI & Emerging (6) → 97
- [x] **agent-tool-abuse** — MCP abuse, function calling injection, memory poisoning (lanjutan `llm-app-pentest`).
- [x] **rag-pipeline-attacks** — Document poisoning, embedding confusion, retrieval hijack.
- [x] **adversarial-ml-basics** — Model extraction, data poisoning, evasion (lightweight, buat bounty ML).
- [x] **jailbreak-methodology** — Cross-model technique catalog, defense analysis.
- [x] **voice-cloning-deepfake-attacks** — Defense + lab demo.
- [x] **quantum-crypto-awareness** — Ringan, ke depan (post-quantum migration impact).

### Misc / Workflow (3) → 100
- [x] **crypto-attacks** — Padding oracle, hash length extension, chaining ke `password-attacks`.
- [x] **threat-modeling** — STRIDE/LINDDUN playbook, gap vs pentest skills.
- [x] **report-writing-mastery** — Severity justification, CVSS, negotiation dengan triager.

---

## 🛠️ FITUR NON-SKILL (biar jadi sistem, bukan cuma koleksi)


> Trio killer feature (prioritas): **scripts per skill + graph.json + tests/** → bikin repo agent-ready dan self-verifying.

- [ ] ⭐ **`scripts/` per skill** — Helper siap pakai (`xss-deepdive/scripts/dom_sink_grep.sh`, `sqli-deepdive/scripts/tamper_list_gen.py`). Agent & manusia sama-sama terbantu.
- [ ] ⭐ **`graph.json`** — Skill graph: mapping skill A → skill B + kondisi (`rce-anything → infra-pentest after shell`). Agent bisa auto-chain → skill jadi workflow.
- [ ] **`payloads/` global** — Wordlist/vectors bersama (xss, sqli tamper, graphql probes). Satu tempat, jangan duplikat antar skill.
- [ ] **`templates/`** — `report-template.md`, `notes-template.md` biar output semua agent konsisten.
- [ ] **`tests/` per skill** — Check otomatis (pytest/bash) yang agent bisa jalankan untuk verify skill masih valid → repo ter-verifikasi otomatis, level di atas koleksi lain.
- [ ] **`CHANGELOG.md`** — Track perubahan antar update (sekarang cuma keliatan di git log).
- [ ] **Versioning konsisten** — Frontmatter `version:` harus dinaikkan tiap skill berubah (penting buat agent yang reinstall selektif).
- [ ] **README matrix** — Tabel skill → attack phase → tools → MITRE/OWASP mapping. Cepat untuk agent milih skill + bagus buat discoverability GitHub.
- [ ] **Tags konsisten** — Standarkan `tags:` jadi domain-based: `web` / `cloud` / `mobile` / `ai` / `infra` / `binary` / `misc` (jangan campur "security"/"skills") → agent bisa filter programatik.

---

## 📅 Pacing & Tips

- **Jangan 67 sekaligus.** Bagi jadi batch 5–8 skill per minggu, mulai dari yang ⭐.
- **Batch 1 (rekomendasi):** active-directory-lab, http-request-smuggling, aws-privilege-escalation, xxe-deepdive, subdomain-takeover.
- Skill < 3KB biasanya cuma info umum → agent bakal skip. Standar minimum: When to Use + Procedure 4–6 langkah + Pitfalls + Verification + Handoff.
- Skill "deepdive" harus **beneran lebih dalam** dari induknya (misal `jwt-deepdive` vs `auth-bypass`) — jangan copy-paste ganti judul; agent yang load dua-duanya bakal notice duplikat.
- Jaga `related_skills` cross-link konsisten → itu yang bikin agent auto-chain.

---

*Progress tracker: centang `[x]` tiap skill selesai. Update baris "33/100" di atas tiap milestone.*
