#!/usr/bin/env python3
"""bucket_probe.py - anonymous misconfiguration probe for S3 / GCS / Azure blob.

For each candidate bucket name, issues anonymous HTTP GETs against the three
major object stores and classifies the response:

  - PUBLIC_LIST    : ListBucketResult returned (anonymous listing works)
  - ACCESS_DENIED  : bucket exists but listing denied (AccessDenied / 403)
  - NO_SUCH_BUCKET : bucket does not exist (NoSuchBucket / 404 style)
  - ERROR          : network / TLS / unexpected status

Usage:
    python3 bucket_probe.py <name-or-list> [<name2> ...]
    python3 bucket_probe.py --names names.txt
    python3 bucket_probe.py -v name            # show raw response snippet

Exit codes: 0 = at least one probe classified, 1 = nothing classified.
"""

import re
import ssl
import sys
import urllib.error
import urllib.request

TIMEOUT = 10
UA = "Mozilla/5.0 (bucket_probe/1.0)"
SSL_CTX = ssl.create_default_context()

ENDPOINTS = {
    "s3": "https://{name}.s3.amazonaws.com/",
    "gcs": "https://{name}.storage.googleapis.com/",
    "azure": "https://{name}.blob.core.windows.net/?restype=container&comp=list",
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=SSL_CTX) as r:
            return r.status, r.read(200000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read(50000).decode("utf-8", "replace")
        except Exception:
            pass
        return e.code, body
    except Exception as e:
        return None, str(e)


def parse_list_result(xml):
    """Return key count from a ListBucketResult XML body, else None."""
    if "<ListBucketResult" not in xml:
        return None
    keys = re.findall(r"<Key>(.*?)</Key>", xml, re.S)
    marker = re.search(r"<IsTruncated>(.*?)</IsTruncated>", xml)
    return len(keys), (marker.group(1).lower() == "true" if marker else False)


def classify(provider, status, body):
    low = body.lower()
    if provider == "gcs":
        if status == 200 and ("<ListBucketResult" in body or "Contents" in body or
                              re.search(r"<Key>", body)):
            return "PUBLIC_LIST"
    else:
        if status == 200 and "<ListBucketResult" in body:
            return "PUBLIC_LIST"
    if status == 404 or "nosuchbucket" in low or "specified bucket" in low \
            or "does not exist" in low or "bucketnotfound" in low:
        return "NO_SUCH_BUCKET"
    if status == 403 or "accessdenied" in low or "denied" in low:
        return "ACCESS_DENIED"
    if status == 400 or "invalidbucketname" in low:
        return "NO_SUCH_BUCKET"
    return "ERROR"


def probe(name, verbose=False):
    out = {"name": name, "results": {}}
    for prov, tpl in ENDPOINTS.items():
        url = tpl.format(name=name)
        status, body = fetch(url)
        cls = classify(prov, status, body)
        entry = {"url": url, "status": status, "class": cls}
        if cls == "PUBLIC_LIST":
            parsed = parse_list_result(body)
            if parsed:
                entry["key_count"], entry["truncated"] = parsed
        if verbose and body:
            entry["snippet"] = body[:200].replace("\n", " ")
        out["results"][prov] = entry
    return out


def main():
    args = sys.argv[1:]
    verbose = "-v" in args
    args = [a for a in args if a != "-v"]
    names = []
    for a in args:
        if a.startswith("--names="):
            with open(a.split("=", 1)[1]) as f:
                names += [l.strip() for l in f if l.strip()]
        elif a == "--names":
            continue
        else:
            names.append(a)
    if not names:
        print(__doc__)
        return 1

    any_classified = False
    for n in names:
        r = probe(n, verbose)
        print(f"=== {n} ===")
        for prov, e in r["results"].items():
            line = f"  [{prov.upper():5}] HTTP {e['status']} -> {e['class']}"
            if "key_count" in e:
                line += f" (keys listed: {e['key_count']}, truncated={e['truncated']})"
            print(line)
            if verbose and "snippet" in e:
                print(f"         {e['snippet']}")
            if e["class"] in ("PUBLIC_LIST", "ACCESS_DENIED", "NO_SUCH_BUCKET"):
                any_classified = True
    return 0 if any_classified else 1


if __name__ == "__main__":
    sys.exit(main())
