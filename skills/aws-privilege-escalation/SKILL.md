---
name: aws-privilege-escalation
description: "AWS IAM privesc: sts, PassRole, key abuse, S3"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [aws, iam, privilege-escalation, sts, passrole, cloud, s3]
    related_skills: [cloud-sec, ssrf-cloud-deepdive, container-escape, bug-bounty-reporting]
---

# AWS Privilege Escalation

Hunt and execute IAM privilege escalation paths in AWS environments: enumerate the current identity, model the policy evaluation logic, then chain weak permissions (iam:PassRole, iam:CreateAccessKey, sts:AssumeRole, policy attachment, codebuild/glue/athena execution roles) into higher privilege. Includes metadata-credential harvesting and S3 data enumeration once access lands.

## When to Use
- Holding AWS credentials (access key, STS session, instance/task role) and the goal is more privileges: admin access, other accounts, higher data reach.
- Post-exploitation after SSRF/SSRF-cloud-deepdive metadata capture, container role theft, or leaked keys in repos/buckets.
- Mapping an org's AWS footprint (accounts, roles, S3 buckets with data) from an existing foothold.

## Procedure

1. **Identify the current identity.** Run `aws sts get-caller-identity` — records Account, Arn (user vs assumed-role), and UserId. Strip `assumed-role/<role>/<session>` to the role name; the account ID seeds S3/role guessing later.
   *Check:* Account ID + full ARN captured; you can state whether creds are a long-lived user key or a temporary STS session (check `aws configure list` / env for session token).

2. **Map permissions and simulate escalation.** Pull attached policies (`aws iam list-attached-user-policies`, `list-role-policies`, `get-policy-version`) or run `aws iam simulate-principal-policy --policy-source-arn <arn> --action-names iam:CreateAccessKey iam:PassRole sts:AssumeRole iam:AttachUserPolicy ...`. Feed the permission set into escalation logic (pmapper-style: a node escalates if it can reach a more-privileged node).
   *Check:* A list of Allowed actions exists, and every classic privesc action was explicitly simulated — not assumed.

3. **Execute the matching escalation path.**
   - `iam:CreateAccessKey` on other users → `aws iam create-access-key --user-name <target>` (find usernames via `iam list-users` if allowed, else lambda/S3 code or org conventions).
   - `iam:PassRole` + a compute service → lambda (`create-function` + `invoke`), EC2 (`run-instances --iam-instance-profile`), or codebuild (`start-build`) with a privileged role; run `aws sts get-caller-identity` INSIDE it to steal those creds.
   - `sts:AssumeRole` chains → `aws sts assume-role --role-arn <arn> --role-session-name x`, re-enumerate from the new identity, repeat hop by hop.
   - `iam:PutUserPolicy`/`AttachUserPolicy`/`CreatePolicyVersion`/`SetDefaultPolicyVersion` → attach AdministratorAccess or an old privileged policy version.
   - Glue/Athena/DataPipeline → attach a higher-privilege role to the job definition, exfil via job output/logs.
   - CodeBuild shell → buildspec echoing `$(aws sts get-caller-identity)` or hitting the codebuild agent credential endpoint.
   *Check:* New identity from `sts get-caller-identity` shows higher privilege (e.g. admin policy attached, different account) — raw output quoted, not inference.

4. **Harvest and handle metadata credentials.** Inside EC2/ECS/Lambda, hit `http://169.254.169.254/latest/meta-data/iam/security-credentials/<role>` (IMDSv2 requires `PUT .../latest/api/token` first, `X-aws-ec2-metadata-token` header), ECS `169.254.170.2/v2/credentials/`, Lambda env `AWS_ACCESS_KEY_ID`/`AWS_SESSION_TOKEN`. Export with `aws configure` or env vars; remember the session expires (typically 1–6h) — capture region and token too.
   *Check:* `sts get-caller-identity` under harvested creds returns a role ARN before relying on them.

5. **Enumerate S3 org data.** With elevated access: `aws s3 ls`, `s3api list-buckets`, account ID aliases; `s3api get-bucket-policy` on interesting buckets, targeted `s3 sync --dryrun` on data-looking prefixes (backups, dumps, `tfstate`, `.env`). Track what was read — file names + sensitive markers — in notes.
   *Check:* Listing of readable buckets plus at least one confirmed data object (keys/content sample) recorded.

6. **Run tooling for the full map.** Pacu (`enumerate` module then `whoami`/`privesc scan`), pmapper (`pmapper graph create; pmapper visualize`), Cloudsplaining (`cloudsplaining download; cloudsplaining analyze`) for a graph of all escalation edges the manual pass may have missed.
   *Check:* Tool output names at least one escalation edge or confirms none; cross-check against your manual list.

## Pitfalls
- `simulate-principal-policy` silently filters actions the principal can't even reference — also enumerate attached policies directly; the two views disagree often.
- PassRole without a compute-run permission is a dead end; the chain needs BOTH `PassRole` on the role AND a way to execute/inspect (lambda invoke, codebuild start, ec2 run + SSM).
- AssumeRole fails with cryptic `AccessDenied` when the trust policy's `Principal` doesn't include you — the error doesn't say whether the role exists; distinguish "role absent" vs "trust denied" via error wording and role enumeration.
- STS sessions from metadata/instance roles expire fast and are region-bound — re-harvest mid-engagement instead of assuming the first token still works.
- `iam:GetPolicyVersion` needs the version ID from `get-policy`, not the policy ARN alone; default version may differ from what's attached.
- CloudTrail records everything — every create-key/assume-role/put-policy is logged with source IP; expect detection and pace actions.

## Verification (MANDATORY)
1. Reproduce fresh: new session/profile, export creds clean, re-run `sts get-caller-identity` and the escalation command; quote RAW CLI output (ARN before → after) — agent-summarized claims don't count.
2. Negative control: run `simulate-principal-policy` with a known-Denied action (or try escalation as a deliberately role-less principal) and confirm the tooling reports Deny/failure — proves the check distinguishes escalated from not.
3. Artifact check: after 60s, re-verify the escalated access still works (temporary creds may already be expired; a reverted policy change may have propagated) and re-run `get-caller-identity` with the new creds from a clean shell.
4. Classify each escalation path CONFIRMED (raw evidence quoted: successful assume-role/create-access-key output) or REJECTED (with the exact error); delete REJECTED paths from the report draft.

## Handoff
- Broader cloud misconfig sweep across the account/org → **cloud-sec**.
- Role creds found via SSRF or instance metadata before IAM mapping → **ssrf-cloud-deepdive**.
- Container/task-role theft in EKS/ECS/Fargate → **container-escape**.
- Cracked or guessed console passwords / IAM user key rotation → **password-attacks**.
- Findings into a report (evidence, impact, paths) → **bug-bounty-reporting**.
