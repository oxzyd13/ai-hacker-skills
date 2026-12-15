---
name: vpn-pivot-advanced
description: VPN abuse: OpenVPN/WireGuard, split-tunnel, deeper pivoting
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
tags: [vpn, openvpn, wireguard, pivot, split-tunnel, tunneling, recon]
related_skills: [network-pivot, infra-pentest, ssh-misconfig]
---

# VPN Pivot Advanced

Tunnel-protocol exploitation beyond generic SSH/chisel pivoting (see `network-pivot` for those basics). Covers OpenVPN and WireGuard misconfiguration abuse, split-tunnel leaks, and credential reuse.

## When to Use
- You obtained a `.ovpn`/`.conf` bundle, portal creds, or a VPN config during an authorized engagement.
- A VPN endpoint is exposed and you need to enumerate/fingerprint its protocol and config quirks.
- You are connected and need to discover deeper internal ranges the VPN silently routes you into.

## Procedure

1. **Fingerprint the VPN endpoint.** `nmap -sU -p1194,51820,443 <host>`; OpenVPN answers UDP 1194 with P_CONTROL_HARD_RESET, WireGuard replies to a malformed handshake packet with an init-response (or drops silently — silence + 51820 open is a strong WG signal). Grab TLS cert CN/SAN on OpenVPN TCP 443 (shared port) to identify the org's CA and other SANs.
   *Check:* protocol identified, CA/portal domain recorded.

2. **Dissect the client bundle before connecting.** Unpack `.ovpn`/`.conf` (often gzipped/pkzipped): `tls-auth`/`tls-crypt` static key = the whole shared control-channel secret (leak → anyone can join the tunnel); `auth-user-pass` with embedded or portal-issued shared creds (org-wide `vpn/vpn` style); inline `<ca>`, `<cert>`, `<key>` blocks — extract the client key: `openssl rsa -in key.pem -text`; if PKCS12, `openssl pkcs12 -in bundle.p12 -nodes`. Test cert/cred reuse against other endpoints (portal, RADIUS-backed services, other sites' VPNs).
   *Check:* static key or client key extracted; shared creds flagged; reuse test run.

3. **Connect with route/DNS capture.** Run client with `--verb 4` (OpenVPN) and snapshot `ip route`, `resolv.conf` before/after. The pushed routes (`PUSH_REPLY,route 10.x.y.z ...`) reveal internal ranges the server never told you about; pushed DHCP/DNS options expose internal resolvers → enumerate them (`dig @<pushed-dns> axfr <internal-domain>`, forward lookups on guessed hosts).
   *Check:* pushed routes and DNS saved to notes; internal ranges enumerated.

4. **WireGuard-specific enumeration.** WG has no directory protocol — enumerate via artifacts: configs leak peer public keys; `AllowedIPs` over-broad (e.g. `10.0.0.0/8`) routes whole supernets through one peer → you inherit a full site's reach. If you control a peer, add the target peer's public key and set `AllowedIPs` for ranges you discover; key reuse across peers/devices (same pubkey in multiple configs) means one extracted key = multiple sites. Test: `wg show` after `wg-quick up`.
   *Check:* peer keys/AllowedIPs mapped; over-broad routes exploited.

5. **Site-to-site and split-tunnel expansion.** From a connected host, probe across the tunnel to each pushed route (`nmap -sn 10.x.0.0/24 --excl`); look for routers with both VPN and LAN legs (site-to-site concentrators) — default SNMP/UPnP/SSH on those boxes widens the pivot. If split-tunnel is enforced client-side only, the server-side ACLs are often laxer than the portal implies; test direct access to ranges absent from pushed routes.
   *Check:* reachable internal hosts listed; at least one ACL surprise documented.

## Pitfalls
- Never connect a tunneled client from the target's own network segment for recon — routing loops and SOC visibility; use an external VPS.
- `comp-lzo` and `--fragment` values are fingerprintable server-side quirks; mismatched client options can kill the handshake and look like "bad creds".
- OpenVPN `auth-user-pass` shared creds often hit lockout thresholds — try 1-2 endpoints before spraying.
- WireGuard sends no handshake response to invalid keys; don't conclude "port filtered" from silence alone.
- Pushed DNS overrides can hijack your own resolution; pin a public resolver for out-of-tunnel traffic.

## Verification (MANDATORY)
- **Fresh reproduce:** rerun the whole chain on a clean config dir (new client profile, empty notes) — every finding must appear again from artifacts only.
- **Negative control:** repeat step 2/4 with a deliberately wrong key/cred and an unrelated tunnel — extraction must fail and route tables must not change; any "success" without the real key proves a false positive.
- **60s artifact check:** within 60s of finishing, verify each claim has a file: extracted key, route capture, resolver output, nmap list, `wg show` dump. No artifact → claim removed.
- Verdict `CONFIRMED` only if the tunnel carries traffic to an internal host you could not reach otherwise; otherwise `REJECTED` and delete all extracted keys/configs and revert local routes (`wg-quick down` / `ovpn` cleanup).

## Handoff
- `network-pivot` — SSH/chisel/SOCKS chains from the VPN entry point.
- `infra-pentest` — host-level testing of internal boxes reached through the tunnel.
- `ssh-misconfig` — internal SSH surfaces found via pushed routes.
- `bug-bounty-reporting` — write up leaked static keys / over-broad AllowedIPs.
