---
name: cicd-pipeline-sec
description: "CI/CD attacks: GitHub Actions/GitLab CI misconfig, secrets, runner abuse"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, supply-chain, cicd, github-actions]
    related_skills: [dependency-supply-chain, cloud-sec, osint-deepdive]
---

# CI/CD Pipeline Security

Attacking the build system: GitHub Actions / GitLab CI misconfigurations, workflow injection, secret leakage, self-hosted runner abuse, artifact poisoning. Use when recon surfaced `.github/`, `.gitlab-ci.yml`, Jenkins URLs, or when a target has a public repo feeding its production deployments.

## When to Use
- Public/private repos with visible workflows, CI dashboards reachable from recon (Jenkins, TeamCity, GitLab CI), or artifact registries (GHCR, npm/GitHub Packages) tied to the target.

## Procedure
1. **Enumerate workflow surface.** Clone or fetch the repo tree; list `.github/workflows/*.yml`, `.gitlab-ci.yml`, `Jenkinsfile`, `.circleci/`. For each, note triggers (`pull_request_target`, `issue_comment`, `workflow_dispatch` with inputs) and the secrets referenced.
   Check: table of trigger → secrets/permissions used.
2. **Hunt workflow injection.** Any workflow interpolating untrusted context (`${{ github.event.*.body }}`, branch names, PR titles, issue comments) directly into `run:` executes with the repo token. Craft a PR title/body containing ``${{ github }}; curl <collab>`` style payloads and watch the runner log/callback.
   Check: `pull_request`/`issue` event triggers a callback from the runner — quote the Actions log line.
3. **Pull-request token abuse.** `pull_request_target` runs the BASE branch's workflow with a read-write `GITHUB_TOKEN` and a checkout of the attacker's code if the workflow does `actions/checkout ref: ${{ github.event.pull_request.head.sha }}` before running scripts — open a benign PR that executes hostile code from your fork.
   Check: fork code executed in the base repo context; note which secrets `GITHUB_TOKEN` could reach (releases, packages).
4. **Secret & artifact leakage.** Grep history (git log -p, not just HEAD) for baked-in keys; read public job logs of failed runs for echoed secrets; download build artifacts (often world-readable) and inspect for env dumps, `.env` bundles, `npm config` files with registry tokens.
   Check: at least one key artifact recovered, classified (live token vs stale).
5. **Self-hosted runner abuse.** If a repo using `self-hosted` label accepts PRs from forks (or a public repo): fork PRs execute arbitrary code ON THE COMPANY'S RUNNER — cloud metadata (169.254.169.254), Docker socket, cached AWS keys in env, sibling-network pivot. Chain with `ssrf-cloud-deepdive`.
   Check: from the runner session, list reachable internal services/creds; document one concrete escalation.
6. **Register abuse (report-level):** verify whether `workflow_dispatch`/`repository_dispatch` inputs are sanitized, and whether non-admins can trigger workflows on protected branches via branch-name tricks.

## Pitfalls
- `pull_request` (without `_target`) gets a read-only token and no secrets — don't report a false RCE from it; only `pull_request_target`/`workflow_call` secrets usage counts.
- GitHub masks secret VALUES in logs but not derived strings (base64 of a secret, sliced hex) — compute variants when grepping logs.
- Self-hosted runner verdict depends on whether the org isolates ephemeral runners; check runner labels in workflow files first.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session; quote raw workflow YAML, the Actions run log, and the callback — not a summary of what the log UI showed.
2. Negative control: run the same injection via a context the workflow does NOT interpolate (e.g. a PR description on a workflow reading only `github.event.pull_request.title` while you inject into the body) — no callback; and confirm your callback endpoint is live by triggering it yourself.
3. Artifact check: re-test a recovered token after 60s (CI secrets rotate; `GITHUB_TOKEN` expires with the job) and re-auth before claiming reach.
4. Classify each finding CONFIRMED (log line + callback quoted) or REJECTED (reason: read-only token, runner already ephemeral, event never fired). Delete rejected items.

## Handoff
Runner foothold → `network-pivot`; cloud creds found → `cloud-sec`; malicious-package angle → `dependency-supply-chain`; findings → `bug-bounty-reporting`.
