---
name: azure-privilege-escalation
description: Azure privesc: Graph API abuse, managed identity, RBAC
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [azure, privesc, entra-id, graph-api, managed-identity, rbac, cloud-sec]
    related_skills: [cloud-sec, ssrf-cloud-deepdive, container-escape]
---

# Azure Privilege Escalation

Escalation paths in Azure AD (Entra ID) and Azure RBAC: identity enumeration, Graph API permission abuse, managed identity token theft, self-elevation, and key/listKey disclosure. Verify every path before reporting it.

## When to Use

- You hold any Azure credential: CLI login, service principal secret/cert, managed identity access, or a stolen token.
- You enumerated Azure resources (via cloud-sec) and need to climb from a limited role to Global Administrator, Owner, or subscription-wide Contributor.
- Assessing managed-identity-bearing workloads: App Service, Functions, VMs, Automation Accounts, AKS pods.

## Procedure

1. **Enumerate current identity and privileges.** `az account show`, `az account list`, `az ad signed-in-user show`, `az role assignment list --assignee <id> --all`. On Windows/VM access: `whoami /priv` and `whoami /groups` for local privesc chaining. Grab a token: `az account get-access-token --resource https://graph.microsoft.com`; from inside a VM use IMDS: `curl -s -H Metadata:true "http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://management.azure.com/"`. Compare AzureAD (MSOnline/AzureAD modules, Graph v1.0) vs Az PowerShell (Microsoft Graph profile) — the modules hit different endpoints and expose different objects. *Check:* you can name the identity, its object id, its directory roles, and its Azure role assignments from raw tool output.

2. **Map Graph API abuse paths.** With `Application.ReadWrite.All`: add a credential to a privileged service principal — `az ad app credential reset --id <app-id>` or via Graph `POST /servicePrincipals/{id}/addPassword` — then sign in as it. With `RoleManagement.ReadWrite.Directory`: grant the app `RoleEligibilityScheduleRequests`/`RoleAssignments` in directory scope (PIM-aware tenants may require activation). With `AppRoleAssignment.ReadWrite.All`: assign the app Graph app roles like `Directory.Read.All` on itself. Enumerate first with ROADrecon (`roadrecon auth ... ; roadrecon gather ; roadrecon gui`) — its ACL analysis surfaces these chains. *Check:* the target permission appears in `/me/appRoleAssignments` or the SP's `appRoles`, and the escalation token decodes with the new role claim.

3. **Harvest managed identity tokens.** App Service/Functions: fetch `MSI_ENDPOINT`/`IDENTITY_ENDPOINT` + `MSI_SECRET`/`IDENTITY_HEADER` from app settings (`az webapp config appsettings list`), then request tokens per resource. VMs: IMDS endpoint above (also reachable via SSRF from a compromised app — see ssrf-cloud-deepdive). Automation Accounts: runbooks run with the account's identity; list/run a runbook (`az automation runbook list`, `az automation runbook start`) that prints its own token or key material. Query `az resource list` for workloads and cross-reference which identities own them. *Check:* token request returns an `access_token`; decode it and confirm the `appid` matches the workload's identity.

4. **Self-elevate via role assignment write.** Any `Microsoft.Authorization/roleAssignments/write` (Contributor, User Access Administrator, or custom): `az role assignment create --assignee <object-id> --role Owner --scope /subscriptions/<sub>` — subscription or root (`/`) scope is the jackpot. In Entra-only: check for role-assignable groups — `az ad group create` with `isAssignableToRole=true`, add yourself, then the group's role flows to you. *Check:* `az role assignment list --assignee <id> --all` shows the new assignment; a previously-denied command (e.g. `az vm create`) now succeeds.

5. **Pull storage keys and secrets via data-plane grants.** `Microsoft.Storage/storageAccounts/listKeys/action` (Contributor includes it): `az storage account keys list -g <rg> -n <acct>` then use the key for full data access — keys bypass RBAC data permissions. Same pattern for `listKeys` on Redis, Cosmos, and Automation credentials. With Key Vault: check `Microsoft.KeyVault/vaults/read` + access policies — Contributor can read policies but not secrets unless the identity has a key-permission; check `az keyvault list --query` plus `az keyvault show` for the policy table. *Check:* the returned key authenticates (`az storage blob list` succeeds against the account).

6. **Automate path-finding.** Run MicroBurst (`Invoke-AzureCatAttack`, `Get-AzureDomainInfo`) for wide enumeration and key hunting; feed stolen tokens to ROADrecon (`roadrecon auth --access-token ...`). Cross-check findings against known-privesc tables (Azure priv-esc via Graph permissions, role assignment writes, VM Contributor → runCommand). *Check:* each candidate path reproduced by hand in step 1–5, not just reported by a tool.

## Pitfalls

- New AzureAD/Graph PowerShell (Az) modules differ from the deprecated MSOnline/AzureAD modules — objects and permissions don't map 1:1; token audiences differ (`https://graph.microsoft.com` vs management plane).
- PIM-protected roles: RoleManagement.ReadWrite.Directory alone won't grant active assignments in tenants with PIM enforcement — check `roleEligibilitySchedules` and activation rules first.
- IMDS requires `Metadata:true` header and only works from inside the resource; proxies/SSRF must forward it verbatim. App Service managed identity needs the `IDENTITY_HEADER` secret — missing header returns 400.
- `Application.ReadWrite.All` in application (not delegated) mode allows credential addition to *any* SP — but some tenants use "lock" policies (app management policy) that block it; don't assume success from permission alone.
- Adding a credential to an *application* ≠ its service principal — you must add the secret to the SP (or the app's credentials usable via client credentials flow with the app id) and use the right tenant.
- Key list permissions grant data-plane keys, not RBAC data actions; conversely RBAC `Storage Blob Data Contributor` doesn't let you read keys — test both planes.
- az CLI caches tokens and silently falls back to other accounts in `az account list` — always pin `--subscription` and confirm `az account show` matches the identity you think you are.

## Verification (MANDATORY)

1. **Reproduce from zero.** In a fresh session (new shell, cleared `~/.azure`, new token), rerun the full path end-to-end and quote raw output (az stderr/stdout, HTTP responses, decoded JWT claims) in the report. Tool UI summaries and screenshots alone don't count as evidence.
2. **Negative control.** Rerun the same command with an identity lacking the prerequisite permission (or revoke-then-retest) and record the denial — proves the escalation depends on the claimed permission, not a pre-existing grant.
3. **Persistence check.** 60 seconds after the escalation, re-run the check from a re-authenticated session (new login) and confirm the new role/credential/assignment still exists and still works — rules out transient UI state or cached tokens.
4. **Classify findings.** Mark each path CONFIRMED (steps 1–3 passed) or REJECTED (denied, PIM-blocked, or failed negative control). Delete every REJECTED finding from the report draft before handoff.

## Handoff

- Confirmed subscription-level Owner/Contributor → pivot into cloud-sec (resource takeover, lateral movement across subscriptions) and container-escape (AKS node access, kubeconfig from VMs).
- Managed identity token theft via SSRF → ssrf-cloud-deepdive for the SSRF primitive itself.
- Multi-cloud engagements → aws-privilege-escalation for the AWS-side equivalents (iam:PassRole, sts:AssumeRole chains).
- Findings ready for disclosure → bug-bounty-reporting for write-up structure and impact framing.
