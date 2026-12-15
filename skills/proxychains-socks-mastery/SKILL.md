---
name: proxychains-socks-mastery
description: "Socks/proxy chains: multi-hop, dynamic/reverse, DNS tunnels"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [proxychains, socks, chisel, ssh-tunnel, pivoting, dns]
    related_skills: [network-pivot, infra-pentest, ssh-misconfig]
---

# Proxychains & SOCKS Chain Mastery

## When to Use
- Chaining multiple tunnels: socks-over-socks, SSH→chisel→SSH nested pivots across 3+ hops.
- Designing the topology (who listens where, forward vs reverse) before throwing commands.
- Tools resolve DNS wrongly through tunnels, or scans hang/time out via proxy.
- Deciding between socks-only tools, proxychains wrapping, and transparent (iptables) redirection.

## Procedure
1. **Draw the topology first**: boxes, listener ports, client side, direction. Rule: each hop's client must reach the previous hop's listener — reverse (`chisel client ... R:socks`, `ssh -R`) when the target can't open inbound (NAT/egress-only). *Check: a diagram in notes with listener IP:port per hop.*
2. **Build tunnels**:
   - Dynamic: `ssh -D 1080 -N -f user@hop` → local socks5.
   - Reverse SSH with GatewayPorts on the server's sshd (`GatewayPorts yes`) to bind `0.0.0.0:1080`: `ssh -R 0.0.0.0:1080:127.0.0.1:1080 user@attacker` exposes a target-side socks to your whole team net. Full VPN-style: `ssh -w 0:1 -W` tun/tap for layer-3 (needs root + PermitTunnel yes).
   - Chisel multi-hop: attacker `chisel server -p 8000 --reverse`; hop1 `chisel client atk:8000 R:socks`; hop2 runs `chisel server -p 8000` and hop1 adds a second client `chisel client hop2:8000 R:socks` — then chain locally: hop1's :1080 → hop2's socks. On the attacker box, stack: `proxychains4 -f /etc/pc2.conf ssh -D 1081 hop1` where pc2 points at hop1's socks; hop1's ssh -D exits at hop2 → socks over socks.
   - *Check: `curl --socks5-hostname 127.0.0.1:1080 ifconfig.me` from attacker returns the EXIT hop's IP, not hop1's.*
3. **Fix DNS through the tunnel**: use `socks5h://` (curl/libcurl) so the proxy resolves; in proxychains.conf use `socks5` (proxychains resolves remotely for socks5 already) plus `proxy_dns` / `proxy_dns_old` lines for tools doing their own lookups. Static `/etc/hosts` entries on the attacker can silently override tunnel DNS — audit `grep -v '^#' /etc/hosts` and remove internal-looking leftovers; also check `/etc/resolv.conf` doesn't point at a namespace that leaks. *Check: `proxychains4 nslookup <internal-name>` resolves to the tunnel-side answer.*
4. **Tune proxychains.conf**: `quiet_mode` on for scripts (parseable output), `dynamic_chain` (skips dead proxies) for resilience, `strict_chain` when you must guarantee hop order/completeness; keep `chain_len` ≤ 4 — each hop multiplies latency and MTU issues; `tcp_read_time_out 15000`, `tcp_connect_time_out 8000` to fail fast; `localnet` exclusions for RFC1918 you must NOT tunnel. Run per-hop configs: `proxychains4 -f pc-hop2.conf <cmd>`. *Check: `proxychains4 curl -s ifconfig.me` matches expected exit IP.*
5. **Transparent proxy vs socks-only**: nmap -sS, ICMP, and raw-socket tools can't use socks — either accept `-sT`/`-sV` via proxychains, or do layer-3: ssh `-w` tun device + route add, or redsocks/iptables REDIRECT: `iptables -t nat -A OUTPUT -p tcp -d <internal-cidr> -j REDIRECT --to-ports 12345` with redsocks listening locally, DNS via `iptables ... -p udp --dport 53 -j REDIRECT` + a tunnel-side DNS relay. Verify with `ip r get <internal-ip>` that it routes into the tunnel. *Check: packet capture on the exit hop shows your traffic.*
6. **Tool compatibility through socks**:
   | Tool | Works via proxychains? | Native option |
   |---|---|---|
   | nmap | -sT/-sV/-sC only (no -sS, no ping sweeps) | `-sT -Pn -n --min-rate 10` |
   | sqlmap | yes | `--proxy socks5h://127.0.0.1:1080` |
   | curl | yes (DNS quirks) | `--socks5-hostname` |
   | ssh (next hop) | yes | `ProxyJump` / `-o ProxyCommand='nc -X 5 %h %p'` |
   | git | flaky w/ proxychains | `git -c http.proxy=socks5h://127.0.0.1:1080` or ssh ProxyJump |
   | gh | yes | `HTTPS_PROXY=socks5h://127.0.0.1:1080` |
   | metasploit | yes | `set Proxies socks5:127.0.0.1:1080` |
   | nc/socat | yes | prefer proxychains or socat with PROXY |
   Prefer native options over proxychains wrapping when available — fewer failure modes.

## Pitfalls
- `socks5` vs `socks5h` in curl: socks5 resolves DNS LOCALLY (breaks internal names); socks5h resolves at the proxy. Default gotcha.
- SSH `-R` without GatewayPorts binds 127.0.0.1 only — other hops can't reach the relay; you'll "confirm" it works locally and it fails from hop2.
- proxychains intercepts getaddrinfo, not raw sockets: Go/Rust tools doing their own DNS or UDP bypass it silently; test with a known-internal hostname.
- Chained socks = TCP only. Any UDP (DNS via resolv.conf, QUIC, SNMP) leaks or dies; force TCP-HTTPS or tunnel DNS explicitly.
- Keepalive dies on idle NAT: add `ServerAliveInterval 30` / chisel `--keepalive 25s`, or long scans hang mid-way.
- MTU shrink on tun/tap nested chains causes weird hangs: `ip link set dev tun0 mtu 1300`.

## Verification (MANDATORY)
1. **Fresh reproduce**: rebuild the full chain from a clean state in one script; capture `curl --socks5-hostname ... ifconfig.me` per hop and the final exit IP in the artifact.
2. **Negative control**: run the same command WITHOUT proxy (or with a deliberately dead proxy in the chain) — it must fail; proves success is chain-dependent, not local.
3. **60s artifact check**: after 60s of idle, rerun the end-to-end probe (banner fetch + DNS lookup of an internal name) — catches NAT keepalive drops.
4. Tag `CONFIRMED` (quoted exit-IP + DNS answer + tool output) or `REJECTED` (state which hop failed and why), then delete the chain: kill ssh/chisel PIDs (`pkill -f 'chisel client'`, `pkill -f 'ssh -D'`), remove iptables rules with `-D`, restore resolv.conf. `ss -tlnp | grep 1080` empty = clean.

## Handoff
- Topology built, need service enumeration → `infra-pentest` through the socks.
- Single-hop basics, socat relays, file transfer → `network-pivot`.
- Reporting the finding chain → `bug-bounty-reporting`.
