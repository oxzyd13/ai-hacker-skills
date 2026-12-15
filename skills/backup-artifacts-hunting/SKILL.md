---
name: backup-artifacts-hunting
description: Backup hunting: .git exposure, .env, dumps, wordlist strategy
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
tags: [recon, web, backups, git-exposure, wordlists, infosec]
related_skills: [osint-deepdive, cloud-sec, web-exploitation, bug-bounty-reporting]
---

# Backup Artifacts Hunting

## When to Use
- Starting enumeration on a web target and want low-hanging source/config leaks.
- You have a directory listing, 403 responses, or a suspected exposed VCS directory.
- A framework hint (SVN, Java/WEB-INF, Rails, Django) suggests versioned or temp artifacts.
- Historical URLs from Wayback show old paths worth re-checking on the live host.

## Procedure

### 1. Discover artifact paths
Use dirsearch/ffuf with focused wordlists, not the default mega-list:

- Legacy backups: `--suffixes .bak,.old,.zip,.tar.gz,.sql,.inc,.swp` on file-appended mode
- VCS/config dirs: `.git/`, `.svn/`, `.hg/`, `.env`, `.env.local`, `.env.production`, `.DS_Store`, `WEB-INF/web.xml`
- Editor/temp: `index.php~`, `.index.php.swp`, `*.orig`, `*.rej`, `.#filename`
- Known wordlists: `SecLists/Discovery/Web-Content/backup-files`, `Common-DB-SQL-Backups`, `big.txt` + custom suffixes
- Tool: `dirsearch -u https://target -w backup-files.txt -e bak,old,sql --no-color`

*Check: any 200/403/301 on `.git/`, `.env`, `.svn/`, or a dump file — 403 may still mean the directory exists; try `/.git/config` directly.*

### 2. Reconstruct from .git exposure
```bash
# Preferred: full object reconstruction
git-dumper https://target/.git ./recovered-repo

# Fallback: wget mirror then git
wget -r --no-parent --mirror -R index.html https://target/.git/
cd recovered-repo && git checkout -- .
```
- Inspect `git log --all`, `git branch -a`, `git reflog` — deleted commits often hold secrets.
- If only a few objects fetched, enumerate `objects/info/packs` and `objects/info/alternates`; alternates may point to another fetchable path.
- Verify dangling objects: `git fsck --lost-found`.

*Check: repo has a valid HEAD, at least one checkout succeeds, and `git log` shows real commit history (not a single fake commit).*

### 3. Parse .env and validate every secret found
- `.env` fields: `APP_KEY`, `DB_PASSWORD`, `AWS_ACCESS_KEY_ID`, `JWT_SECRET`, SMTP creds, third-party API keys.
- **Validate LIVE**: a key string in a file proves nothing.
  - AWS: `aws sts get-caller-identity` with the pair.
  - SMTP: `swaks --to test@localhost --server host:587` or a TLS login probe.
  - Generic APIs: one authenticated GET against the vendor's `/me`-style endpoint.
- Malformed-looking secrets (whitespace, trailing quote): rebuild the DNS/host pattern like a DNS record check — quote placement and variable interpolation (`"key_$DEFAULT"`) silently corrupt values; compare the literal file bytes before concluding a secret is dead.

*Check: each secret categorized EXTRACTED vs LIVE, with the exact command used to validate.*

### 4. Database dumps and open-port dumps
- Files: `*.sql`, `*.sqlite`, `*.mdb`, `dump.sql.gz`, `mongodb://` exports on web roots.
- Mongo: open port 27017 often serves `db.collection.find()` directly; `mongodump --host target`.
- Elastic on 9200: `_cat/indices` then scroll large indices.
- Compressed dumps: `zcat dump.sql.gz | grep -ai 'password\|token\|secret'` before full extraction.

*Check: dump parses (row counts) and contains at least one credential or PII class; record which.*

### 5. Cloud storage and framework artifacts
- S3: name candidates from the org name, app names, and words in JS bundles; check bucket names via `https://<name>.s3.amazonaws.com` and error signatures; list `?list-type=2` if public.
- GCS: `https://storage.googleapis.com/<bucket>/` directory probe.
- Framework artifacts: `.svn/entries` (old format is plaintext, gives full file list), `.svn/wc.db` (new format — parse with sqlite), `.DS_Store` (parse with `python-dsstore` for directory names), `WEB-INF/` (Tomcat: `WEB-INF/web.xml` + classes).
- Wayback: `http://web.archive.org/cdx/search/cdx?url=target/*&output=json&filter=statuscode:200` — old backup filenames appear here; re-test them on the live host.

*Check: candidate buckets/files from step 5 tested with a direct request and result recorded (public / auth-required / not found).*

## Pitfalls
- `.git/HEAD` returning 200 does not mean objects are downloadable; test `/.git/config` and one object pack first.
- Blind 404s: many servers block directory listing but serve direct files — always request full filenames, never rely on dir mode alone.
- WAFs rate-limit bruteforce: throttle dirsearch (`--delay`), keep per-request suffix counts sane, and prefer targeted lists.
- `.swp` files use Vim CryptSwap padding in newer Vim versions — recovery needs `vim -r`, not raw string extraction.
- `.env` values may be base64 or JSON blobs; don't treat unparseable strings as garbage.
- Case matters on object storage: `dump.sql` and `Dump.sql` are different objects.

## Verification (MANDATORY)
1. Fresh reproduce: rerun the exact discovery command from a clean terminal and confirm each hit still resolves.
2. Negative control: request a path that must not exist (`/zzz-not-a-real-backup.bak`) and confirm 404 — proves the 200s aren't a catch-all or SPA fallback.
3. 60s artifact check: within 60 seconds of the last request, re-run the top-10 hit list and confirm responses unchanged (no soft 404 flapping).
4. Verdict: write `CONFIRMED: <artifact> -> <validated secret/leak>` or `REJECTED: <artifact> -> soft 404 / dead secret`, then **delete the downloaded dumps and recovered repos** from the workstation after documenting findings.

## Handoff
- Secrets validated LIVE -> `password-attacks` for rotation/blast-radius testing, `cloud-sec` for cloud key impact.
- S3/GCS findings -> `cloud-sec`.
- Exposed API keys and endpoints -> `api-hacking`.
- DNS/domain footprint and historical data enrichment -> `osint-deepdive`.
- Report findings -> `bug-bounty-reporting`.
