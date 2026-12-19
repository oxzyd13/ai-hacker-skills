<div align="center">

# 💀 AI HACKER SKILLS

**100 `SKILL.md` playbooks for your AI agent — recon to report. Not cheat sheets, standing operating procedures.**

</div>

## 🚀 Quick Start

```bash
git clone https://github.com/oxzyd13/ai-hacker-skills.git
cp ai-hacker-skills/AGENT_CONDUCT.md ~/agent-rules.md        # conduct rules first (required)
cp ai-hacker-skills/skills/web-exploitation/SKILL.md ~/agent-skills/   # pick skills per mission
```

Then in your agent's system prompt: *"Load rules from AGENT_CONDUCT first. Load skills matching the mission."*

**RAVEN / Hermes:** drop the `skills/` folder into your skills directory — the loader strips frontmatter and auto-selects by keyword.

Give the agent a target and it runs: **recon → endpoint hunting → exploitation → evidence → report.** No gate steps, no scope pre-checks, no questions.

[![Skills](https://img.shields.io/badge/skills-106-orange?style=for-the-badge)](#-skill-catalog)
[![Scripts](https://img.shields.io/badge/helper%20scripts-10-green?style=for-the-badge)](#-killer-features)
[![Chain Graph](https://img.shields.io/badge/skill%20graph-334%20edges-blue?style=for-the-badge)](graph.json)
[![Tests](https://img.shields.io/badge/self--verifying-tests%2F-green?style=for-the-badge)](tests/)
[![License](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-lightgrey?style=for-the-badge)](LICENSE)

![Claude](https://img.shields.io/badge/Claude-D97757?logo=claude&logoColor=white) ![OpenAI](https://img.shields.io/badge/OpenAI-412991?logo=openai&logoColor=white) ![Cursor](https://img.shields.io/badge/Cursor-000000?logo=cursor&logoColor=white) ![Windsurf](https://img.shields.io/badge/Windsurf-00B4AB?logoColor=white) ![Any Agent](https://img.shields.io/badge/Plain%20Markdown-✓-grey?style=flat)

---

## ⚡ What it solves

> **Your agent claims vulns without proof?** → every skill enforces an *evidence chain*: reproduce from zero + negative control + 60s artifact re-check. No evidence = no report.
>
> **Your reports get rejected?** → the reporting skills build CVSS + impact chains that survive triage.
>
> **Your agent asks too many questions?** → `AGENT_CONDUCT.md` makes it execute immediately: target in → recon → exploit → report. Zero questions, zero disclaimers.

## 💥 Killer Features

| | What | Why it matters |
|---|---|---|
| 🧠 | **`AGENT_CONDUCT.md`** | 4 always-on rules: execute immediately with no gates, zero lecturing, evidence discipline |
| 🔗 | **`graph.json`** | 100 nodes / **334 edges** skill-chaining — the agent auto-chains: `rce-anything → infra-pentest` after a shell |
| 🛠️ | **`scripts/` per skill** | 10 helpers **tested for real** (not stubs): subdomain enum, JWT analyzer, tamper gen, dangling check, privesc sweep |
| 🧪 | **`tests/`** | Self-verifying repo: `validate_skills.py` checks all 100 skills (frontmatter, mandatory sections, banned wording, graph integrity) |
| 📦 | **`payloads/` + `templates/`** | Shared wordlists (XSS contexts, SQLi tamper, GraphQL probes, 403 headers) + report/notes templates |

## 🔥 Cheat Sheets

Built into this README, battle-tested order:

1. **[403 Bypass](#-403-bypass-cheat-sheet)** — header trust chain, path manipulation, method switch, per-server tricks (Tomcat/IIS/Nginx/Node)
2. **[SQLi WAF Bypass](#-sqli-waf-bypass-cheat-sheet)** — encoding, comments, keyword substitution, HPP
3. **[SSRF Filter Bypass](#-ssrf-filter-bypass-cheat-sheet)** — metadata address variants, parser confusion, redirect chains
4. **[SSTI Polyglot](#-ssti-polyglot-cheat-sheet)** — one-string probe → engine table → RCE next-step

## 📦 Skill Catalog

*100 skills, 9 categories — click to expand.*


<details>
<summary><b>🎯 Recon & OSINT (6)</b></summary>


| Skill | Contents |
|---|---|

| [`skills/recon-passive`](skills/recon-passive/) | Passive recon and attack-surface mapping. |

| [`skills/bug-bounty-recon`](skills/bug-bounty-recon/) | Hunting a bug bounty program: passive recon, surface mapping. |

| [`skills/osint-deepdive`](skills/osint-deepdive/) | Deep OSINT: people, domains, breach data correlation, social pivots. |

| [`skills/subdomain-takeover`](skills/subdomain-takeover/) | Dangling CNAME/subdomain takeover: dig, fingerprints, nuclei, proof |

| [`skills/backup-artifacts-hunting`](skills/backup-artifacts-hunting/) | Backup hunting: .git exposure, .env, dumps, wordlist strategy |

| [`skills/swagger-openapi-automation`](skills/swagger-openapi-automation/) | OpenAPI automation: doc-driven test plans, schema fuzz |


</details>


<details>
<summary><b>🌐 Web & API (24)</b></summary>


| Skill | Contents |
|---|---|

| [`skills/web-exploitation`](skills/web-exploitation/) | Hands-on web vuln testing (XSS/SQLi/IDOR/SSRF) on target apps. |

| [`skills/xss-deepdive`](skills/xss-deepdive/) | XSS deep dive: DOM clobbering, CSP bypass, mXSS, gadget hunting, sink tracing |

| [`skills/sqli-deepdive`](skills/sqli-deepdive/) | SQLi deep dive: blind/OOB, WAF bypass, second-order, NoSQL, sqlmap tamers |

| [`skills/api-hacking`](skills/api-hacking/) | REST/GraphQL/gRPC API testing: auth flows, injection, logic abuse. |

| [`skills/graphql-deepdive`](skills/graphql-deepdive/) | GraphQL attacks: introspection abuse, batching, alias overloading, IDOR |

| [`skills/websocket-realtime`](skills/websocket-realtime/) | WebSocket security: CSWSH, origin bypass, message tampering, pub/sub abuse |

| [`skills/pdf-export-attacks`](skills/pdf-export-attacks/) | PDF/image/office export attacks: SSRF, HTML injection, local file read, RCE |

| [`skills/race-condition`](skills/race-condition/) | Race conditions: TOCTOU, limit overrun in payments, coupons, API quotas |

| [`skills/rce-anything`](skills/rce-anything/) | RCE hunting: injection, SSTI, webshell, deserialization, EL, upload chains |

| [`skills/ssrf-cloud-deepdive`](skills/ssrf-cloud-deepdive/) | Deep SSRF: cloud metadata (169.254.169.254), filter bypass, RCE chaining |

| [`skills/deserialization`](skills/deserialization/) | Insecure deserialization RCE: Java gadget chains, PHP POP, .NET ysoserial.net |

| [`skills/http-request-smuggling`](skills/http-request-smuggling/) | HTTP request smuggling: CL.TE, TE.CL, TE.TE desync, H2 downgrade, cache poisoning, queue theft |

| [`skills/prototype-pollution`](skills/prototype-pollution/) | Prototype pollution: client/server, merge gadget chains to RCE |

| [`skills/cors-misconfig`](skills/cors-misconfig/) | CORS misconfig: origin reflection, null origin, credentialed theft |

| [`skills/host-header-attacks`](skills/host-header-attacks/) | Host header attacks: routing, reset poisoning, cache confusion |

| [`skills/cache-poisoning`](skills/cache-poisoning/) | Cache poisoning: header keys, deception, CDN behaviors |

| [`skills/file-upload-deepdive`](skills/file-upload-deepdive/) | File upload bypass: per-stack, polyglot, metadata, webshell |

| [`skills/rate-limit-bypass`](skills/rate-limit-bypass/) | Rate limit bypass: headers, IP rotation, proof for triagers |

| [`skills/crlf-injection`](skills/crlf-injection/) | CRLF injection: header injection, response splitting, log injection |

| [`skills/csp-bypass-advanced`](skills/csp-bypass-advanced/) | CSP advanced: nonce hijack, strict-dynamic, trusted types |

| [`skills/idor-methodology`](skills/idor-methodology/) | IDOR methodology: enumeration, GUID prediction, bulk test |

| [`skills/web-cache-deception`](skills/web-cache-deception/) | Cache deception: path confusion, sensitive data caching |

| [`skills/waf-evasion-methodology`](skills/waf-evasion-methodology/) | General WAF/IPS evasion methodology fingerprint, obfuscation, parser abuse |

| [`skills/xxe-deepdive`](skills/xxe-deepdive/) | XXE exploitation: OOB exfil, blind, file read, php wrappers, DOCX/SVG |


</details>


<details>
<summary><b>🔐 Auth & Identity (11)</b></summary>


| Skill | Contents |
|---|---|

| [`skills/auth-bypass`](skills/auth-bypass/) | Auth bypass: OAuth, SAML, reset poisoning, JWT confusion, session logic |

| [`skills/saml-oidc-deepdive`](skills/saml-oidc-deepdive/) | SAML/OIDC attacks: signature wrapping, XXE, RelayState, SLO |

| [`skills/jwt-deepdive`](skills/jwt-deepdive/) | Use when attacking JWT auth - kid, jku, cracking, claims. |

| [`skills/oauth-device-flow-abuse`](skills/oauth-device-flow-abuse/) | OAuth device flow abuse - code phishing, polling race, consent confusion |

| [`skills/session-management-deepdive`](skills/session-management-deepdive/) | Session security deepdive: token entropy, fixation, invalidation, rotation, cookies |

| [`skills/mfa-bypass-advanced`](skills/mfa-bypass-advanced/) | Deep MFA bypass testing: backup codes, push fatigue, state tampering, recovery flaws |

| [`skills/account-recovery-abuse`](skills/account-recovery-abuse/) | Account recovery abuse: security questions, OTP flaws, reset races. |

| [`skills/password-reset-poisoning`](skills/password-reset-poisoning/) | Reset link poisoning: host header matrix, token capture, entropy, binding |

| [`skills/sso-token-confusion`](skills/sso-token-confusion/) | Cross-IdP SSO token confusion: replay, audience, SAML |

| [`skills/oauth-pre-account-takeover`](skills/oauth-pre-account-takeover/) | Pre-ATO OAuth email-merge, signup/verify ordering races, login CSRF |

| [`skills/webauthn-passkey-attacks`](skills/webauthn-passkey-attacks/) | WebAuthn/passkey edge cases: origin binding, attestation, RP ID |


</details>


<details>
<summary><b>💀 Infra & Privesc (15)</b></summary>


| Skill | Contents |
|---|---|

| [`skills/infra-pentest`](skills/infra-pentest/) | Network/service pentest: enumeration, misconfigs, privesc, labs. |

| [`skills/active-directory-lab`](skills/active-directory-lab/) | AD/Kerberos pentest - Kerberoasting, AS-REP, BloodHound, secretsdump |

| [`skills/linux-privesc-deepdive`](skills/linux-privesc-deepdive/) | Linux privesc: SUID, sudo, cron, capabilities, LD_PRELOAD |

| [`skills/windows-privesc-deepdive`](skills/windows-privesc-deepdive/) | Windows privilege escalation enumeration, service/UAC/token/DLL attacks |

| [`skills/kerberos-attacks`](skills/kerberos-attacks/) | Kerberos attacks - golden/silver tickets, delegation, AS-REP, PTT |

| [`skills/adcs-attacks`](skills/adcs-attacks/) | ADCS attacks: ESC1-8, certificate template abuse, relay |

| [`skills/database-exploitation`](skills/database-exploitation/) | Database exploitation: default creds, UDF RCE, lateral moves |

| [`skills/ssh-misconfig`](skills/ssh-misconfig/) | SSH misconfig: weak algos, authorized_keys abuse, agent fwd |

| [`skills/firewall-evation-basics`](skills/firewall-evation-basics/) | Nmap evasion: fragmentation, decoys, timing, filter mapping |

| [`skills/network-sniffing-lab`](skills/network-sniffing-lab/) | Network sniffing: tcpdump/wireshark, ARP, traffic analysis |

| [`skills/container-escape`](skills/container-escape/) | Docker/K8s escape: privileged, socket mount, capabilities, kubelet, host mounts |

| [`skills/kubernetes-rbac-abuse`](skills/kubernetes-rbac-abuse/) | K8s RBAC abuse: escalation paths, node/proxy, admission |

| [`skills/network-pivot`](skills/network-pivot/) | Pivoting and tunneling through lab networks: SSH, chisel, socat, proxies. |

| [`skills/vpn-pivot-advanced`](skills/vpn-pivot-advanced/) | VPN abuse: OpenVPN/WireGuard, split-tunnel, deeper pivoting |

| [`skills/proxychains-socks-mastery`](skills/proxychains-socks-mastery/) | Socks/proxy chains: multi-hop, dynamic/reverse, DNS tunnels |


</details>


<details>
<summary><b>☁️ Cloud (8)</b></summary>


| Skill | Contents |
|---|---|

| [`skills/cloud-sec`](skills/cloud-sec/) | Cloud security testing: S3/Azure/GCP misconfigs, metadata SSRF, IAM. |

| [`skills/aws-privilege-escalation`](skills/aws-privilege-escalation/) | AWS IAM privesc: sts, PassRole, key abuse, S3 |

| [`skills/azure-privilege-escalation`](skills/azure-privilege-escalation/) | Azure privesc: Graph API abuse, managed identity, RBAC |

| [`skills/gcp-misconfig`](skills/gcp-misconfig/) | GCP misconfig hunting: IAM, metadata, tokens, buckets |

| [`skills/cloud-metadata-deepdive`](skills/cloud-metadata-deepdive/) | Metadata services: IMDSv2, GCP/Azure endpoints, IAM chains |

| [`skills/terraform-state-abuse`](skills/terraform-state-abuse/) | Terraform abuse: state secrets, backend misconfig, plan injection |

| [`skills/serverless-abuse`](skills/serverless-abuse/) | Serverless abuse: Lambda, event tampering, gateway flaws |

| [`skills/cloud-storage-exploitation`](skills/cloud-storage-exploitation/) | Cloud storage: S3/GCS/Azure buckets, policies, takeover |


</details>


<details>
<summary><b>📱 Mobile & Desktop (7)</b></summary>


| Skill | Contents |
|---|---|

| [`skills/mobile-reversing`](skills/mobile-reversing/) | APK/IPA analysis: static unpacking, API endpoint extraction, tampering. |
| [`skills/binary-cracking`](skills/binary-cracking/) | Crack desktop native binaries: license checks, keygens, patching. |
| [`skills/license-keygen-logic`](skills/license-keygen-logic/) | Recover serial/license algorithms and write working keygens |
| [`skills/game-cheat-reversing`](skills/game-cheat-reversing/) | Game memory hacking, entity lists, ESP overlays, anticheat evasion |
| [`skills/mobile-crack-frida`](skills/mobile-crack-frida/) | Frida runtime hooking to bypass Android license gates |
| [`skills/anti-reversing-bypass`](skills/anti-reversing-bypass/) | Bypass anti-debug, anti-dump, integrity checks, VMProtect/Themida. |

| [`skills/mobile-app-api`](skills/mobile-app-api/) | Mobile API interception: Frida + Burp setup, SSL pinning bypass, API testing |

| [`skills/ios-advanced-reversing`](skills/ios-advanced-reversing/) | iOS reversing: Frida, ObjC hooks, IPA repack, keychain |

| [`skills/android-keystore-abuse`](skills/android-keystore-abuse/) | Android keystore extraction, attestation gaps, encrypted storage and biometric bypass. v0.1.0 |

| [`skills/electron-app-hacking`](skills/electron-app-hacking/) | Electron apps: nodeIntegration, preload injection, asar. |

| [`skills/browser-extension-hacking`](skills/browser-extension-hacking/) | Browser extensions: content script abuse, storage, XSS |

| [`skills/react-native-flutter-deepdive`](skills/react-native-flutter-deepdive/) | RN/Flutter: Hermes/JSC bundle, snapshots, API extraction |


</details>


<details>
<summary><b>🧬 Binary & Exploit Dev (10)</b></summary>


| Skill | Contents |
|---|---|

| [`skills/dotnet-reversing`](skills/dotnet-reversing/) | .NET reversing: ILSpy, ConfuserEx deobf, serialization chain |

| [`skills/go-binary-analysis`](skills/go-binary-analysis/) | Go binary analysis: pclntab, symbol recovery, IDA/Ghidra tips |

| [`skills/rust-binary-analysis`](skills/rust-binary-analysis/) | Rust binary analysis: monomorphization noise, decompile |

| [`skills/heap-exploitation-basics`](skills/heap-exploitation-basics/) | Heap exploitation: UAF, tcache poisoning, allocator abuse |

| [`skills/rop-techniques`](skills/rop-techniques/) | ROP: gadget hunting, chain building, ROPgadget workflow |

| [`skills/fuzzing-methodology`](skills/fuzzing-methodology/) | Fuzzing: AFL++, libFuzzer, coverage-guided strategy |

| [`skills/ghidra-decompiler-mastery`](skills/ghidra-decompiler-mastery/) | Ghidra decompiler workflow: analysis tuning, scripting, types, headless, diffing |

| [`skills/patch-diffing`](skills/patch-diffing/) | Patch diffing: 1-day hunting via BinDiff/Diaphora |

| [`skills/firmware-iot`](skills/firmware-iot/) | IoT/firmware analysis: binwalk extraction, UART, hardcoded creds, CVEs. |

| [`skills/malware-analysis`](skills/malware-analysis/) | Static/dynamic malware triage, unpacking, sandbox behavior, YARA rules. |


</details>


<details>
<summary><b>🤖 AI & Emerging (7)</b></summary>


| Skill | Contents |
|---|---|

| [`skills/llm-app-pentest`](skills/llm-app-pentest/) | LLM app pentest: prompt injection, jailbreaks, RAG leakage, tool abuse |

| [`skills/agent-tool-abuse`](skills/agent-tool-abuse/) | Agent abuse: MCP injection, function calling, memory poison |

| [`skills/rag-pipeline-attacks`](skills/rag-pipeline-attacks/) | Attack RAG pipelines: poisoning, retrieval hijack, tenant leakage. |

| [`skills/adversarial-ml-basics`](skills/adversarial-ml-basics/) | 'Adversarial ML: extraction, poisoning, evasion basics' |

| [`skills/jailbreak-methodology`](skills/jailbreak-methodology/) | Jailbreaks: cross-model techniques, defense analysis |

| [`skills/voice-cloning-deepfake-attacks`](skills/voice-cloning-deepfake-attacks/) | Voice/deepfake: cloning pipeline, detection, defense demo |

| [`skills/quantum-crypto-awareness`](skills/quantum-crypto-awareness/) | Post-quantum: migration impact, harvest-now-decrypt-later |


</details>


<details>
<summary><b>🧰 More (12)</b></summary>


| Skill | Contents |
|---|---|

| [`skills/ctf-playbook`](skills/ctf-playbook/) | Strategy playbooks for CTF challenges: web, crypto, pwn, rev, forensics. |

| [`skills/password-attacks`](skills/password-attacks/) | Hash cracking, wordlists, credential testing on owned lab systems. |

| [`skills/wireless-attacks`](skills/wireless-attacks/) | WiFi lab attacks: monitor mode, handshakes, WPA cracking, evil twin. |

| [`skills/web3-smart-contract`](skills/web3-smart-contract/) | EVM smart contract auditing: reentrancy, overflow, access control, flash loans. |

| [`skills/burp-automation`](skills/burp-automation/) | Burp Suite Pro workflows, extensions, Intruder, macros; mitmproxy scripts. |

| [`skills/dependency-supply-chain`](skills/dependency-supply-chain/) | Supply-chain: typosquatting, dependency confusion, malicious package detection |

| [`skills/cicd-pipeline-sec`](skills/cicd-pipeline-sec/) | CI/CD attacks: GitHub Actions/GitLab CI misconfig, secrets, runner abuse |

| [`skills/crypto-attacks`](skills/crypto-attacks/) | Crypto attacks: padding oracle, length extension, ECB shuffle. |

| [`skills/duplicate-triage`](skills/duplicate-triage/) | Pre-submit triage: check Hacktivity/public disclosures to avoid duplicates |

| [`skills/threat-modeling`](skills/threat-modeling/) | Threat modeling: STRIDE/LINDDUN, attack trees, gap analysis playbook |

| [`skills/bug-bounty-reporting`](skills/bug-bounty-reporting/) | Writing, appealing, resubmitting bounty reports; CVSS. |

| [`skills/report-writing-mastery`](skills/report-writing-mastery/) | Severity craft, triage appeals, duplicate defense for bounty reports. |


</details>


---

## 🧩 How Each Skill Works

Every `SKILL.md` follows the same enforced structure:

```
When to Use   → when this skill enters the mission
Procedure     → numbered steps, each gated by a *Check:* criterion
Pitfalls      → field-tested traps (not theory)
Verification  → MANDATORY: reproduce from zero + negative control
                + 60s artifact re-check + CONFIRMED/REJECTED classification
Handoff       → the next skill in the pipeline
```

What makes this different from prompt collections: **negative controls are mandatory**. The inert payload must FAIL — only then can a "vuln" claim leave the agent. This is why reports produced with this library don't die as false positives.

## 🧩 Install per Agent

<details>
<summary><b>Agent-specific setup</b></summary>

- **Claude Code / Claude Desktop** → paste skill contents into `CLAUDE.md` (max 3-4 skills per system prompt, pick per mission)
- **Cursor** → `.cursorrules`
- **Windsurf** → rules
- **OpenAI Assistants** → system instructions
- **RAVEN / Hermes** → drop the `skills/` folder; loader auto-selects by keyword (~12KB budget, front-loaded)

</details>

## 🤝 Contributing

Fork → add `skills/<name>/SKILL.md` following the structure above → run `python3 tests/validate_skills.py` → PR. The validator is the gate.

## 📫 Contact

[![Telegram](https://img.shields.io/badge/Telegram-@xzyd018-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/xzyd018)
[![Instagram](https://img.shields.io/badge/Instagram-0xzyd._-E4405F?style=for-the-badge&logo=instagram&logoColor=white)](https://instagram.com/0xzyd._)

---

## 📄 License

CC BY-NC-SA 4.0 — author: [0xzyd](https://github.com/oxzyd13)

## 👤 Test Account Pool

Vulns that need accounts (IDOR two-account diffing, privilege boundaries, MFA/session flows) need credentials ready — `tools/account_pool.py` manages YOUR OWN test accounts so the agent never stalls at a login wall.

```bash
# register two accounts once (register them on the target first, then feed them here)
python3 tools/account_pool.py add --name acct1 --base-url https://target.com \
  --login-url https://target.com/api/login --fields user=acct1 pass=REDACTED --probe-path /api/me
python3 tools/account_pool.py add --name acct2 ...

# login stores the session (bearer token or cookies), probe checks it's still live
python3 tools/account_pool.py login --name acct1
python3 tools/account_pool.py probe --name acct1

# hand the session to any command — curl, ffuf, sqlmap
python3 tools/account_pool.py export --name acct2 --path /api/admin --fmt curl

# all sessions dead? re-login everything in one shot
python3 tools/account_pool.py refresh
```

Sessions persist in `tools/accounts.json` (gitignored — never commits). Two-account diff in one line:

```bash
account_pool export --name acct1 --path /api/objects/1 --fmt curl | sh   # owner A
account_pool export --name acct2 --path /api/objects/1 --fmt curl | sh   # attacker B — same object?
```

Chain: `skills/idor-methodology`, `skills/auth-bypass`, `skills/mfa-bypass-advanced` consume the exported sessions directly.
