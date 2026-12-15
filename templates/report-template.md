# [SEV-x] [Title: vuln + location] — <target>

**Finding ID:** <date>-<short> | **Status:** CONFIRMED | **Asset:** <url/host>

## Summary
One paragraph: what the vuln is, where, and the direct impact. No hypotheticals.

## Severity
CVSS vector: `CVSS:3.1/...` (justify each component in one line)
Why this severity, in one sentence referencing the impact chain — not the technique.

## Reproduction (from zero)
1. `curl <exact request>` — raw request
2. Raw response (full body/headers, quoted)
3. Negative control: <inert variant> → expected safe response, quoted
4. Artifact re-check after 60s / re-login: PASS/FAIL with output

## Impact chain
What this unlocks next (chain: finding → next skill). Concrete data shown, not "possible access".

## Affected versions/scope
Where it works, where it doesn't.

## Remediation
One paragraph, specific to the code path.
