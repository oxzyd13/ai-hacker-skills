---
name: websocket-realtime
description: "WebSocket security: CSWSH, origin bypass, message tampering, pub/sub abuse"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, security, websocket, realtime]
    related_skills: [api-hacking, web-exploitation, burp-automation, bug-bounty-reporting]
---

# WebSocket Realtime

Adaptive WebSocket / SSE / realtime-channel playbook: origin validation bypass, cross-site WebSocket hijacking, message tampering, topic/subscription abuse, and stateful logic flaws that HTTP testing misses. Pick attacks from what the socket protocol actually carries.

## When to Use
- The app uses `ws://`/`wss://` (DevTools Network "WS" tab, `new WebSocket(` in bundles, Socket.IO/SignalR/ActionCable/ws libraries), a chat/notifications/collab/dashboard-live feature, or SSE (`text/event-stream`) endpoints.

## Procedure

1. **Capture the real protocol.** Open the feature in a browser, record the handshake (headers, `Sec-WebSocket-Key`, subprotocols, cookie/auth headers) and 20–50 frames of both directions. Identify the framing: raw JSON, Socket.IO (`42["event",{...}]`), SignalR (`{"H":"hub","M":"method"}`), protobuf/binary (decode before testing). Note which messages are client→server commands vs server pushes.
   *Check:* a frame catalog exists — each message type → its fields and whether the server echoes/trusts them.

2. **Handshake-level flaws.** Replay the handshake with curl/websocket client: missing `Origin` accepted? Foreign origin (`evil.com`) accepted? No auth token required at all? Subprotocol downgrade? `Sec-WebSocket-Key` validation absent (some stacks accept any)? If cookies authenticate the socket and Origin is unchecked → CSWSH: build an HTML page (`new WebSocket('wss://target/ws')`) that runs from any origin and reads frames — the browser attaches cookies automatically.
   *Check:* a saved HTML PoC shows the victim-side socket receiving authenticated frames — console output captured from a second browser profile.

3. **Message-level tampering.** Replay each client→server frame and mutate fields: user/room/channel IDs (IDOR on pub/sub: subscribe to another user's topic), message sequences (replay an already-used action — trade/transfer/vote twice), server-trusted fields (`"role":"admin"`, price/amount), malformed frames (huge payloads → crash, invalid JSON → error leak, wrong type → stack trace), and interleaving (send A,B,B,A — state machines often mis-order).
   *Check:* each mutation's raw response frame saved; state-change evidence (server pushed a message another user shouldn't see, double-execution visible in UI/API).

4. **Subscription/topic abuse.** For pub/sub systems: wildcard subscriptions (`*`, `user:*`), guessing other channel IDs (sequential/short IDs), channels that leak by name pattern (`private-{email}`), retained/persistent messages readable on late join, and unsubscribe races (server still routes after client unsubscribes). For Socket.IO rooms: join/leave events that accept arbitrary room names server-side.
   *Check:* a message destined for user B received while logged in as user A — quote both frames with channel names.

5. **SSE & related channels.** `text/event-stream` endpoints without auth → plain GET enumeration; event ID replay (`Last-Event-ID` header tampering); per-user streams exposed by ID in URL. Also test connection-level: no rate limit on socket messages (flood → DoS evidence only, don't sustain it), connection count limits (resource exhaustion class), and reconnection logic replaying stale tokens.
   *Check:* unauthorized event content quoted with the exact GET that fetched it.

6. **Escalate and report.** Frame-injection chains: if sockets deliver admin notifications/commands, inject a message that triggers another client's action (chat XSS — HTML rendered in the receiving UI → chain `skills/xss-deepdive`), or a state change with financial/action impact. Then `skills/bug-bounty-reporting`.
   *Check:* one end-to-end chain: handshake bypass or tamper → impact (data leak or unauthorized action) — reproducible from the saved PoC.

## Pitfalls
- Burp intercepts WebSocket but per-connection state dies if you drop the connection mid-test — keep the socket alive, use Burp's WS history + re- send within the same session.
- Socket.IO handshake requires the engine.io poll first (`/socket.io/?EIO=4&transport=polling`) — hitting the WS endpoint raw without it gets 400s that look like auth rejection.
- Origin `null` is a valid browser Origin (sandboxed iframes) — if the server blocks `evil.com` but allows `null`, test from an iframe with `sandbox` attribute before concluding it's safe.
- Binary/protobuf frames need the app's schema (grab from the JS bundle's `.proto` or decoder) — mutating raw bytes produces parse errors that look like validation, not rejections.
- CSWSH PoC needs the victim's cookie context — test from a logged-in second profile, a clean browser proves nothing.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session: re-run the handshake/tamper with a fresh token and quote raw frames — tool-UI summaries don't count.
2. Negative control: a legit-user frame replayed unchanged must behave normally, and the cross-origin PoC from a non-authenticated profile must fail — proves the check detects the actual flaw.
3. Artifact check: re-connect after 60s and re-login — sockets close server-side on idle; a one-shot success during a stale connection is not reproducible. Verify the received data is still delivered on a fresh connection.
4. Classify every finding CONFIRMED (evidence quoted) or REJECTED (reason quoted) and delete rejected items from the report draft.

## Handoff
- Chat/HTML rendering in frames → `skills/xss-deepdive` for the client-side chain.
- Socket-revealed API endpoints/IDs → `skills/api-hacking` for the HTTP side.
- Report → `skills/bug-bounty-reporting`.
