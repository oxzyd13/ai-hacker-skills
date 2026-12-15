---
name: sqli-deepdive
description: "SQLi deep dive: blind/OOB, WAF bypass, second-order, NoSQL, sqlmap tamers"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, security, sqli, injection]
    related_skills: [web-exploitation, api-hacking, password-attacks, bug-bounty-reporting]
---

# SQLi Deepdive

Adaptive SQL/NoSQL injection playbook: context detection, blind channels (boolean, time, OOB), WAF bypass encoding, second-order injection, and impact escalation to auth bypass or data exfil. Pick the channel the endpoint's response actually offers.

## When to Use
- Any parameter reaches a database query: search, filter, sort/order columns, IDs, JSON/XML body fields, headers (X-Forwarded-For logging), cookie values, or a REST/GraphQL resolver visible in error output.

## Procedure

1. **Detect the injection context.** Per parameter: quote/toggle (`'` vs `''`, `1` vs `1'`) and diff response lengths; math toggle (`2-1` vs `1` — same result means the value was evaluated as SQL); type confusion (`1' ORDER BY 1--`); error surfaces (DB error text, stack traces) that name the engine (MySQL/Postgres/MSSQL/Oracle/SQLite) — engine decides syntax and exfil primitives.
   *Check:* for each candidate, a request pair (baseline vs injected) with differing output is saved; note engine + context (string/numeric/ORDER BY/LIMIT).

2. **Choose the blind channel.** Visible diff → boolean-based (`AND 1=1` vs `AND 1=2`). No diff → time (`AND (SELECT sleep(5))` / `pg_sleep` / `WAITFOR DELAY` — baseline the endpoint's own latency first). Neither → OOB: MySQL `LOAD_FILE` + SMB/DNS, MSSQL `xp_dirtree`/`fn_xe_file_read_file`, Oracle `UTL_HTTP`/`UTL_INADDR`, Postgres `COPY ... PROGRAM` (superuser only). One unique OOB subdomain per parameter for attribution.
   *Check:* the channel returns per-bit data (boolean tree completes, delay measured >baseline, or OOB callback with encoded data).

3. **WAF/filter bypass by what's blocking.** Observe the exact block behavior (403 page = WAF name in headers/body; 500 = app filter) then: encoding (`%27`, double-encode `%2527`, unicode), comment tricks (`/**/` splitting keywords, `/*!50000select*/` MySQL), case + whitespace variants (`SeLeCt`, `%09`), chunked transfer to bypass body inspection, JSON escaping (`\u0027`), parameter pollution (HPP duplicate params, some parsers take first, others last), and replacing blocked keywords with engine equivalents (`mid()` for `substring()`, `<>` for `!=`).
   *Check:* the bypassed request returns data the blocked one didn't; log the working variant per filter.

4. **Second-order injection.** A value stored safely at insert time but re-used unsafely later: register with `name=' AND ...` payloads, then trigger a query that reads it (profile view, admin list, export, email merge). Delay/error payloads in the stored value confirm execution at read time.
   *Check:* the secondary page (not the form) shows the injected behavior — evidence pair is the stored value + the reading page's response.

5. **NoSQL variants.** MongoDB: `$ne`/`$regex` operator injection in JSON bodies and URL params (`?user[$ne]=&pass[$ne]=` → auth bypass; `$regex: ^a` extraction loop for password chars), `$where` JS injection if echoed, aggregation stage injection in GraphQL resolvers. Redis if exposed: `EVAL` via SSRF (`skills/ssrf-cloud-deepdive`).
   *Check:* bypass logs in as the target user or extracts a known string char-by-char with matching loop.

6. **Escalate impact.** Engine data files: `LOAD_FILE('/etc/passwd')`, `secure_file_priv` check, `INTO OUTFILE` → webshell if web-root writable (chain to `skills/rce-anything`), MSSQL `xp_cmdshell` (RCE), Postgres `COPY PROGRAM`. Hash dump (`mysql.user`, `pg_authid`) → `skills/password-attacks`. Auth bypass → log in as admin and enumerate `skills/api-hacking` style. Then `skills/bug-bounty-reporting`.
   *Check:* one reproducible chain documented: injection point → channel → data proof (a specific record quoted, not "access confirmed").

## Pitfalls
- `sqlmap` default is noisy and gets IP-banned mid-run: `--randomize --delay`, start with `--level=1 --risk=1` on ONE confirmed param, tamper list chosen from the observed filter (space2comment vs equaltbllike), never blanket-run all tampers.
- Time-based false positives on slow endpoints: re-measure baseline 3x, require consistent multiplier (5s payload → ~5s + baseline every time).
- ORDER BY/LIMIT context can't UNION — syntax like `ORDER BY (SELECT ...)` or `LIMIT 1,(SELECT...)` differs per engine; context misread is the top cause of "no vuln" conclusions.
- Second-order payloads die at input validation but execute anyway at read time — a "sanitized" form isn't evidence against second-order.
- GraphQL resolver injection hides behind a 200 response with `errors` in the body — always diff the JSON body, not just status.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session: replay the working request and quote the raw output (data row / delay log / OOB callback) — tool-UI summaries don't count.
2. Negative control: same request with inert payload (`AND 1=2` → `AND 1=1` swapped, or `'` → `''` properly escaped) must NOT show the injection behavior — proves the check detects real query control.
3. Artifact check: re-run after 60s and re-login — CDN/WAF caching and stale sessions fake success; the extracted data is re-verified with an independent channel if possible.
4. Classify every finding CONFIRMED (evidence quoted) or REJECTED (reason quoted) and delete rejected items from the report draft.

## Handoff
- Hashes dumped → `skills/password-attacks`.
- Shell achieved via xp_cmdshell/OUTFILE → `skills/rce-anything` then `skills/infra-pentest`.
- Admin session obtained → `skills/api-hacking` for internal API enumeration.
- Report → `skills/bug-bounty-reporting`.

## Scripts
- `scripts/tamper_list_gen.py` — generates WAF tamper variants of a SQLi payload as a plain line-per-payload list (or JSON with `--json`), ready for sqlmap custom tamper wrappers or curl loops.
  - Tampers: space2comment (`/**/`, double `/**//**/`), double URL-encode (`%2527`), unicode overlong (`%C0%A7` quote), alternating case, keyword substitutions (case variants, `||`/`&&`, `%53ELECT`-style hex escapes), plus combos (space2comment+case, space2comment+urlencode) and `--urlencode` to encode every output.
  - Usage: `python3 scripts/tamper_list_gen.py "' UNION SELECT user,password FROM users-- -"` → ~18 variants; `curl` loop: `for p in $(python3 scripts/tamper_list_gen.py "$P" --urlencode); do curl -s --get --data-urlencode "q=$p" "$URL"; done` (urlencode mode already percent-encodes; use raw mode with `--data-urlencode`).
  - Feed a list into a custom sqlmap tamper by reading the file and applying each as a transform, or use `--json` output for scripted drivers.
