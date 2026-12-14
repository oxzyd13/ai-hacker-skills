---
name: duplicate-triage
description: "Pre-submit triage: check Hacktivity/public disclosures to avoid duplicates"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, bug-bounty, workflow, reporting]
    related_skills: [bug-bounty-reporting, bug-bounty-recon, osint-deepdive]
---

# Duplicate Triage (Pre-Submit)

Before writing a report, check whether the finding is already known — public disclosures, HackerOne Hacktivity, prior bounty write-ups, and the program's own history. Wasted reports kill reputation-weighted invites; 10 minutes of triage saves a "Duplicate" auto-close.

## When to Use
- After every confirmed finding, immediately before drafting the report.

## Procedure
1. **Build the search keys.** From your finding extract: the vulnerable endpoint/parameter path, the vulnerability class name (CWE-style: "IDOR on /api/v2/orders/:id", "S3 bucket takeover"), the affected product names/domains, and the vendor's own security-page wording. Each key becomes one query.
   Check: 4+ distinct search keys written down.
2. **Sweep disclosure sources** (run the queries in parallel rounds):
   - HackerOne Hacktivity (site search + `hackerone.com/hacktivity?q=`), Bugcrowd disclosure, Intigriti hall of fame/bugs.
   - Google/GitHub: `"<domain>" "<vuln class>" site:medium.com | site:infosecwriteups.com | site:github.com`, vendor engineering blogs.
   - Twitter/X and Telegram bounty channels for fresh-but-unpublished chatter (a mention counts as likely-known).
   - CVE/NVD and exploit-DB for the product, and the vendor's own changelog/patch notes for the component.
   Check: each source listed as swept with a hit/none result.
3. **Diff against your finding.** For each hit: same root cause? same endpoint? same fix? A different endpoint or a chained escalation (your finding = known bug + NEW impact) is NOT a duplicate — note exactly what's new.
   Check: verdict per hit: duplicate / related-not-duplicate / unrelated, with the reason.
4. **Check program-specific signals:** the program's disclosure policy, a public `reports` tab, previous "known issue" resolutions mentioning the component, and any "we know about X" language in their docs. Security-txt and previous patch commits (`git log` on their public repos) often reveal it's already fixed → stale report.
   Check: known-issues note present in the draft header or a clean sweep.
5. **Write the draft with differentiation built in.** If related public work exists, open the impact section with what your finding ADDS (new endpoint, deeper chain, wider impact) and cite the older disclosure explicitly — triagers reward reports that show awareness.
   Check: draft carries a "novelty" line referencing (or noting absence of) prior disclosures.

## Pitfalls
- Hacktivity shows only ~5% of reports; no public hit ≠ not reported. Weigh program age and how popular the asset is — a main-domain auth bug on a 5-year-old program is almost certainly known; a niche subdomain logic bug is not.
- Patched-in-code ≠ not-a-duplicate: check whether the fix exists on the LIVE app. If it's live-vulnerable but a public write-up exists, that's a "regression/reintroduced" report, not a duplicate.
- Don't let triage drift into new testing — a found fix or an unrelated bug goes into the notes file for the next round, not into this report.

## Verification (MANDATORY)
1. Reproduce the triage from zero in a fresh session; quote the exact queries and the top raw results per source (not a remembered summary).
2. Negative control: run one deliberately false key (your endpoint + a class you did NOT find) — it must yield no relevant hits, proving your matching isn't over-broad.
3. Artifact check: re-run the top query 60s+ later (Hacktivity indexes lag; new disclosures appear daily) and re-login to gated views before finalizing the verdict.
4. Classify the verdict CONFIRMED (duplicate evidence quoted: report ID/link) or REJECTED (keep the report; record the reason you judged it novel). Delete rejected claims like "no public record exists" that you can't back with the actual sweep log.

## Handoff
Clean verdict → `bug-bounty-reporting` for the draft. Novel-but-related findings → notes file feeding the next `bug-bounty-recon` round.
