---
name: network-sniffing-lab
description: Network sniffing: tcpdump/wireshark, ARP, traffic analysis
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
tags: [networking, sniffing, tcpdump, wireshark, arp-spoofing, traffic-analysis]
related_skills: [network-pivot, infra-pentest, wireless-attacks, password-attacks]
---

# Network Sniffing Lab

## When to Use

- Capturing and analyzing traffic on a lab/CTF network segment during an engagement you own.
- Positioning yourself to see traffic: SPAN/mirror port, inline tap, or ARP-spoofing man-in-the-middle position.
- Extracting plaintext credentials (HTTP Basic, FTP, SMB NTLMv2) from captured sessions.
- Demonstrating ARP poisoning and verifying whether mitigations (dynamic ARP inspection, static ARP) are in place.
- Quick traffic triage with tcpdump filters, or deep analysis in Wireshark.

## Procedure

1. **Choose capture placement.**
   - Passive first: SPAN/mirror port on the switch (`monitor session 1 source interface Gi0/2 both` / `destination interface Gi0/10`) — no disruption, one-way unless `both` configured.
   - Inline tap when you need bidirectional reliability or the switch is unavailable.
   - ARP position (see step 4) when only host-level access exists.
   *Check:* `tcpdump -i <iface> -c 20` shows traffic on the interface; if empty, wrong interface or no traffic reaches you. `ip -br link` / `tcpdump -D` to enumerate.

2. **Craft BPF filters for tcpdump.**
   - Per host: `tcpdump -ni eth0 host 10.0.0.5`
   - Host + port + protocol: `tcpdump -ni eth0 'host 10.0.0.5 and (port 21 or port 80 or port 445) and tcp'`
   - Exclude noise: `not broadcast and not multicast and not port 22`
   - Save for offline analysis: `tcpdump -ni eth0 -w cap.pcap -U 'tcp port 80'`
   *Check:* Capture N packets (`-c 100`), then `tcpdump -nn -r cap.pcap | head` — confirm you see the hosts/protocols you intended, not just ARP/broadcast.

3. **Analyze in Wireshark.**
   - **Protocol Hierarchy** (Statistics → Protocol Hierarchy): shows which protocols are actually present — start here, not at frame 1.
   - **Follow stream** (right-click packet → Follow → TCP/UDP Stream): reconstruct full sessions; hunt for `Authorization: Basic` (base64 → `base64 -d`), FTP `USER`/`PASS`, SMB2 `NTLMSSP_AUTH` (username, NTLMv2 hash for hashcat → password-attacks).
   - **IO Graph** (Statistics → Conversations / IO Graph): find bursty or exfil-like flows; then filter on the top talker.
   *Check:* For every credential candidate, re-read the stream and confirm cleartext or extractable material exists before claiming it.

4. **ARP spoofing position (lab only).**
   - `arpspoof -i eth0 -t <victim> <gateway>` (bidirectional: second process reversed) or bettercap: `sudo bettercap -iface eth0`, then `set arp.spoof.targets <victim>; arp.spoof on; net.sniff on`.
   - Enable forwarding first: `sysctl -w net.ipv4.ip_forward=1` (otherwise you DoS the victim instead of sniffing).
   - **Mitigation check first:** on managed switches look for dynamic ARP inspection (`show ip arp inspection`), DHCP snooping, or static ARP entries on the victim. If DAI is enabled, spoofing is rejected — report it, don't force it.
   *Check:* On the victim, `arp -a` shows the gateway MAC equal to your attacker MAC → position achieved. Then confirm traffic flows through you (`tcpdump -ni eth0 host <victim>` shows gateway-bound packets).

5. **TLS interception with mitmproxy (transparent mode).**
   - Redirect traffic: iptables `REDIRECT --to-port 8080` for port 80/443 from the victim; run `mitmproxy --mode transparent`.
   - Install the generated CA cert on the victim (`~/.mitmproxy/mitmproxy-ca-cert.pem` served over HTTP) or accept that HSTS/pinned apps will fail — failures themselves are findings.
   *Check:* `curl -x` through the proxy or browse on the victim; mitmproxy event log shows decrypted CONNECT flows for cert-trusting clients only.

6. **DNS spoofing side-channel (bettercap).**
   - With ARP position active: `set dns.spoof.domains internal.lab.example; dns.spoof on` — points victims at your host for chosen domains.
   - Useful to force victims onto attacker-hosted resources or capture lookups that leak internal names (CNAMES, hostnames).
   *Check:* On victim, `dig internal.lab.example` returns your IP; ensure forwarding for real domains still works so the victim doesn't notice breakage.

## Pitfalls

- **No `ip_forward` = one-way ARP attack that halves the victim's connectivity** — a DoS signature, not a sniffing position.
- Wrong interface (wlan0 vs eth0, container veth) silently yields empty captures; always capture `-c` packets and inspect before long runs.
- BPF syntax errors fail the whole filter: `and`/`or` inside a quoted expression; parentheses need quoting in shells.
- Modern HTTPS everywhere means most payloads are opaque — credential extraction targets cleartext protocols (21, 23, 80-basic, 445 NTLMSSP) and cert-trusting clients.
- Wireshark on huge pcaps chokes; use `tshark -r cap.pcap -Y 'http' -T fields -e ...` or `editcap` to split first.
- ARP tables on victims refresh quickly if you stop spoofing mid-session — keep the spoof process alive for the whole capture window.

## Verification (MANDATORY)

1. **Fresh reproduce:** from scratch (new shell, new pcap file), rerun the capture and the analysis command; the claimed credential/stream/finding must reappear.
2. **Negative control:** rerun with a deliberately wrong filter (e.g., a port with no traffic) — must yield nothing. If the "finding" shows up there too, it's an artifact of your tooling, not the network.
3. **60s artifact check:** inspect the pcap artifacts (cap.pcap, mitmproxy flow dump) within 60s of capture: `tshark -r cap.pcap -q -z conv,tcp | head` — confirm claimed conversations and byte counts exist in the file.
4. Verdict: **CONFIRMED** (reproduced fresh, negative control empty, artifacts consistent) or **REJECTED** (discard the finding, don't report it). After the verdict, delete temp captures and any harvested material unless needed for the report.

## Handoff

- `network-pivot` — tunnel through the position you established to reach deeper segments.
- `password-attacks` — feed extracted NTLMv2/captured hashes to cracking.
- `infra-pentest` — switch/DAI/DHCP-snooping misconfig findings feed the infrastructure report.
