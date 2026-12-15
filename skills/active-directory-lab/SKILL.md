---
name: active-directory-lab
description: AD/Kerberos pentest - Kerberoasting, AS-REP, BloodHound, secretsdump
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [active-directory, kerberos, kerberoasting, asrep-roasting, bloodhound, impacket, ntlm-relay, secretsdump, delegation, enum4linux-ng]
    related_skills: [infra-pentest, password-attacks, network-pivot, bug-bounty-reporting]
---

# Active Directory Lab

Adaptive enumeration and attack workflow for Windows AD environments: pick vectors from live findings, not a fixed checklist — every result feeds the next query.

## When to Use

- A domain-joined Windows network is discovered (ports 88/389/445/636 or DNS SRV `_ldap._tcp`) and full AD exposure mapping is needed.
- Creds or a shell on any domain account exist and privilege escalation to DA is the goal.
- Post-exploitation: dump NTDS/LSA, forge tickets, or chain credentials for lateral movement.

## Procedure

1. **Fingerprint and map the domain.** `enum4linux-ng -A -u <user> -p <pass> dc_ip` for users, shares, groups, policy; confirm DC via `nmap -p88,389,445 --script krb5-enum-users` or SRV lookup. Name a tool per surface (LDAP, SMB, Kerberos). *Check:* domain SID, DC hostname and at least one user list captured verbatim in notes.
2. **Graph the domain with BloodHound.** `bloodhound-python -u <user> -p <pass> -d <domain> -dc <dc> -c All` then analyze paths in the UI; prefer shortest DA paths over collection volume. *Check:* collection JSON files present and an attack path (edge chain) identified in the graph.
3. **Select Kerberos vectors adaptively.** No pre-auth on any account → `GetNPUsers.py <domain>/ -usersfile users.txt -no-pass -dc-ip <dc>` (AS-REP roast). Any SPN → `GetUserSPNs.py <domain>/<user>:<pass> -dc-ip <dc> -request` (Kerberoast); crack with hashcat mode 13100/18200. Resource-based or unconstrained delegation visible in BloodHound → `GetST.py -spn <spn> -impersonate <user> <domain>/<user>:<pass>` for S4U. Order these by what step 1–2 actually revealed, never by habit. *Check:* at least one TGS/AS-REP hash written to disk (raw hash line quoted).
4. **Crack and relay.** Feed hashes into hashcat/john (see password-attacks); if SMB signing is disabled on found hosts, `ntlmrelayx.py -tf hosts.txt -smb2support` and chain to LDAP dump or write DCSync via delegation. *Check:* at least one credential or relayed session obtained, hash type and cracking mode recorded.
5. **Escalate and dump.** With DA-equivalent creds run `impacket-secretsdump <domain>/<admin>@<dc>` for NTDS.dit + LSASS secrets; extract machine account hashes and krbtgt for golden tickets. *Check:* secretsdump output contains a krbtgt NTLM hash (quote the redacted line).
6. **Chain findings into a report path.** Re-run bloodhound collection post-privilege to find remaining lateral routes; each finding must cite the exact command that produced it before it enters the report draft. *Check:* every drafted finding has a reproducible command + raw output reference.

## Pitfalls

- Kerberoasting with a stale or locked account yields zero TGS tickets silently — verify the SPN query returned accounts before blaming the tool.
- `GetNPUsers.py` needs the users list from enum4linux-ng or LDAP, not guesswork; empty wordlist = empty result that looks like "no AS-REP users".
- BloodHound collection via `-c All` can trip monitoring and miss newer edge types — use targeted collections (`-c DCOnly` first) when speed matters.
- ntlmrelayx fails against hosts with SMB signing enforced; check signing status first instead of burning a relay window.
- secretsdump against a DC without proper admin rights returns partial dumps that still parse "successfully" — validate the krbtgt entry exists, not just exit code.
- Time skew >5 min between attacker and DC breaks all Kerberos tickets — sync clock (`ntpdate`) before blaming auth failures.

## Verification (MANDATORY)

1. **Reproduce from zero:** in a fresh session, re-run the full chain from enum4linux-ng/fingerprinting through the highest-privilege finding, quoting raw tool stdout in the report — console/UI summaries, memory, or earlier-session output do not count.
2. **Negative control:** re-run one attack vector (e.g. Kerberoast) against a target where the precondition is absent (no SPNs / pre-auth enabled) and confirm the tool returns nothing — this proves the positive result is signal, not tool noise.
3. **Artifact check:** after 60 seconds AND after a fresh login, re-verify persistence/evidence artifacts (dumped hashes still crack, ticket files still validate, BloodHound data re-parses); artifacts that vanish or fail re-check are dropped.
4. **Classify:** mark each finding CONFIRMED (reproduced + negative control passed + artifacts stable) or REJECTED; delete every REJECTED finding from the report draft before handoff.

## Handoff

- **infra-pentest** — host-level recon and privesc on non-DC Windows/Linux boxes feeding into domain footholds.
- **password-attacks** — cracking the AS-REP/Kerberoast/NTDS hashes this skill produces.
- **network-pivot** — tunneling into the internal AD segments and routing traffic through compromised hosts.
- **bug-bounty-reporting** — writing up confirmed AD findings with full reproduction chains.
