---
name: ssh-misconfig
description: "SSH misconfig: weak algos, authorized_keys abuse, agent fwd"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [ssh, pentest, misconfig, keys, tunnel]
    related_skills: [infra-pentest, network-pivot, password-attacks]
---

# SSH Misconfiguration Skill

## When to Use
- SSH port (22 or exposed 2222/other) found on a host, CTF box, or bounty asset.
- Auditing sshd_config on owned hosts, or a repo/backup leaked private keys.

## Procedure
1. **Algorithm enumeration.** `ssh-audit <host>` — record weak KEX (diffie-hellman-group1-sha1), ciphers (3des/aes*-cbc), MACs (md5, hmac-sha1), short RSA/DSA host keys, and protocol-version findings. *Check = weak algo quoted from ssh-audit output with severity.* Confirm downgrade by forcing it: `ssh -oKexAlgorithms=+diffie-hellman-group1-sha1 -c 3des-cbc <host>` — accepted = downgrade confirmed.
2. **User enumeration.** `ssh -oPreferredAuthentications=password -oPubkeyAuthentication=no <user>@<host>` and compare timing/response: `Permission denied (password)` for valid users vs immediate/prefixed `Connection closed` or different delay for invalid ones (OpenSSH pre-auth timing, CVE-2018-15473 behavior on older builds). Also check `ssh -v` auth method negotiation per user. *Check = two users, quoted divergent output or measured delay delta >200ms.*
3. **Weak auth paths.** `nmap --script ssh-auth-methods <host>` to list enabled methods. Password auth on + `hydra -L users.txt -P /usr/share/wordlists/rockyou.txt ssh://<host>` → see `password-attacks` for wordlist strategy. Idle/stray accounts (test, ansible, deploy, git, backup) first. *Check = successful auth method + username quoted.*
4. **authorized_keys abuse (on owned hosts / via config read).** Hunt: `AuthorizedKeysFile` pointing to a world/group-writable path (`/tmp/.ssh/`, shared home, NFS mount) or `%h/.ssh/authorized_keys` where home is writable by another service account; `ssh-rsa AAAA...` lines in `/root/.ssh/authorized_keys` you can append to via any write primitive. *Check = path + permissions (`ls -ld`, `namei -l`) quoted.*
5. **`command=` restriction escapes.** Authorized keys with `command="/usr/bin/limited-shell",no-port-forwarding ...` — test escapes: `ssh -i key <host> "id"` (command= replaces it — does limited-shell allow `!sh`, `$(...)`, editor escape `:!sh`, or argv injection via `$SSH_ORIGINAL_COMMAND`?), and whether `no-port-forwarding`/`PermitTTY`/`PermitUserRC` were actually set (missing options = tunneled SOCKS/pty escape). *Check = original shell escape attempted with quoted command.*
6. **Agent forwarding hijack (shared/multi-user hosts).** If you have a shell on a box where another user logs in with `ForwardAgent yes`: their socket appears at `/tmp/ssh-*/agent.*` (find world-readable/writable: `find /tmp -name 'agent.*' -writable 2>/dev/null`); with writable/tmpfs group perms or `per-socket` races, `SSH_AUTH_SOCK=/tmp/ssh-XXXX/agent.PID ssh -A target2` uses their key. Also check `AllowAgentForwarding` is not disabled in sshd_config. *Check = `ssh-add -l` via hijacked sock listing a foreign key.*
7. **Tunnel directives.** `PermitOpen`/`PermitListen` misconfigured (or absent) → arbitrary port forwarding: `ssh -N -L 8080:internal:80 user@host`; `GatewayPorts yes` on the host → bind your listener to 0.0.0.0 and pivot others in. `Match User` blocks granting `PermitTunnel yes` → layer-3 pivot. *Check = forwarded port serving the internal service.*
8. **Key & artifact hunting.** Search repos/backups/git history for private keys: `git log -p | grep -m1 'BEGIN OPENSSH PRIVATE KEY'`, `grep -rl 'BEGIN.*PRIVATE KEY' /backups /home --include='*'` ; trufflehog/gitleaks on clones. Test every recovered key against the host (`chmod 600 key; ssh -i key user@host`) and against other hosts in the estate (key reuse). Collect `~/.ssh/config`, `known_hosts` (hash hostnames? try `ssh-keyscan` + `known_hosts` hash brute via `hashtest` or common-name dictionary) for internal hostnames/ports. *Check = key fingerprint + host it authenticates to quoted.*

## Pitfalls
- `ssh-audit` findings marked "info" (e.g. RC4 absent) are not findings — only act on warn/critical rows.
- User enumeration timing is noisy over VPN/high-RTT links: take 5+ samples per user and compare medians, not single probes.
- Never write to `authorized_keys` on a lab host you don't own without noting it — restores and graders diff these files.
- Modern OpenSSH patched the 2018-15473 enumeration; on patched builds only the timing/exit-code differential may remain — label it "weak signal" unless reproduced consistently.
- An agent-forward hijack needs the socket to be reachable by your uid; sockets are usually 0600 to the owner — look for the writable `/tmp/ssh-*` dir race on legacy configs instead.
- Forced `command=` shells often sanitize `$SSH_ORIGINAL_COMMAND`; check the shell itself (vi/git/pager) for escapes before claiming.

## Verification (MANDATORY)
1. Fresh reproduce: rerun the exact command against the target once more in a clean session; quote raw output (no tool summaries).
2. Negative control: same check against a known-hardened host or one you control with sane config (modern algos, hardened authorized_keys) — must come back clean, proving the check detects absence.
3. 60s artifact check: within 60s of the finding, capture its artifact (`id`/whoami output on the new session, captured key fingerprint, successful tunnel `curl` through `-L`) into `ssh_findings.md` with host, timestamp, command, output.
4. Verdict: mark each finding `CONFIRMED` (reproduced + negative control clean + artifact captured) or `REJECTED`; delete rejected candidates from the report. No claim without all three.

## Handoff
- Valid creds/hashes from brute → `password-attacks` for cracking reuse across services.
- SSH foothold → `network-pivot` for tunneling into internal ranges (`-D`, `-L`, chisel).
- Broader host/infra scope → `infra-pentest` for adjacent services and privesc on the box.
- Confirmed findings → `bug-bounty-reporting` if a program exists.
