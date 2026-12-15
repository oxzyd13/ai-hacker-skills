---
name: prototype-pollution
description: Prototype pollution: client/server, merge gadget chains to RCE
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [prototype-pollution, javascript, web, rce, xss, auth-bypass, nodejs, python]
    related_skills: [xss-deepdive, rce-anything, api-hacking, bug-bounty-reporting]
---

# Prototype Pollution

Prototype pollution injects keys like `__proto__`, `constructor.prototype`, or `prototype` into recursive merge/clone paths so that `Object.prototype` (or a specific class prototype) gains attacker-controlled properties. A polluted base object becomes a gadget: any code that reads a missing property inherits your value, escalating to XSS, auth bypass, or RCE. Python has a sibling class: class pollution via `__class__`/`__init__.__globals__` traversal in recursive merge implementations.

## When to Use

- JSON-accepting endpoints (REST bodies, GraphQL resolvers, websockets) backed by Node.js with merge/deep-extend/assign utilities.
- Client-side apps parsing `location.hash`, `postMessage`, or query strings into objects and feeding them into config/DOM sinks.
- Python services (Flask, pydantic models with recursive update helpers) exposed to nested JSON.
- Any place `qs` bracket syntax (`?a[__proto__][b]=c`) or unfiltered deep merge is suspected.

## Procedure

1. **Identify JSON sinks.** Enumerate endpoints accepting nested JSON; inspect client bundles for `merge`, `deepMerge`, `extend`, `defaultsDeep`, `lodash.merge` (<4.17.12), `jQuery.extend(true,...)`. Server-side, check Express apps using `body-parser` (any version accepts `__proto__` keys in JSON unless `reviver` strips them) and `qs` bracket parsing.
   *Check:* You can name the exact parsing path (library + function) for at least one injection candidate.

2. **Probe with safe canaries.** Send `{"__proto__":{"canary":"polluted"}}` (JSON body) and `?__proto__[canary]=polluted` / `?constructor[prototype][canary]=polluted` (qs bracket syntax). Verify server-side via behavior change (e.g. an endpoint that echoes `{}` now includes `canary`), or via response timing/status diff. Client-side, run `console.log(({}).canary)` in the page context after triggering.
   *Check:* A repeated request behaves differently from a fresh-session baseline, proving pollution persisted.

3. **Hunt gadgets.** Use DOM Invader (Burp) with the "prototype pollution" canary to auto-flag client-side sources and sinks (innerHTML gadgets, config objects fed to libraries). Grep client JS for sinks reading user-influenced missing keys: `innerHTML`, `src`, `statusMessage`, `code`, `URL`, or options objects passed into template engines. Note DOM clobbering interaction: an HTML element with `id="x"` can seed `window.x` that a pollution gadget then amplifies.
   *Check:* You have at least one concrete gadget property with the code line that reads it.

4. **Escalate to RCE (server-side).** Pollute `env` defaults consumed by `child_process.spawn/exec`: `{"__proto__":{"env":{"NODE_OPTIONS":"--require /proc/self/environ"},"NODE_OPTIONS":"--require /tmp/x.js","BUF":"..."}}` — spawn inherits polluted `options.env`, and NODE_OPTIONS loads attacker JS. If the target is Bash-invoking, pollution of `shell`/`NODE_DEBUG` variants also applies. Alternative when env is filtered: pollute `NODE_DEBUG` or use gadget `require` paths.
   *Check:* A spawned process executes (out-of-band callback / response diff) from the polluted env, not from an unmodified baseline.

5. **Escalate client-side to XSS / auth bypass.** If a gadget writes a polluted property into `innerHTML`/`src`/`href`, pollute that key to inject script or an `onerror` handler. For auth bypass, pollute config objects (e.g. `{"__proto__":{"isAdmin":true,"role":"admin","bypass":true}}`) so permission checks reading `user.isAdmin` fall through to the polluted value.
   *Check:* Payload executes in page context or an admin-gated response returns privileged content.

6. **Python class pollution.** For recursive merge/`setattr` chains in Python, use `{"__class__":{"__init__":{"__globals__":{"SECRET":"x"}}}}`-style nested keys to walk to Flask globals or pydantic model class attributes. Test whether the app exposes nested-dict update over request JSON without key filtering.
   *Check:* A class/global attribute changes value observable in app behavior.

## Pitfalls

- `__proto__` is only the start: `constructor.prototype` survives where `__proto__` is stripped, and `prototype` alone hits non-Object classes.
- Pollution is stateful and global — polluting `Object.prototype` can break the target mid-test; use unique canary keys and re-verify baselines.
- `qs` with `plainObjects` or `allowPrototypes` options, and Express body-parser with a `JSON.parse` reviver, silently neutralize payloads — don't conclude "not vulnerable" without reading the parser config.
- `Object.assign` and spread do NOT pollute (they set own properties); only recursive/prototype-aware merges do.
- Client-side pollution needs a page reload or postMessage trigger to reach gadgets; a single request often isn't enough.
- Some frameworks (newer Next.js, hardened parsers) clone with `Object.create(null)` — gadgets won't fire.

## Verification (MANDATORY)

- Reproduce from zero in a fresh session (new browser profile / new HTTP client, no reused cookies or state): re-send the full source→pollution→gadget chain and quote the raw output (server response bytes, `console.log`/`alert` screenshot text, or spawned-process evidence). Tool-UI summaries (e.g. DOM Invader banner) do not count as evidence.
- Negative control: send the same payload to an endpoint/parsing path known to strip or reject prototype keys (or with the payload key renamed) and confirm no behavior change — proving the pollution path, not some unrelated effect, causes the impact.
- Artifact check: after 60 seconds and after logging out and back in, re-run the gadget (pollute again or check polluted property) to confirm the finding still reproduces and was not a transient cache/session artifact.
- Classify each finding CONFIRMED or REJECTED. Delete REJECTED items from the report draft before handoff; never report unverified chains.

## Handoff

- `xss-deepdive`: client-side gadget chains ending in DOM-based XSS.
- `rce-anything`: server-side NODE_OPTIONS/env pollution chains to full RCE and post-exploitation.
- `api-hacking`: endpoint enumeration and parser-fingerprinting for JSON sinks.
- `bug-bounty-reporting`: report writing for CONFIRMED pollution findings with impact evidence.
