---
name: kubernetes-rbac-abuse
description: K8s RBAC abuse: escalation paths, node/proxy, admission
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, cloud]
tags: [kubernetes, rbac, privilege-escalation, kubelet, secrets, admission]
related_skills: [container-escape, infra-pentest, network-pivot]
---

# Kubernetes RBAC Abuse

## When to Use
- Holding any valid credential (ServiceAccount token, kubeconfig, OIDC) inside a cluster and needing to map what it can do.
- Post-compromise path-finding from a limited role to cluster-admin or to secret data.
- Auditing/validating RBAC posture by executing the same primitives an attacker would.

## Tools
`kubectl`, `kubectl-who-can`, `rbac-tool`, `kubeletctl`, `jq`, `curl`.

## Procedure

### 1. Enumerate held permissions systematically
```bash
kubectl auth can-i --list                 # permissions in current namespace
kubectl auth can-i --list -n kube-system  # check every sensitive namespace
kubectl auth can-i create selfsubjectrulesreviews --as=system:serviceaccount:<ns>:<sa>
kubectl create rolebinding test --dry-run=server ...   # probe with dry-run
```
`SelfSubjectRulesReview` (SSRR) returns the full verb/resource matrix in one call, including resourceNames constraints and non-resource URLs (`/api`, `/metrics`, `/healthz`) — non-resource URL access is often overlooked but can leak `/metrics`, `/debug/pprof`, or apiserver proxy endpoints. Some deployments disable SSRR; fall back to per-pair `can-i` probes. If impersonate is held, enumerate other identities: `kubectl auth can-i --list --as=system:serviceaccount:kube-system:kube-scheduler`.

### 2. Match permissions to the escalation matrix
Check these in priority order:
- **clusterrolebinding/rolebinding create** → instant cluster-admin: bind self to `cluster-admin`.
- **impersonate (users/groups/serviceaccounts)** → `kubectl --as=system:admin` or as any SA.
- **escalate / bind verbs** → modify existing roles to add verbs, then bind.
- **create pods** (any namespace incl. kube-system) → mount hostPath, hostNetwork, or privileged SA tokens (kube-system SAs hold broad rights; `kubectl create pod` in a privileged namespace).
- **update/patch daemonsets/deployments/statefulsets** → add privileged containers + hostPath to an existing workload's pod template; it redeploys for you.
- **create jobs/cronjobs** → same, but CronJobs give persistence across restarts.
- **exec/get into pods** → `kubectl exec` into any privileged pod already in the cluster, read its SA token from `/var/run/secrets/.../token`.
- **create/get secrets** → see step 4.
- **nodes/proxy or nodes/status/patch** → see step 3.
- **read `/openapi/v2` or non-resource URLs** → enumerate full API surface for unanticipated paths.
Use `kubectl-who-can` / `rbac-tool who-can` for reverse mapping (who holds X) and `rbac-tool analysis` to graph escalation edges.

### 3. node/proxy and kubelet API abuse
The `nodes/proxy` subresource (or `create nodes/proxy`) proxies straight to kubelet's 10250 API under apiserver auth — no kubelet creds needed:
```bash
kubectl get --raw "/api/v1/nodes/<node>/proxy/stats/summary"
kubectl get --raw "/api/v1/nodes/<node>/proxy/pods"           # every pod + container on node
kubectl get --raw "/api/v1/nodes/<node>/proxy/runningpods"
curl via proxy: /runningpods/<ns>/<pod>/<container>/exec?command=id   # kubelet exec endpoint
```
`kubeletctl` automates: `kubeletctl commands -s <node-ip>` (list runnable commands per container), `kubeletctl exec "cat /var/run/secrets/kubernetes.io/serviceaccount/token" -c <container>`, `kubeletctl scan token`. `exec` right on arbitrary pods + nodes/proxy ≈ root on any node running a privileged container. Kubelet read-only port 10255 (no auth) and `/pods` also leak container environments and SA tokens even without RBAC abuse.

### 4. Secret exfiltration paths
- `get secrets` in one namespace → grab SA tokens of high-privilege SAs there; decode token (JWT) and check its RBAC reach — chained namespaces often escalate.
- `get secrets` cluster-wide (or in `kube-system`) → read `bootstrap-token-*`, cloud-provider secrets (AWS keys in `kube-system/aws-credentials`-style secrets), and `default-token` of privileged controllers.
- etcd direct: if a member role/cert leaked (SA `system:etcd-*` or node certs on the host), connect: `etcdctl --endpoints=https://<etcd>:2379 --cacert ... --cert ... get /registry/secrets --prefix --keys-only`, then decode secrets base64 from the protobuf values.
- Admission bypass angle: if you can only create pods in a locked-down namespace, check whether PSS/PSP labels allow an exempt namespace, or mutate-on-create fields (volume types, capabilities) the admission chain misses — `kubectl create -f pod.yaml --dry-run=server` reveals what admission would accept.

### 5. Persist across RBAC changes
- Mint extra tokens: SAs still allow `create` on `serviceaccounts/token` (or use the TokenRequest API: `kubectl create token <sa> --duration=48h` if you hold that SA). Bound tokens survive role edits until expiry.
- Create a new SA + RoleBinding in an obscure namespace with verbs you'll want later (create secrets / pods). Name it plausibly (`ci-runner`, `monitoring-sa`).
- CronJob that periodically refreshes/echoes a token into a Secret you control — survives RBAC tightening if the CronJob's own SA keeps rights.
- Note: revocation of a RoleBinding does not kill already-issued bound tokens (only `authentication.k8s.io`-bound tokens have short TTLs; legacy SA tokens live until the SA is deleted).

## Pitfalls
- `can-i --list` lies when `selfsubjectrulesreviews.authorization.k8s.io` is disabled ( RBAC audit modes); cross-check with `--dry-run=server` creates and `kubectl-who-can`.
- SSRR omits `resourceNames` nuance in older clusters — a "get secrets" grant scoped by resourceName is not cluster-wide read.
- `nodes/proxy` requires the subresource grant; plain `get nodes` is NOT enough.
- kubelet 10250 often enforces `authorization: Webhook` back to apiserver — direct curl with a stolen token checks kubelet's own RBAC view, which may differ.
- Dry-run objects still trigger admission; a server dry-run rejection reveals existing PSP/PSS constraints — useful, but don't leave real manifests behind.
- Tokens bound with audiences (`kubectl create token` default audience is apiserver) won't authenticate to other services.

## Verification (MANDATORY)
Fresh reproduce on a disposable test cluster (kind/minikube): assign the same Role to a test SA and confirm each escalation primitive with `--as` impersonation. **Negative control:** an SA with only `get pods` must fail `can-i create pods` and fail nodes/proxy with 403. **60s artifact check:** within 60 seconds confirm the claimed privilege actually executed — e.g. privileged pod reached `id` = root, `kubectl get --raw nodes/proxy` returned node JSON, or fetched secret decodes to a valid JWT (check `iss`/`sub`). Record verdict **CONFIRMED** or **REJECTED**; delete all created pods/bindings/tokens (`kubectl delete ...` in reverse order of creation) before reporting.

## Handoff
- container-escape — pod-level breakout, token acquisition from inside a container.
- cloud-sec — cloud credentials found in secrets, node/instance-level abuse.
- network-pivot — pivoting from pod/cluster network to wider internal targets.
- bug-bounty-reporting — write up confirmed escalation chains with evidence.
