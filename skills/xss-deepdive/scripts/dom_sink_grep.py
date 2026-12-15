#!/usr/bin/env python3
"""Grep a JS bundle for DOM XSS sinks and sources; print source->sink candidates.

Usage:
  python3 dom_sink_grep.py <file-or-url> [--out report.md] [--ctx 60]

Accepts a local path or an HTTP(S) URL (fetched with urllib). Scans for common
DOM sinks (innerHTML, document.write, eval, insertAdjacentHTML, setAttribute,
jQuery .html()) and sources (location.hash/search, postMessage, referrer),
then pairs each source with each sink as a candidate flow for manual review.
"""
import argparse
import datetime
import re
import sys
import urllib.request
from pathlib import Path

SINKS = {
    "innerHTML": r"\.\s*innerHTML\s*=",
    "outerHTML": r"\.\s*outerHTML\s*=",
    "document.write": r"document\s*\.\s*write(ln)?\s*\(",
    "eval": r"\beval\s*\(",
    "insertAdjacentHTML": r"\.\s*insertAdjacentHTML\s*\(",
    "setAttribute": r"\.\s*setAttribute\s*\(\s*['\"]?(on\w+|href|src|action|formaction)",
    "jQuery.html": r"\$\s*\([^)]*\)\s*\.\s*html\s*\(",
    "jQuery.append": r"\$\s*\([^)]*\)\s*\.\s*append\s*\(",
}

SOURCES = {
    "location.hash": r"location\s*\.\s*hash",
    "location.search": r"location\s*\.\s*search",
    "location.href": r"location\s*\.\s*href",
    "URLSearchParams": r"new\s+URLSearchParams",
    "postMessage": r"\.\s*addEventListener\s*\(\s*['\"]message['\"]",
    "event.data": r"\bevent\s*\.\s*data\b",
    "referrer": r"document\s*\.\s*referrer",
    "name": r"\bwindow\s*\.\s*name\b",
}


def load_text(target: str) -> str:
    if re.match(r"^https?://", target):
        req = urllib.request.Request(target, headers={"User-Agent": "dom-sink-grep/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read().decode("utf-8", errors="replace")
    return Path(target).read_text(encoding="utf-8", errors="replace")


def find_matches(text: str, patterns: dict, ctx: int):
    out = []
    lines = text.splitlines()
    for name, pat in patterns.items():
        rx = re.compile(pat)
        for i, line in enumerate(lines, 1):
            for m in rx.finditer(line):
                s = max(0, m.start() - ctx)
                e = min(len(line), m.end() + ctx)
                out.append({"name": name, "line": i, "snippet": line[s:e].strip()})
    return sorted(out, key=lambda x: (x["line"], x["name"]))


def main():
    ap = argparse.ArgumentParser(description="DOM sink/source grep for JS bundles")
    ap.add_argument("target", help="JS file path or URL")
    ap.add_argument("--out", help="write markdown report here")
    ap.add_argument("--ctx", type=int, default=60, help="context chars around match")
    args = ap.parse_args()

    try:
        text = load_text(args.target)
    except Exception as e:
        sys.exit(f"error loading {args.target}: {e}")

    sinks = find_matches(text, SINKS, args.ctx)
    sources = find_matches(text, SOURCES, args.ctx)

    lines_out = []
    lines_out.append(f"# DOM sink/source grep: {args.target}")
    lines_out.append(f"Generated: {datetime.datetime.utcnow().isoformat()}Z | file chars: {len(text)}")
    lines_out.append("")
    lines_out.append("## Sources")
    for s in sources:
        lines_out.append(f"| {s['name']} | line {s['line']} | `{s['snippet'][:100]}` |")
    if not sources:
        lines_out.append("(none)")
    lines_out.append("")
    lines_out.append("## Sinks")
    for s in sinks:
        lines_out.append(f"| {s['name']} | line {s['line']} | `{s['snippet'][:100]}` |")
    if not sinks:
        lines_out.append("(none)")
    lines_out.append("")
    lines_out.append("## Source -> Sink candidates (manual review needed)")
    lines_out.append("| source (line) | sink (line) |")
    if sources and sinks:
        for src in sources:
            for snk in sinks:
                lines_out.append(f"| {src['name']} ({src['line']}) | {snk['name']} ({snk['line']}) |")
    else:
        lines_out.append("(no candidates: missing source or sink)")
    report = "\n".join(lines_out) + "\n"

    print(report)
    if args.out:
        Path(args.out).write_text(report, encoding="utf-8")
        print(f"[+] report written: {args.out}", file=sys.stderr)
    print(f"[+] sources={len(sources)} sinks={len(sinks)} candidates={len(sources)*len(sinks)}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
