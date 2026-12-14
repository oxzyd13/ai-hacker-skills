---
name: container-escape
description: "Docker/K8s escape: privileged, socket mount, capabilities, kubelet, host mounts"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, security, docker, kubernetes, escape]
    related_skills: [infra-pentest, cloud-sec, network-pivot, rce-anything]
---

# Container Escape

Adaptive Docker/Kubernetes escape and container-lateral playbook. Inside a container foothold (from `skills/rce-anything` or `skills/infra-pentest`), enumerate what the runtime actually exposes and pick the escape path that matches — never a fixed first-vector.

## When to Use
- Code exec lands inside a container: `/.dockerenv` exists, hostname looks like a hash, `cgroup` mentions `docker`/`kubepods`, or a CI build runner / Jenkins agent / K8s pod is the foothold.

## Procedure

1. **Fingerprint the container.** `ls /.dockerenv`, `cat /proc/1/cgroup`, `mount` (what's bind-mounted), `capsh --print` or read `/proc/self/status` CapEff, `cat /proc/self/mountinfo`, kernel version, runtime (runc/containerd/gVisor — `cat /proc/self/mountinfo | grep overlay`), and environment vars (`env` — K8s injects service info, secrets paths).
   *Check:* a table: capabilities present, mounts, runtime — each mapped to candidate escape(s) below.

2. **Privileged / dangerous capabilities.** CapEff contains `CAP_SYS_ADMIN` → cgroup release_agent escape (`mkdir /tmp/cgrp; echo 1 > release_agent` technique) or core_pattern escape (`echo '|/proc/self/fd/0' ...` variant needs writable `/sys`). `CAP_DAC_READ_SEARCH` → `shock` technique reading host files. `CAP_NET_ADMIN`/`CAP_NET_RAW` → ARP spoof the pod network, sniff traffic. Any `SYS_PTRACE` → inject into host-namespace process. No caps at all → skip to other vectors.
   *Check:* a file read from the HOST filesystem (e.g. `/etc/hostname` of the node) proves escape — container's own files don't count.

3. **Mount-based escape.** `mount` output shows: docker.sock (`/var/run/docker.sock`) → talk to the daemon, spawn a new privileged container mounting the host root (`docker run -v /:/host -it alpine chroot /host`); host root bind-mounted (`/host`, `/proc`, `/sys` writable) → write cron/systemd unit or modify host binaries; kubelet service-account token mount (`/var/run/secrets/kubernetes.io/serviceaccount/`) → talk to the K8s API (`kubectl --token ... auth can-i --list`) and escalate per RBAC (create pods, read secrets, exec into pods).
   *Check:* a command runs on the host or a pod/secret you didn't start is reached — quote the output.

4. **Kubernetes cluster lateral.** With a service-account token: enumerate namespace access (`can-i --list`), read Secrets/ConfigMaps (other pods' env creds), create a pod mounting the node filesystem if allowed, abuse `exec`/`portforward` on existing pods, hit kubelet API directly on 10250 (anon read/exec sometimes open) and the dashboard/metrics endpoints. Registry creds found in secrets → pull private images for more secrets (`skills/osint-deepdive` for repo side).
   *Check:* each API call's raw response saved; RBAC denials recorded as REJECTED with the exact `Status` message.

5. **Runtime/kernel CVEs.** Match kernel + runtime versions to known escapes (runc CVE-2019-5736, containerd/cgroup v1 leaks, Dirty Pipe on old kernels, kernel namespace escapes) and test the specific PoC — one version check decides, don't spray. gVisor/Kata = strong isolation, note it and pivot differently.
   *Check:* host-side marker file/command observable from the node — else REJECTED with the error.

6. **Post-escape handling.** Confirm what's now reachable: node network, cloud metadata from the node (chain `skills/ssrf-cloud-deepdive`), other containers on the bridge network (`169.254`/`172.17` sweep), and persistence state (document whether the escape left artifacts, what they are). Then `skills/network-pivot` for lateral movement.
   *Check:* notes contain the exact escape chain: foothold → vector → host-level proof.

## Pitfalls
- Reading a path that's bind-mounted INTO the container (e.g. `/proc` is the container's namespace) looks like host access but isn't — verify the file content differs from the container's own (hostname, uptime, interface list).
- Service-account token gives RBAC-scoped access only: `SelfSubjectRulesReview` (`kubectl auth can-i --list`) first, or you spray 403s and flag noise.
- release_agent/core_pattern escapes need BOTH the capability AND a writable cgroup/sysfs mount — check both before trying.
- K8s 10250 kubelet with anon read returns `101` upgrade streams, not JSON — use the `/pods` endpoint and follow redirects, or you read an empty-looking 403 as "closed".
- Escape PoCs (5736) are destructive: they overwrite a host binary path; run against the actual runtime version check first — a mismatched PoC kills the foothold process itself.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session: re-enter the container and re-run the escape chain, quoting the raw host-side output — tool-UI summaries don't count.
2. Negative control: the same chain from a container WITHOUT the relevant capability/mount must fail with the quoted error — proves the check detects the real misconfig, not a script false-positive.
3. Artifact check: host-level proof re-observed after 60s (marker file still present, daemon socket still answering) — a one-time race success is not an escape.
4. Classify every finding CONFIRMED (evidence quoted) or REJECTED (reason quoted) and delete rejected items from the report draft.

## Handoff
- Host/node shell → `skills/infra-pentest` (privesc on the node itself).
- Cluster-wide access → `skills/cloud-sec` for IAM/storage misconfig on the cloud side.
- Cross-network movement → `skills/network-pivot`.
- Report → `skills/bug-bounty-reporting`.
