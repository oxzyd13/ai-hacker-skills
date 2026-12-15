---
name: serverless-abuse
description: Serverless abuse: Lambda, event tampering, gateway flaws
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, cloud]
tags: [serverless, lambda, api-gateway, ssrf, event-injection, iam]
related_skills: [ssrf-cloud-deepdive, api-hacking, cloud-sec]
---

# Serverless Abuse

## When to Use
- Target exposes Lambda function URLs, API Gateway endpoints, or Step Functions HTTP entry points during a bounty/pentest.
- You hold (or can assume) IAM credentials with `lambda:InvokeFunction` or event-publishing permissions.
- Suspected auth gaps: API key-only "protection", unsigned function URLs, misconfigured resource policies, broken authorizers.
- You need cost/impact evidence: concurrency exhaustion, cold-start env leakage, SSRF from function into VPC internals.

## Procedure

### 1. Map the serverless surface
Enumerate function URLs, API Gateway stages, custom authorizers, and event sources.
```bash
aws lambda list-functions --query 'Functions[].{name:FunctionName,url:FunctionUrl,arn:FunctionArn}'
aws apigateway get-rest-apis
# Function URLs: test unauthenticated invoke
curl -sS "https://<url-id>.lambda-url.<region>.on.aws/" -i
```
*Check:* which functions have `FunctionUrlConfig` with auth type `NONE`, and which API methods have no authorizer at all.

### 2. Probe auth gaps
Try authorizer bypass and resource-policy confusion.
- Function URL with `AUTH_TYPE: NONE`: invoke directly, look for internal endpoints/params echoed in errors.
- API Gateway: hit stage resources with trailing variations (`/prod/resource/`, `..%2f`), wrong-region URLs, and `AWS_IAM`-signed via SigV4 with low-priv creds.
- API key-only methods: send a leaked/stolen `x-api-key` — key existence != authorization.
- TAMPER the authorizer path: authorizer functions are themselves invocable Lambda targets — replay their token validation logic offline.
```bash
aws apigateway test-invoke-method --rest-api-id X --resource-id Y --http-method GET --path-with-query-string '/admin'
aws lambda invoke --function-name <authorizer-fn> --payload file://event.json out.json
```
*Check:* status 200 from an unauthorized context, or authorizer function returning `Allow` for a crafted token.

### 3. Tamper event sources — inject crafted records
Craft raw events (SQS/S3/DynamoDB streams) and replay them directly to the handler, bypassing upstream validation.
```bash
# SQS record injection: forge body/attributes the consumer trusts
aws lambda invoke --function-name <consumer> --cli-binary-format raw-in-base64-out \
  --payload '{"Records":[{"body":"{\"user\":\"admin\",\"role\":\"root\"}","messageId":"x","attributes":{}}]}' out.json
# S3 event forgery: point at a bucket/object YOU uploaded with crafted filename or metadata keys
# DynamoDB stream: NewImage with injected fields (e.g. "role":"admin", price:0)
```
*Check:* handler output differs based on injected fields — proves missing record-level validation/signature checks. Compare behavior between replayed forged event and a natural event.

### 4. Cold-start env leaks & error exposure
Trigger exceptions (malformed input, out-of-coverage params) to expose stack traces containing `AWS_REGION`, `LAMBDA_TASK_ROOT`, env vars, connection strings, and internal hostnames.
- Send oversized payloads, nulls where objects expected, invalid Content-Type — often paths skip try/catch during init.
- Repeated rapid requests can hit cold-start paths that initialize with debug logging.
*Check:* response body/logs containing `process.env`, secret names, or `Handler 'x' returned an invalid response` traces with internal ARNs.

### 5. SSRF from function to internals + metadata chain
If the function fetches user-supplied URLs, pivot it into the VPC.
- Internal service map: IMDS (`169.254.169.254` / IMDSv2 token first), VPC endpoints (`*.vpce.amazonaws.com`), S3 via `s3.<region>.amazonaws.com`, internal API Gateway execute-api VPC endpoint.
- Chain to full metadata exploitation: see `cloud-metadata-deepdive` (and `ssrf-cloud-deepdive`) for credential extraction from IMDS once SSRF is confirmed.
*Check:* `fetch /proc/net/route`-style responses or 169.254.x.x access proving function runs inside the target VPC.

### 6. Concurrency & cost impact evidence
Amplify impact for the report (stay within the engagement's scope).
- Reserve concurrency bypass: a burst of 1k+ legitimate-looking requests on a function with default 1000 reserved can starve downstream sync calls.
- Measure with timestamped traces: response time before/during, 429s, downstream service latency.
```bash
seq 1 50 | xargs -P20 -I{} curl -sS -o /dev/null -w "%{http_code} %{time_total}\n" "$URL"
```
*Check:* documented latency degradation or throttling = quantifiable time/cost impact.

### Dependency layer abuse
`aws lambda list-layers` — shared public layers may carry vulnerable/injectable packages; a layer you control added to a victim function (via `lambda:UpdateFunctionConfiguration`) executes on every invoke.

## Pitfalls
- SigV4-signed requests need correct region + `execute-api` service scope for API Gateway — a wrong scope looks like auth failure, not a finding.
- Replaying SQS/S3 events to the *poller* infrastructure fails silently; invoke the Lambda handler directly with the crafted event instead.
- IMDSv2 requires PUT with `X-aws-ec2-metadata-token-ttl-seconds` — GET-only SSRF can't fetch tokens, only IMDSv1 endpoints.
- API key-only protection is only a rate-limit; report it as such, not as broken auth, unless paired with another gap.
- Concurrency tests must be time-boxed; document method, don.t monetize.

## Verification (MANDATORY)
1. **Fresh reproduce**: from a clean shell/session, re-run the exact working command chain end-to-end. Record full command + response.
2. **Negative control**: run the same request with auth/token absent or modified — it must fail/behave differently. If both succeed, the "gap" is public behavior, not a finding.
3. **Artifact check (60s)**: save request + response pairs (with timestamps) to `serverless-abuse-evidence/`; within 60s confirm files exist, contain the trigger, and are reproducible.
4. Verdict: **CONFIRMED** if reproduce + negative control + artifact all hold; otherwise **REJECTED** and **delete** the evidence directory and any artifacts created on target.

## Handoff
- **cloud-metadata-deepdive**: after SSRF-to-IMDS confirmed, extract credentials/instance data.
- **ssrf-cloud-deepdive**: broaden SSRF into full cloud pivot patterns.
- **api-hacking**: API Gateway REST/HTTP API flaws beyond auth gaps (IDOR, mass assignment in handlers).
- **cloud-sec**: broader IAM misconfig enumeration.
- **bug-bounty-reporting**: write up with quantified impact (latency/cost evidence from step 6).
