---
name: firewall-evation-basics
description: Nmap evasion: fragmentation, decoys, timing, filter mapping
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [nmap, firewall-evasion, ids-evasion, reconnaissance, scanning, packet-craft]
    related_skills: [infra-pentest, network-pivot, wireless-attacks]
---

# Firewall Evasion Basics

Core nmap techniques for characterizing and traversing packet filters and IDS rules: fingerprint the filter first, then pick the evasion primitive that matches what the filter actually does. Every technique trades speed, reliability, or noise for stealth — know the cost before paying it.

## When to Use

- A target range returns filtered/dropped ports and you need to know whether it is a stateful firewall, a stateless ACL, or an IPS with rate limits.
- A known-open service is unreachable from your scanner but reachable from the target's network (source-based filtering).
- A scan of one host triggers blocks on your source IP across the whole range — you need slower or less attributable scanning.
- You must map IPv6 coverage gaps where IPv4 filtering is documented but IPv6 policy is unknown.

## Procedure

1. **Fingerprint the filtering behavior.** Compare `nmap -sS -p- <target>` (SYN scan) with `nmap -sT -p- <target>` (connect scan). A stateless ACL drops SYN packets silently (`filtered`, no RST); a stateful device may RST; an IPS resets connections after N packets. Note ICMP type-3 code 13 (admin prohibited) vs silence, and compare TTL on any RSTs — a RST whose TTL differs from the host's OS fingerprint indicates an intermediate device, not the host.
   *Check:* You can state per-port whether each result was `closed` (RST), `filtered` (silence), and which device emitted the RST/ICMP, with TTL evidence.

2. **Fragment the packets.** Use `nmap -f` (or `--mtu 8/16/...`, must be a multiple of 8) to split the TCP header across fragments so pattern-matching filters see no complete header. Combine with `--data-length <n>` to pad payloads with random bytes so payload signature matchers see a moving target. Fragmentation defeats simple reassembly-less filters only; modern IDS reassembles.
   *Check:* Capture with `tcpdump -i any 'ip[6:2] & 0x1fff != 0'` or `tcpdump --fragment` and confirm fragmented packets leave the interface and a response (RST/SYN-ACK) is received on filtered ports that were silent before.

3. **Test decoy and attribution noise carefully.** `nmap -D RND:5,<target-ip> -sS <target>` interleaves spoofed sources with yours. Every decoy generates real traffic from the target toward the spoofed hosts — switches that log, alert, or block will log all of them, and upstream devices with anti-spoofing (uRPF) may drop your real packets too. Never use IPs that must stay reachable; prefer `-D decoy1,ME,decoy2` to control ordering.
   *Check:* Target logs (if you hold them) show multiple sources, not only yours; your own scan still completes — if it degrades, a reverse-path filter is eating your packets.

4. **Manipulate source ports and try idle scanning when attribution matters.** Trusted-port tricks (`--source-port 53`, 80, or 443) exploit filters that allow inbound return traffic on those ports; they only work statelessly. For full origin hiding, run an idle/zombie scan: find a zombie with predictable IPID and low traffic (`nmap -p- --script ipidseq <candidate>`), then `nmap -sI <zombie> -p <ports> <target>` — results come from the zombie's vantage — the target never sees your origin. Idle scans are slow and fail on noisy or IPID-randomizing zombies.
   *Check:* `ipidseq` reports "Incremental!" for the zombie; `tcpdump` on your side shows traffic only to the zombie, and open ports reported match a known-open ground truth port.

5. **Slow the scan to stay under rate limits.** `nmap -T1`/`-T0` or `--max-rate 10 --scan-delay 1s` spread packets so thresholds/lockouts never trip. Tradeoff: a `-T0` full-range scan takes days and idle timeouts make results stale; prefer `-T2` with `--max-retries 1` and split the port list (`-p-` → `--min-rate` targets) into sessions. Avoid `--scan-delay` above ~1s per probe on large ranges.
   *Check:* Your source IP is not blocked on re-test after the scan (re-run a single `nmap -sS -p80 <target>` immediately and again after 60s — same result both times means no adaptive block fired).

6. **Cover IPv6 and path origins.** Most IPv4-tuned filters silently pass IPv6: run `nmap -6 -sS -p- <v6-target>` and compare with the v4 result — differences are blind spots. For origin control, `nmap --proxies <socks4-url>` (TCP connect scans only, `-sT`) or `proxychains nmap -sT` route through relays; SYN scans, fragmentation and OS detection degrade or fail through proxies, and the proxy itself is now a logging party.
   *Check:* The v6 scan returns at least one port state that differs from v4 on the same service, and your egress IP visible to a callback host (`curl ifconfig.me` through the same proxy chain) matches the proxy, not your real address.

## Pitfalls

- Fragmentation (`-f`, `--mtu`) is defeated by any IDS that reassembles; it only beats stateless pattern filters. Do not assume silence means evasion worked — silence can also mean total drop.
- Decoy scans fire real traffic at the decoy IPs: the target will reach out to hosts you do not control, and defenders see the noise as an attack from those IPs. Ordering `ME` first with `-D` matters for which source gets the full connection.
- Idle/zombie scans give false "closed" results when the zombie is not truly idle or randomizes IPID; re-verify every open port found by `-sI` with a direct scan from any vantage you have.
- `--source-port` trusted-port tricks break on stateful firewalls and cause confusing results (all ports "open" on some misconfigured stateless filters) — cross-check with a different source port before trusting.
- Slow scans (`-T0`/`-T1`) outlast DHCP changes, idle timeouts, and detection windows; results from hour 1 and hour 8 describe different firewall states. Checkpoint results per port batch.
- Proxies force `-sT` (connect scans show all ports as the proxy's connection result if the proxy is transparent), leak DNS, and add the proxy as a witness — treat proxy output as lower confidence than direct scans.

## Verification (MANDATORY)

1. **Reproduce from zero.** In a fresh session, re-run the exact fingerprint scan (SYN vs connect, fragmentation) and quote the raw nmap/tcpdump output line by line. Tool-UI summaries, remembered results, or outputs you did not capture in this session do not count as evidence.
2. **Negative control.** Run the same scan with evasion flags removed (plain `-sS`, no `-f`, no `-D`) against the same ports; the evaded run must show a measurable difference (state change, latency change, log absence) or the evasion claim is unfounded.
3. **Artifact persistence.** Re-run the artifact check (log absence, port state, egress IP) after 60 seconds and again after a fresh login/session; results must be identical across all three runs to rule out transient state or adaptive blocking skewing the conclusion.
4. **Classify and prune.** Label every finding CONFIRMED (raw output captured, negative control passed) or REJECTED (no reproducible difference). Delete every REJECTED finding from the report draft before handoff — an evasive technique that did nothing is worse to report than no technique.

## Handoff

- Confirmed filter fingerprints (stateful vs stateless, RST/ICMP behavior, rate limits) → **infra-pentest** for host-level exploitation planning.
- Discovered routing/filter paths, trusted-port or origin constraints → **network-pivot** for tunnel and relay design.
- CONFIRMED findings with raw evidence → **bug-bounty-reporting** for write-up; REJECTED findings must be pruned per Verification step 4.
