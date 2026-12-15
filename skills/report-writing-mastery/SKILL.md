---
name: report-writing-mastery
description: Severity craft, triage appeals, duplicate defense for bounty reports.
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, bug-bounty, reporting, severity, negotiation]
    related_skills: [bug-bounty-reporting, duplicate-triage, bug-bounty-recon]
---

# Report Writing Mastery

Advanced layer above `bug-bounty-reporting` (which covers report format and basics). This skill covers severity justification craft, surviving triage, evidence-based appeals, and duplicate defense. Load parent first for formatting rules.

## When to Use

- Severity must be argued (scoring disputes, "Informational" downgrades, CVSS disagreements).
- Triage pushback: "duplicate", "intended behavior", "no impact", "theoretical".
- Before submission: duplicate prevention pass and quality gates.
- Bounty escalation decisions: when to re-appeal, when to escalate, when to drop.

## Procedure

1. **Score the vector deliberately, component by component.** Write CVSS v3.1 first, report second. Justify each component from observed PoC behavior: AV from how the attack is delivered, AC from whether a side condition is needed, PR/UI from the actual session, C/I/A from what bytes you actually read/wrote/destroyed. Use S:C when the vuln crosses a trust boundary onto a different component (subdomain takeover, cache poisoning) — this alone moves scores a full tier.
   *Check:* every non-default vector component has a one-line justification quoting a PoC artifact (response body, log line, screenshot).

2. **Build the impact chain, not the impact claim.** A chain is: primitive → reachable asset → sensitive data/action → business consequence. E.g. IDOR (primitive) → `/api/invoices/<uuid>` enumeration (asset) → customer PII + payment amounts (data) → GDPR/PCI exposure (consequence). Each link needs PoC evidence; a chain with a weak middle link collapses under appeal. Business-context framing: check the program's scope page and app store listing for what the asset actually is (payments, health, gov) — stored XSS on a payments dashboard out-ranks one on a marketing blog, and the report should say which.
   *Check:* impact chain written as 3-4 linked bullets, each with an evidence pointer.

3. **Structure the report to survive triage.** Numbered reproduction steps, one action per step, each copy-pasteable (curl or exact UI click). Include the raw request AND raw response for the critical step — headers, not just body. Attach a short PoC video (≤90s, no narration needed, timestamp in report) as an ADDITION, never a replacement. Environment notes: account tier used, dates, region constraints, affected-version range (`v2.3.0–v2.4.1` if versioned, else "current prod, observed 2026-12-15"). Declare repro rate honestly ("5/5" or "2/10, correlates with cache TTL") — undisclosed flakiness is the #1 cause of "could not reproduce" re-opens.
   *Check:* a triager with zero context can reach the impact in under 3 minutes using only the report.

4. **Duplicate-prevention pass before submit** (per `duplicate-triage`): search the program's disclosed reports, Hacktivity, and Google (`site:program.com "endpoint path"`). If a prior report overlaps, differentiate explicitly: "prior #1234 covered XSS in param X; this is the same sink via header Y with a different bypass" — a differentiated chain is not a duplicate; an undifferentiated one is.
   *Check:* search queries and dates recorded in the report's "Prior art checked" line.

5. **Handle triage pushback with evidence indexing, not argument.** Templates per rejection type:
   - "Duplicate": name the prior report ID, list 2-3 concrete differences (endpoint, privilege level, impact chain), offer to close if they disagree after review.
   - "Intended behavior": show the security boundary crossed (user A's data via user B's session, client-trusted value) with the req/resp pair — reframes design choice as access control.
   - "No impact": demonstrate the next chain link they didn't follow (PII → ATO via that token, XSS → admin session via CSP gap); attach missing evidence, don't re-assert.
   - "Theoretical": re-run the PoC live on their env, or record the exact objection step.
   Diff their proposed CVSS vector against yours component-by-component; argue only the disagreeing components. Read the program's escalation policy before a second round: most allow one formal appeal, then mediation. Never burn the appeal on tone.
   *Check:* appeal is <200 words, indexes evidence by section name, cites the policy clause.

6. **Track metrics and timebox escalation.** Log per report: submitted date, first response time, accepted/severity/bounty. First response 2-7 days typical; past the program's SLA, one polite status ping, re-ping at 2× SLA. Re-appeal only with new evidence or a demonstrable component-level scoring error. Accepted-report ratio and severity distribution reveal which programs reward your bug classes; spend recon effort there.
   *Check:* metrics file updated; every closed report has a one-line "what would have changed the outcome" note.

## Pitfalls

- Scoring from worst-case potential ("could lead to RCE") instead of observed impact — discounts credibility for the whole report.
- Chains padded with speculative links: one weak link invites rejection of the whole chain.
- Appealing "duplicate" without reading the prior report first — differences must be real.
- Re-appealing without new evidence — gets reputation-flagged after one appeal.
- Omitting environment notes: undisclosed account tier invalidates severity when triager replays with a free account.

## Verification (MANDATORY)

- **Fresh reproduce:** re-run the report's numbered steps verbatim on a clean session/account; every step must succeed as written. If a step fails, the report is stale — fix or re-test before submitting.
- **Negative control:** run the same steps with the vuln condition removed (patched value, wrong header, disabled flag) — must NOT reproduce. If it reproduces without the condition, the "impact" is baseline behavior and the report is wrong.
- **60s artifact check:** open the submitted artifacts (screenshots, video, logs) fresh; confirm each shows what the report claims, IDs match end-to-end, no placeholder values (`<TOKEN>`, `example.com`) leaked through.
- Verdict: **CONFIRMED** if all three pass; **REJECTED** if any fails — fix and re-verify, or discard the report draft.

## Handoff

- `bug-bounty-reporting` — parent: report format, PoC hygiene, resubmission mechanics.
- `duplicate-triage` — pre-submit duplicate search workflow (procedure step 4 depends on it).
- `threat-modeling` — for impact-chain construction when business context is unclear.
