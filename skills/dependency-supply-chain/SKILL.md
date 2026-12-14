---
name: dependency-supply-chain
description: "Supply-chain: typosquatting, dependency confusion, malicious package detection"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, supply-chain, npm, pypi]
    related_skills: [cicd-pipeline-sec, ctf-playbook]
---

# Dependency Supply-Chain Attacks

Compromising builds through package registries: typosquatting, dependency confusion, hijacked maintainer accounts, malicious postinstall scripts, and detection of poisoned packages. Use when a target publishes internal packages with public-registry names, or when auditing a codebase's dependency tree.

## When to Use
- npm/PyPI/RubyGems/Go/Docker Hub ecosystems; internal package names guessed or leaked from `package.json`, `requirements.txt`, `go.mod`, build logs.

## Procedure
1. **Harvest internal names.** From public repos, READMEs, build errors, or a leaked `package-lock`/`pip freeze`, list packages whose names look internal (`@company/core`, `company-utils`, internal-only Python modules). Registries are global namespaces — `@company` scoped npm packages are safe on npmjs but unscoped `company-core` on PyPI is claimable.
   Check: list of internal-only package names per registry.
2. **Test dependency confusion (safe-by-default).** Register a placeholder package under an unclaimed internal name with a version FAR higher than any real internal version (e.g. `99.0.1`) and a no-op postinstall that only calls your callback URL with hostname/user (no destructive payload). Private registries without an upstream deny-list will fetch it.
   Check: callback from the target's build machine within one CI run — quote the callback metadata.
3. **Audit existing dependencies for poisoning.** For each dep in the lockfile: compare published tarball hash to the lockfile (`npm audit signatures`, `pip hash-checking`), diff the last published version's `setup.py`/`postinstall` for network/exec calls (`scripts` in package.json), check maintainer change dates near the release (`npm view <pkg> time maintainers`), and look for known patterns: `child_process` in install scripts, obfuscated eval, typosquatted neighbor names (`request` vs `reqeust`, `python-dateutil` vs `python-dateutl`).
   Check: each suspicious package gets a verdict: benign / suspicious / malicious, with the script line quoted.
4. **Typosquat coverage.** Enumerate plausible misspellings of the target's brand and its popular deps (`jq` → `jqjs`, `numpy` → `numpi`); check registry availability and whether such packages exist with fresh publish dates.
   Check: list of live typosquat candidates (informational; also worth reporting if a target already depends on one).
5. **Detection pipeline for ongoing monitoring:** subscribe to registry feeds (PyPI/npm publish streams), auto-diff new versions of tracked packages (unpack tarball, `diff -r` against previous), and alert on install-script additions. Keep it stateless: one script, one config of watched packages.

## Pitfalls
- A higher version on the public registry is fetched ONLY if the private registry allows fallback to public (npm does by default, `pip --extra-index-url` setups do) — a callback-less test doesn't prove confusion impossible; check the tooling config you recover from build logs.
- Scoped npm (`@org/pkg`) can be claimed only by the org — dependency confusion applies to unscoped and to non-npm ecosystems; PyPI has no scopes at all.
- Hash-pinned lockfiles defeat version-confusion but not hijacked-maintainer updates (the hash in the lockfile gets updated by a legit-looking commit).
- Keep test packages inert and removed after the test; a callback-only payload is the standard non-destructive proof.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session; quote the raw callback payload and registry metadata (publish time, version) — not the registration UI's claims.
2. Negative control: run the same install on a correctly isolated mirror config (public fallback disabled) — no callback; and fire your callback URL manually — it must be live, proving silence isn't endpoint failure.
3. Artifact check: re-query the registry after 60s (registry caches and CDN can show a stale "unclaimed" state) and re-run the audit on a re-fetched tarball — verify hash match again.
4. Classify each finding CONFIRMED (callback/hash diff quoted) or REJECTED (reason: fallback disabled, package actually existed, hash matched). Delete rejected items.

## Handoff
Build-machine callback → `cicd-pipeline-sec`; runtime foothold → `network-pivot`; findings → `bug-bounty-reporting`.
