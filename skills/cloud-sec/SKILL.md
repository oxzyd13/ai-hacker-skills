---
name: cloud-sec
description: "Cloud security testing: S3/Azure/GCP misconfigs, metadata SSRF, IAM."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [cloud-security, aws, s3, azure, iam]
    related_skills: [web-exploitation, api-hacking, osint-deepdive]
---

# Cloud Security Skill

## When to Use
- Testing cloud misconfigurations: public buckets, metadata-service SSRF, exposed cloud services, IAM weaknesses.

## Playbooks

### Storage misconfig (test first — highest frequency finding)
1. Enumerate bucket names from the domain + org name + JS bundles (`s3.amazonaws.com`, `storage.googleapis.com`, `*.blob.core.windows.net` patterns in code).
2. For each candidate bucket: anonymous `GET /` (list), `GET /<file-from-site>` (read), `PUT` (write — test with a benign empty object only, never overwrite existing keys). *Check = listing or successful PUT response quoted; then verify file readable at public URL.*
3. Azure blobs: test `?restype=container&comp=list` anonymous; GCS: `storage.googleapis.com/<bucket>` listing + per-object ACL.

### Metadata SSRF (via `web-exploitation` SSRF playbook)
- Point the SSRF at `http://169.254.169.254/latest/meta-data/` (AWS), `http://metadata.google.internal/computeMetadata/v1/` (GCP needs header `Metadata-Flavor: Google`), `http://169.254.169.254/metadata/instance` (Azure).
- IMDSv2 note: AWS responses demanding a token header are a GOOD sign (protected). Report only if metadata actually returns without a session token.
- *Check = instance metadata JSON quoted, one request only. Never dump credentials beyond demonstrating the read path exists.*

### Exposed cloud services
- Unauth databases/object stores found via Shodan (`osint-deepdive` step 3): connect read-only, screenshot listing, disconnect. One SELECT/GET as proof, no dumps.
- Public secrets in cloud config files (`.env`, `terraform.tfstate`, `appsettings.json` in exposed buckets/web roots): each key gets a single harmless liveness test, then classified live/dead.

### IAM logic (on assets you own)
- Overly permissive policies: `aws iam list-attached-user-policies`-style audit; look for `Action: "*"` and cross-account trust in role assume policies.
- Privilege escalation paths: `iam:PassRole` + service permissions (`CreateAccessKey`, `CreatePolicyVersion`, lambda `UpdateFunctionCode`) — enumerate against known escalation graphs, confirm with `--dry-run` where supported, only actually escalate in your own lab account.

## Verification (MANDATORY)
1. Each misconfig re-proven in a fresh command with raw output quoted; bucket findings re-checked the same day (fixes roll out fast).
2. Negative control: an equivalent correctly-configured bucket/service must respond differently — proves the check works.
3. Credentials-liveness claims: single benign call, output quoted, key truncated in notes (`AKIA...XXXX`).
4. `CONFIRMED` / `REJECTED` tags with evidence, as in every other skill.

## Pitfalls
- CloudFront/Azure Front Door in front of the bucket returns 403/404 for everything — test the storage origin host directly, not only the CDN edge.
- Some orgs have wildcards (`*.s3.amazonaws.com` with predictable names): verify the specific bucket belongs to the target (contains their app data) before reporting — random buckets are out of scope.
- GCP metadata is unreachable without the `Metadata-Flavor: Google` header; a missing-header failure is not proof of "no SSRF".

## Handoff
- Metadata SSRF succeeded → treat as `web-exploitation` SSRF finding chain, report via `bug-bounty-reporting`.
- Cloud keys found → single liveness test, then document (see Verification) and report.
