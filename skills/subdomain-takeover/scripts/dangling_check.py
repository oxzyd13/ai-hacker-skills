#!/usr/bin/env python3
"""Dangling CNAME / subdomain takeover candidate checker.

Reads subdomains from args or stdin (one per line). For each:
  1. Resolve CNAME chain via socket (getaddrinfo / gethostbyname_ex).
  2. Follow the final CNAME target and issue an HTTP GET.
  3. Match the response (body + status) against a builtin fingerprint table.
  4. Report TAKEOVER-CANDIDATE (matching signature) or NO-DANGLING.
Unresolvable hosts (NXDOMAIN with no CNAME) are reported DANGLING-NXDOMAIN.
"""
import sys
import socket
import urllib.request
import urllib.error

FINGERPRINTS = [
    ("AWS S3 (NoSuchBucket)",
     ["NoSuchBucket", "The specified bucket does not exist"]),
    ("Heroku (No such app)",
     ["No such app", "herokuapp.com"]),
    ("Azure (custom domain unclaimed)",
     ["404 Web Site not found", "The resource you are looking for has been removed"]),
    ("CloudFront (unclaimed distribution)",
     ["ERROR: The request could not be satisfied",
      "Bad request. We can't connect to the server for this application"]),
    ("GitHub Pages (404 - no repo claim)",
     ["There isn't a GitHub Pages site here"]),
    ("Shopify (unclaimed store)",
     ["Sorry, this shop is currently unavailable"]),
    ("Fastly (unclaimed service)",
     ["Fastly error: unknown domain"]),
    ("Zendesk (unclaimed help center)",
     ["Help Center Closed", "this help center no longer exists"]),
]

UA = {"User-Agent": "dangling-check/1.0"}
TIMEOUT = 10


def resolve_cname(host):
    """Return (cname_chain, ips). cname_chain may be empty if direct A record."""
    try:
        _, _, ips = socket.gethostbyname_ex(host)
        return ips
    except socket.gaierror as e:
        return ("error", str(e))


def full_cname_chain(host):
    """Walk CNAMEs explicitly via getaddrinfo of canonical name."""
    chain = [host]
    cur = host
    for _ in range(10):
        try:
            infos = socket.getaddrinfo(cur, 443, socket.AF_INET, socket.SOCK_STREAM)
            # try to detect CNAME by resolving each alias
            aliases = socket.gethostbyname_ex(cur)[1]
            if aliases and aliases[0] != cur:
                cur = aliases[0]
                chain.append(cur)
                continue
            return chain
        except socket.gaierror:
            return chain
    return chain


def http_get(url):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(65536).decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        try:
            body = e.read(65536).decode("utf-8", "replace")
        except Exception:
            body = ""
        return e.code, body, dict(e.headers)
    except Exception as e:
        return None, str(e), {}


def match_fingerprint(status, body, headers=None):
    # S3 header-aware check: AmazonS3 server + AccessDenied means the bucket
    # region responded but the bucket is private/unknown — NOT a body signature.
    if headers:
        server = headers.get("Server", "")
        if server == "AmazonS3":
            if "NoSuchBucket" in body:
                return "AWS S3 (NoSuchBucket)", "NoSuchBucket"
            if "AccessDenied" in body:
                return None  # bucket may exist (private) — treat as no match
    for name, sigs in FINGERPRINTS:
        for sig in sigs:
            if sig in body:
                return name, sig
    return None


def check_host(host):
    """Return (host, verdict, detail)."""
    res = resolve_cname(host)
    if isinstance(res, tuple) and res[0] == "error":
        return host, "DANGLING-NXDOMAIN", f"DNS resolution failed: {res[1]}"
    chain = full_cname_chain(host)
    cname = chain[-1] if len(chain) > 1 else None
    if cname and cname != host:
        detail_cname = f"CNAME -> {cname}"
    else:
        detail_cname = "no CNAME (direct A/AAAA)"
    # HTTP check on host itself
    for scheme in ("https", "http"):
        status, body, headers = http_get(f"{scheme}://{host}/")
        if status is None and "NXDOMAIN" in body or (status is None and "not known" in body):
            return host, "DANGLING-NXDOMAIN", f"{detail_cname}; HTTP failed: {body}"
        m = match_fingerprint(status, body, headers)
        if m:
            return host, "TAKEOVER-CANDIDATE", f"{detail_cname}; matched {m[0]} (status {status}); signature: '{m[1]}'"
        # also check the cname target directly
        if cname and cname != host:
            s2, b2, h2 = http_get(f"{scheme}://{cname}/")
            m2 = match_fingerprint(s2, b2, h2)
            if m2:
                return host, "TAKEOVER-CANDIDATE", f"{detail_cname}; matched {m2[0]} at cname target (status {s2}); signature: '{m2[1]}'"
        if status is not None:
            return host, "NO-DANGLING", f"{detail_cname}; HTTP {status}, no fingerprint match"
    return host, "NO-DANGLING", f"{detail_cname}; no HTTP response, no fingerprint match"


def main():
    hosts = []
    args = sys.argv[1:]
    if args:
        hosts = args
    else:
        hosts = [l.strip() for l in sys.stdin if l.strip() and not l.startswith("#")]
    if not hosts:
        print("usage: dangling_check.py sub1 [sub2 ...]   (or list on stdin)", file=sys.stderr)
        sys.exit(2)
    for h in hosts:
        host, verdict, detail = check_host(h)
        print(f"[{verdict}] {host}: {detail}")


if __name__ == "__main__":
    main()
