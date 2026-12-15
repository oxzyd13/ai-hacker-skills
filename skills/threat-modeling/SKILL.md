---
name: threat-modeling
description: Threat modeling: STRIDE/LINDDUN, attack trees, gap analysis playbook
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [threat-modeling, stride, linddun, dfd, attack-tree, prioritization]
    related_skills: [bug-bounty-recon, bug-bounty-reporting, llm-app-pentest]
---

# Threat Modeling

Decompose a system into a DFD, enumerate STRIDE and LINDDUN threats per element, build attack trees for high-value assets, then gap-analyze the result against the repo's pentest skills and prioritize what to test first.

## When to Use

- Starting an engagement and deciding what to actually test, before touching the target.
- Turning a recon surface map (bug-bounty-recon) into a concrete test plan.
- Justifying finding severity/impact — threat models anchor the claims in reports.
- Answering "what did we not test?" via the gap analysis.

## Procedure

1. **Decompose the system into a DFD.** Four element types: external entities (users, admins, third parties), data stores (DBs, buckets, caches, uploads), data flows (HTTP, queues, RPC, sync jobs), processes (APIs, workers, auth services). Mark every **trust boundary** where data crosses privilege or network zones (edge→app, app→DB, user→admin panel, CI→prod). Number elements (E1, S1, F1, P1, TB1) — later steps reference these IDs. *Check:* every flow in the recon endpoint/asset list maps to a DFD element and crosses a marked boundary.

2. **Enumerate STRIDE per element.** For each element: what can be **S**poofed (identity claims), **T**ampered (data in transit/store), **R**epudiated (no audit of who did what), **I**nformation-disclosed, **D**enied (availability), or **E**levated in privilege? Map each threat to a concrete technique and a repo skill: S → auth-bypass (broken auth, JWT flaws, IDOR); T → infra-pentest (config/host tampering); R → xss and log review (payload provenance, missing audit trails); I → sqli and cloud-sec (unauthorized reads, bucket exposure); D → race-condition and rate-limit tests; E → privesc skills. Format each as `E2/TB3: forge session cookie → S → auth-bypass`. *Check:* every element has at least one threat per applicable STRIDE letter, each with an element ID.

3. **Run LINDDUN for privacy threats.** On PII-bearing flows/stores: **L**inkability — actions linkedable across sessions/users? **I**dentifiability — records tied to real persons (PII in logs, predictable IDs)? **N**on-repudiation — weak attribution lets users deny actions? Plus D (deniability), U (undetectability), breach of privacy. These are mostly negative findings (absent controls) — phrase as "no mechanism prevents X". *Check:* every PII store and cross-user flow has ≥1 L/I/N candidate.

4. **Build an attack tree per high-value asset.** Pick the 1–3 assets that matter most (auth DB, payment flow, admin panel, token store). Root = asset; children = paths to it (stolen creds, sqli, SSRF from LLM app, cloud misconfig); leaves = cheapest concrete step from recon. Annotate leaves with feasibility (known / chain-required / speculative) and impact; prune branches recon showed unreachable. *Check:* every leaf has a matching test technique; the cheapest root-to-leaf path is identified — it is your first test.

5. **Gap analysis against pentest skills.** List repo testing skills (auth-bypass, sqli, xss, infra-pentest, cloud-sec, race-condition, privesc, jwt-deepdive, mobile-reversing, web-exploitation, llm-app-pentest, firmware-iot). For each STRIDE/LINDDUN threat class, mark whether a skill tests it. Uncovered classes become gaps: `gap: D-threats on WebSocket flows — no matching test skill` — find an ad-hoc test or flag as untested in the report. *Check:* gaps are derived by rereading the threat table and crossing off every covered row, not from memory.

6. **Prioritize into a test plan.** Score each threat: severity (impact on high-value asset) × exploitability (leaf feasibility from step 4). High/high goes first and feeds bug-bounty-reporting (impact statement written from the model, not guessed). High severity / low exploitability gets a chain attempt (e.g. llm-app-pentest SSRF → cloud-sec metadata). Low both goes to the report's "not tested" section. *Check:* plan is ordered by score and every high/high threat has a named next action.

## Pitfalls

- Modeling features instead of trust boundaries — threats live at crossings; a DFD without marked boundaries yields nothing actionable.
- STRIDE as checkbox: one generic threat per letter ("info disclosure possible") with no element ID or technique. Keep the ID + technique format.
- Ignoring non-HTTP flows: queues, cron jobs, CI pipelines, admin backchannels — where tampering and elevation live; recon usually skips them.
- Letting LINDDUN into the bounty report: privacy threats without a security-control violation usually aren't valid bounty findings — keep them separate.
- Prioritizing by severity only: critical impact behind an unobtainable precondition wastes the engagement; always multiply by exploitability.

## Verification (MANDATORY)

1. **Reproduce from zero in a fresh session:** re-derive the DFD element list and STRIDE table from recon artifacts alone in a new session, quoting raw recon output (endpoint lists, inventories) beside each element — quoting the earlier model or tool-UI summaries back does not count.
2. **Negative control:** take one accepted threat and confirm it fails when a component is removed — delete the trust boundary or skill mapping and show the threat row becomes incoherent; if every threat survives arbitrary deletion, the table is decoration.
3. **Artifact check re-run after 60s:** reopen the threat-model file (DFD, STRIDE/LINDDUN tables, attack trees, gap list) ≥60s after writing; re-run the element-to-recon mapping and confirm counts match (every element still has threat rows, every gap still lacks a skill match).
4. **Classify and prune:** label each threat CONFIRMED (element + technique + skill mapping all verified against recon) or REJECTED; delete REJECTED rows from the report draft before handoff.

## Handoff

- **report-writing-mastery** — severity/impact narratives come from attack-tree impact annotations and the prioritization matrix.
- **llm-app-pentest** — LLM/agent surfaces in the DFD (prompt-injection entry points, tool-calling flows across trust boundaries) get dedicated testing; SSRF-from-LLM chains feed the I-threat class.
- **bug-bounty-reporting** — the prioritized high/high list becomes the report skeleton; include the gap analysis verbatim so untested classes are disclosed.
