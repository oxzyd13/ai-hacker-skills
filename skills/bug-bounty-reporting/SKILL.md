---
name: bug-bounty-reporting
description: "Writing, appealing, resubmitting bounty reports; CVSS."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [reporting, cvss, bounty, triage]
    related_skills: [report-writing-mastery, duplicate-triage, security-contact-discovery]
---

## Use when
Writing, formatting, appealing, or resubmitting a bug bounty report (Bugcrowd, HackerOne, Intigriti) — triage rejections, proof-of-concept quality, disclosure etiquette.

## Always-on rules

- Write reports as numbered, copy-pasteable reproduction steps with a screenshot per step. A script or video PoC is an ADDITION to written steps, never a replacement — triagers assess from the written steps, not from watching your recording.
- Strip marketing tone. No long persuasive bullets, no 'impact framing essays'. Fact, endpoint, steps, impact list. Narrative length is a top trigger for 'looks AI-generated' rejections.
- Make request/response identifiers self-verifying: the response ID shown in the victim/target view must exactly match the ID the attacker sent. Unexplained ID mismatches make the triager suspect self-replay (attacker and victim are the same session) and reject without asking.
- Reconcile every claim in the report against the PoC: if the transcript shows something different from what the Impact section claims (e.g. a response delivered inline to the attacker instead of into the victim stream), rewrite the claim to match observed behavior. Reframed-but-true beats claimed-but-unsupported.
- Rejection ≠ invalid bug. Before appealing, re-read the triager's message and classify: format problem (missing steps/screenshots) → resubmit with new format, not appeal.
- Appeals are short, non-defensive, and index evidence: name the section each requested element lives in. Do not argue or burn the 'request a response' quota on tone complaints; resubmission slots are usually cheaper than a second appeal round.
- When closing a PoC session, never suspend (Ctrl+Z) the victim/listener stream mid-demonstration — a suspended stream cannot receive injected responses, and the resulting output pattern looks exactly like self-replay.
- Replace URL template placeholders (<SID>, <TOKEN>) with the real value before recording or screenshotting a PoC; requests fired at placeholder values pollute the transcript with misleading 'accepted' responses.
- Deliver written deliverables (appeal drafts, resubmission reports) as copy-paste-ready files with screenshot placeholders the user fills in, not as chat prose.

## Procedure

1. Write the report using the numbered repro + raw evidence format below. *Check:* every repro step replayed verbatim before submission.
2. Score with the CVSS rubric in the next section. *Check:* each vector component justified in one line.
3. Appeal rejections with evidence deltas, not opinion. *Check:* the appeal quotes new repro output the triager hasn't seen.

## CVSS scoring & severity negotiation
- Propose your own CVSS v3.1 vector in the report (never leave it blank): pick the vector deliberately — AV:N/AC:L/PR:L/UI:N for typical IDOR/auth bugs; justify C/I/A ratings in one line each from observed impact, not potential worst case.
- Report the vector like: `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:L/A:N` + a one-sentence rationale. Triage defaults to the lowest plausible score when the analyst has to do the work themselves.
- Severity downgrade pushback: re-read their score's vector vs yours, diff the components, and reply with the specific component disagreement (e.g. "PR:N vs PR:L — the endpoint requires no account at all, here's the unauthenticated curl"). Component-level arguments get re-scored; "I think it's higher" does not.
- When they claim "works as intended": show the security boundary the feature crosses (user A data via user B, client-trusted value) with the req/resp pair — that reframes it as access control, not feature design.
- Bonus eligibility (bounty tables usually scale with severity): name the severity tier your vector lands in and quote the program's reward table row. Keep it factual; ask, don't demand.

## References

- references/mcp-sse-hijack-poc.md — MCP SSE sessionId hijack: how the transport actually behaves vs. what to claim in a report.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session: every reproduction step in the report is replayed, raw output quoted — tool-UI summaries don't count.
2. Negative control: the report's inert variant must fail exactly as documented, or the report is not sent.
3. Artifact check: re-verify the finding 60s before submission and re-validate the reporting route (contact live).
4. Classify every included finding CONFIRMED (evidence quoted) or REJECTED (reason quoted) — rejected ones never reach the report.

## Handoff
- No reporting route → `skills/security-contact-discovery` for the disclosure path.
- Duplicate risk → `skills/duplicate-triage` before submitting.
- Depth for severity justification → `skills/report-writing-mastery`.
