#!/usr/bin/env python3
"""JWT analyzer: decode, risk-detect, weak-secret check. stdlib only."""
import base64, hmac, hashlib, json, sys

WEAK_SECRETS = [
    "secret", "password", "123456", "jwt_secret", "supersecret", "key",
    "changeme", "admin", "test", "your-256-bit-secret", "mysecret",
    "secretkey", "jwt", "token", "abc123", "qwerty", "letmein", "default",
    "iloveyou", "s3cr3t", "shhh", "topsecret", "this_is_a_secret",
]

RISKS_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]


def b64url_decode(seg):
    seg += "=" * (-len(seg) % 4)
    return base64.urlsafe_b64decode(seg)


def decode(token):
    parts = token.strip().split(".")
    if len(parts) not in (2, 3):
        raise ValueError(f"expected 2 or 3 dot-separated segments, got {len(parts)}")
    header = json.loads(b64url_decode(parts[0]))
    payload = json.loads(b64url_decode(parts[1]))
    sig = parts[2] if len(parts) == 3 else ""
    return header, payload, sig, parts


def check_sig_hs256(token_parts, secret):
    signing_input = ".".join(token_parts[:2]).encode()
    expected = base64.urlsafe_b64encode(
        hmac.new(secret.encode(), signing_input, hashlib.sha256).digest()
    ).rstrip(b"=").decode()
    return expected == token_parts[2]


def analyze(token):
    header, payload, sig, parts = decode(token)
    alg = header.get("alg", "MISSING")
    findings = []  # (severity, message)

    # --- algorithm risks ---
    if alg == "none":
        findings.append(("CRITICAL", "alg=none accepted by design in token: unsigned token, server must reject alg=none"))
    if sig == "" and alg != "none":
        findings.append(("HIGH", f"no signature segment but alg={alg}: signature stripped; try replaying with alg=none"))
    if alg == "none" or (sig == "" and len(parts) == 2):
        findings.append(("CRITICAL", "alg none possible: craft unsigned token with same claims if server does not pin algorithm"))

    if alg.startswith("HS"):
        findings.append(("MEDIUM", "HMAC (symmetric) alg: secret may be brute-forceable if weak; if public key known, try HS256 key-confusion (sign with pubkey as secret)"))
    elif alg.startswith("RS") or alg.startswith("ES") or alg.startswith("PS"):
        findings.append(("INFO", "asymmetric alg: key-confusion HS256 downgrade is the classic attack; check server pins alg from token header"))
    elif alg not in ("none",) and not alg.startswith("HS"):
        findings.append(("MEDIUM", f"uncommon alg {alg!r}: check for known implementation vulnerabilities (e.g. alg confusion, jku/kid injection)"))

    for k in ("jku", "x5u"):
        if k in header:
            findings.append(("CRITICAL", f"header contains {k}: server may fetch attacker-controlled key URL"))
    kid = header.get("kid")
    if kid is not None:
        if not isinstance(kid, str) or kid.strip() == "":
            findings.append(("HIGH", "kid present but empty/non-string: path-traversal or SQLi via kid often possible"))
        else:
            low = kid.lower()
            if ".." in kid or kid.startswith(("/", "./")):
                findings.append(("HIGH", f"kid looks path-like ({kid!r}): try path traversal to null file"))
            if "'" in kid or '"' in kid or " " in low or "%" in kid:
                findings.append(("MEDIUM", f"kid contains shell/SQL-ish chars ({kid!r}): test SQL/command injection via kid"))
            if low in ("", "none", "null", "0", "key", "secret", "default", "test", "1"):
                findings.append(("MEDIUM", f"weak/guessable kid {kid!r}: often maps to known or blank key"))
    for k in ("jwk",):
        if k in header:
            findings.append(("HIGH", "header embeds jwk: attacker-supplied key may be trusted"))

    # --- claims risks ---
    if "exp" not in payload:
        findings.append(("HIGH", "no exp claim: token never expires"))
    elif isinstance(payload["exp"], (int, float)):
        import time
        if payload["exp"] < time.time():
            findings.append(("INFO", "token already expired (still useful for replay testing)"))
        elif payload["exp"] - payload.get("iat", payload["exp"] - 1) > 30 * 86400:
            findings.append(("LOW", "exp lifetime > 30 days: long-lived token"))
    else:
        findings.append(("MEDIUM", "exp is not numeric unix time"))

    if "aud" not in payload:
        findings.append(("MEDIUM", "no aud claim: token may be replayable across services"))
    if "iss" not in payload:
        findings.append(("LOW", "no iss claim: issuer not bound"))
    if "jti" not in payload:
        findings.append(("LOW", "no jti: no replay nonce/id"))
    if "sub" in payload and payload["sub"] in ("admin", "1", "0", "root", "test"):
        findings.append(("MEDIUM", f"sub={payload['sub']!r} looks like a privileged/seed value: try forging other sub values"))

    # --- weak secret brute force ---
    verdict = "NOT TESTED"
    if alg == "HS256":
        hit = None
        for s in WEAK_SECRETS:
            if check_sig_hs256(parts, s):
                hit = s
                break
        verdict = f"WEAK SECRET FOUND: {hit!r}" if hit else "no match in builtin weak wordlist (secret may be strong or unique)"
        if hit:
            findings.append(("CRITICAL", f"HMAC secret cracked from wordlist: {hit!r} — forge arbitrary tokens"))

    return header, payload, alg, verdict, findings


def main(argv):
    if len(argv) < 2:
        print("usage: jwt_analyzer.py <token>")
        return 2
    try:
        header, payload, alg, verdict, findings = analyze(argv[1])
    except Exception as e:
        print(f"DECODE ERROR: {e}")
        return 1

    print("=== HEADER ===")
    print(json.dumps(header, indent=2))
    print("=== PAYLOAD ===")
    print(json.dumps(payload, indent=2))
    print("=== ALG ===", alg)
    print("=== WEAK SECRET CHECK (HS256 builtin wordlist) ===")
    print(verdict)
    print("=== FINDINGS ===")
    if not findings:
        print("no specific risks detected")
    for sev, msg in sorted(findings, key=lambda f: RISKS_ORDER.index(f[0])):
        print(f"[{sev}] {msg}")
    crit = any(s in ("CRITICAL", "HIGH") for s, _ in findings)
    print("=== VERDICT ===", "RISKY" if crit else "looks OK (review manually)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
