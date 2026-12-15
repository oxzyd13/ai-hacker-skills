#!/usr/bin/env python3
"""surface_map.py - probe subdomains for live web, open ports, and tech hints.

Reads a file with one subdomain per line, probes https/http on common web
ports plus a small TCP port set, classifies findings, writes CSV.

Usage: python3 surface_map.py subs.txt -o findings.csv
"""
import argparse
import csv
import socket
import ssl
import sys
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

WEB_PORTS = [443, 80, 8443, 8000, 8080, 8888]
TCP_PORTS = [21, 22, 25, 3306, 5432, 6379, 27017]
TIMEOUT = 5

TECH_SIGNATURES = [
    ("server:", None),  # handled specially
]


def tcp_open(host, port, timeout=TIMEOUT):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (socket.error, OSError):
        return False


def fetch(host, port, scheme, timeout=TIMEOUT):
    """Return (status, headers_dict, body_snippet) or None."""
    url = f"{scheme}://{host}:{port}/"
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 surface_map"})
        resp = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        code = resp.getcode()
        headers = dict(resp.headers.items())
        body = resp.read(4096)
        return code, headers, body
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers.items()) if e.headers else {}, b""
    except Exception:
        return None


def tech_from_headers(headers, body=b""):
    hints = []
    server = headers.get("Server") or headers.get("server")
    if server:
        hints.append(f"server:{server.strip()}")
    for h, tag in (("X-Powered-By", "powered"), ("X-Generator", "generator")):
        v = headers.get(h)
        if v:
            hints.append(f"{tag}:{v.strip()}")
    low = body.lower()
    for name, sig in [
        ("wordpress", b"wp-content"), ("drupal", b"drupal"),
        ("joomla", b"joomla"), ("nextjs", b"__next"),
        ("react", b"react"), ("vue", b"vue"), ("angular", b"ng-"),
        ("nginx-page", b"nginx"), ("cloudflare", b"cloudflare"),
        ("rails", b"csrf-param"), ("django", b"csrfmiddlewaretoken"),
    ]:
        if sig in low:
            hints.append(f"body:{name}")
    if "Location" in headers or "location" in headers:
        hints.append("redirect")
    return ";".join(hints)


def probe_sub(host):
    """Return list of finding dicts for one host."""
    findings = []
    try:
        socket.gethostbyname(host)
    except socket.error:
        return [{"host": host, "kind": "dns", "detail": "no_resolution", "status": "", "tech": ""}]

    # web probes
    seen = set()
    for port in WEB_PORTS:
        scheme = "https" if port in (443, 8443) else "http"
        if not tcp_open(host, port):
            continue
        res = fetch(host, port, scheme)
        if res is None:
            findings.append({"host": host, "kind": "tcp_open", "detail": f"{scheme} port {port} open, no HTTP response", "status": "", "tech": ""})
            continue
        code, headers, body = res
        title = ""
        low = body.decode("utf-8", "ignore").lower()
        if "<title>" in low and "</title>" in low:
            title = low.split("<title>")[1].split("</title>")[0].strip()[:120]
        findings.append({"host": host, "kind": "live_web", "detail": f"{scheme}://{host}:{port}/", "status": str(code), "tech": tech_from_headers(headers, body) + (f";title:{title}" if title else "")})
        break  # first responding web port is enough
    # other tcp ports
    for port in TCP_PORTS:
        if tcp_open(host, port):
            svc = {21: "ftp", 22: "ssh", 25: "smtp", 3306: "mysql", 5432: "postgres", 6379: "redis", 27017: "mongodb"}.get(port, "tcp")
            findings.append({"host": host, "kind": "open_port", "detail": f"{port}/{svc}", "status": "", "tech": ""})
    if not findings:
        findings.append({"host": host, "kind": "resolved_only", "detail": "dns ok, no probes answered", "status": "", "tech": ""})
    return findings


def main():
    ap = argparse.ArgumentParser(description="Probe subdomains, write findings CSV.")
    ap.add_argument("input", help="file with one subdomain per line")
    ap.add_argument("-o", "--output", default="findings.csv")
    ap.add_argument("-w", "--workers", type=int, default=16)
    args = ap.parse_args()

    try:
        with open(args.input) as f:
            hosts = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    except OSError as e:
        sys.exit(f"cannot read {args.input}: {e}")
    if not hosts:
        sys.exit("no hosts in input file")

    all_findings = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(probe_sub, h): h for h in hosts}
        for fut in as_completed(futs):
            try:
                all_findings.extend(fut.result())
            except Exception as e:
                all_findings.append({"host": futs[fut], "kind": "error", "detail": str(e), "status": "", "tech": ""})

    with open(args.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["host", "kind", "detail", "status", "tech"])
        w.writeheader()
        w.writerows(all_findings)
    print(f"[+] {len(hosts)} hosts probed, {len(all_findings)} findings -> {args.output}")


if __name__ == "__main__":
    main()
