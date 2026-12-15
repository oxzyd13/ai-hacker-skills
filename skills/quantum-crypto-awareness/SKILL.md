---
name: quantum-crypto-awareness
description: Post-quantum: migration impact, harvest-now-decrypt-later
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
tags: [crypto, tls, post-quantum, recon, reporting]
related_skills: [ctf-playbook, bug-bounty-reporting]
---

# Quantum Crypto Awareness

Lightweight awareness skill: audit a target's cryptographic surface for
post-quantum (PQ) migration readiness and harvest-now-decrypt-later (HNDL)
exposure. Observation only — flags weaknesses, no exploitation or decryption.

## When to Use

- Before or during a pentest/bug-bounty engagement, to inventory weak or
  non-PQ-ready cryptography on a target.
- When a client asks "are we quantum-ready?" or wants a PQC migration report.
- When scoping HNDL risk: which captured traffic or data remains sensitive
  long after the session ends.
- Auditing TLS endpoints, certificates, and signature schemes for classical
  weaknesses (SHA-1, RSA <2048, weak DH) alongside PQ readiness.

## Procedure

1. **Inventory TLS endpoints.** Enumerate hosts/ports (443, 465, 993, 587, 8443…).
   For each, dump offered cipher suites and key-exchange groups:
   `nmap --script ssl-enum-ciphers -p 443 <host>` and
   `openssl s_client -connect <host>:443 -tls1_3 -msg </dev/null | head -50`.
   *Check:* Does the server offer only classical key exchange (ECDHE-X25519,
   RSA kx)? Any hybrid group advertised (X25519Kyber768, X25519MLKEM768,
   SecP256r1Kyber768)? Record per endpoint.

2. **Test PQ hybrid support.** Probe with a client that speaks hybrid PQ:
   `openssl s_client -connect <host>:443 -groups X25519MLKEM768 </dev/null 2>&1 | grep -i 'server temp key\|share'`.
   Compare against Chrome behavior (`chrome://version` uses Kyber/ML-KEM by
   default since 124). A server that rejects the hybrid group and negotiates
   classical-only is a migration gap.
   *Check:* Negotiated group name captured verbatim in notes; classical-only
   endpoints flagged.

3. **Classical weakness inventory.** Pull certificates
   (`openssl s_client -connect <host>:443 </dev/null | openssl x509 -text -noout`):
   signature algorithm (SHA-1/MD5 = fail), key size (RSA <2048 = fail),
   expiry. Check DH params (`nmap --script ssl-dh-params` or ssl-enum-ciphers
   output) for LOGJAM-range groups (<2048-bit). Chain all findings into the
   same report as PQ gaps.
   *Check:* Each cert's sig alg + key size recorded; weak items listed.

4. **Assess signature-scheme migration readiness.** Note which signature
   algorithms the infrastructure validates (chain, firmware signing, code
   signing if visible). Servers/libraries that hard-refuse unknown algorithms
   (Dilithium, SPHINCS+, ML-DSA) will need dual-cert or hybrid certificates
   during migration — flag cert-chain rigidity as a migration blocker.
   *Check:* Documentation note per host: flexible vs rigid cert validation.

5. **Frame HNDL relevance per data type.** Classify what the endpoints
   protect: long-secrecy data (state secrets, health, IP, financial
   archives, encrypted backups) = high HNDL value — classical-only key
   exchange is an active risk today; ephemeral session data (short-lived
   tokens, public content) = low HNDL urgency. Tie each classical-only
   endpoint to the data it carries.
   *Check:* Every flagged endpoint has a data-class label and HNDL rating.

6. **Write findings.** Produce a table: endpoint | kx groups | hybrid
   support | classical weaknesses | data class | HNDL rating | migration
   note. Reference concrete remediation (enable X25519MLKEM768 in
   OpenSSL 3.5+/nginx, hybrid certs, rotate SHA-1/RSA<2048).
   *Check:* Table complete, every row has a recommendation.

## Pitfalls

- Hybrid group names differ by version: X25519Kyber768 (draft/IETF era,
  Chrome 116-123) vs X25519MLKEM768 (Chrome 124+, OpenSSL 3.5). Test both.
- A server negotiating TLS 1.3 does not imply PQ readiness — all default
  TLS 1.3 groups are classical.
- `nmap --script ssl-enum-ciphers` doesn't probe PQ groups; don't treat its
  output as a PQ verdict.
- HNDL ratings are contextual: ask what the traffic protects, not just what
  cipher it uses.
- Don't conflate PQ key exchange ( Confidentiality/HNDL fix) with PQ
  signatures (authentication; separate migration track, no harvest risk).

## Verification (MANDATORY)

1. **Fresh reproduce:** On a clean shell, rerun steps 1-2 against one
   endpoint; confirm the negotiated group and cipher output match your
   recorded findings.
2. **Negative control:** Probe a known PQ-hybrid-enabled endpoint (e.g.
   cloudflare.com) with the same `openssl -groups X25519MLKEM768` command
   and confirm your detection method correctly identifies hybrid support —
   proves the tooling distinguishes PQ vs classical.
3. **Artifact check (60s):** Open the report; confirm the endpoint table is
   complete, negotiated group names are verbatim from tool output (not
   assumed), and each row carries a data-class label and recommendation.
4. Verdict: **CONFIRMED** if reproduce matches, negative control detects
   hybrid correctly, and report is complete; otherwise **REJECTED**. Delete
   the report artifact on REJECTED.

## Handoff

- `crypto-attacks`: hand over concrete classical weaknesses found (SHA-1
  certs, RSA<2048, weak DH) for active attack testing.
- `threat-modeling`: feed HNDL ratings and data classification into the
  adversary-model pass (who captures today, decrypts in 5-10 years).
- `bug-bounty-reporting`: package classical-crypto findings (weak
  ciphers/certs) as submissions where in scope.
