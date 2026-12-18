#!/usr/bin/env python3
"""account_pool — manage YOUR OWN test accounts for authenticated testing.

For vuln classes that need accounts (IDOR two-account diffing, privilege
boundary tests, MFA/session flows). You register accounts on the target,
feed them here once, and every later session reuses them without re-login
while the session is still valid.

Subcommands:
  add        add an account (URL, login endpoint, credentials, auth type)
  list       show pool + session validity guess
  login      POST credentials to the login endpoint, store cookies/token
  refresh    re-login all accounts whose probe failed
  probe      test whether stored session still works (authenticated check)
  export     print session as curl command / cookie header / bearer token
  delete     remove an account

Storage: accounts.json next to this file (auto-gitignored).
"""
import argparse, json, os, sys, time, urllib.request, urllib.parse, http.cookiejar

STORE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "accounts.json")


def load():
    if os.path.exists(STORE):
        return json.load(open(STORE))
    return {"accounts": []}


def save(pool):
    json.dump(pool, open(STORE, "w"), indent=1)


def get(acc):
    return next((a for a in load()["accounts"] if a["name"] == acc), None)


def do_login(acc):
    """POST login, capture session: either bearer token in JSON body or cookies."""
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    data = urllib.parse.urlencode(acc["fields"]).encode()
    req = urllib.request.Request(acc["login_url"], data=data,
                                 headers={"User-Agent": "account_pool/0.1",
                                          "Content-Type": "application/x-www-form-urlencoded"})
    body = {}
    try:
        resp = op.open(req, timeout=15)
        raw = resp.read().decode(errors="replace")
        try: body = json.loads(raw)
        except Exception: body = {"_raw": raw[:500]}
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:200]
        return None, f"login rejected: HTTP {e.code} — server said: {detail}"
    except Exception as e:
        return None, f"login request failed: {e}"
    cookies = {c.name: c.value for c in jar}
    token = None
    for k in ("token", "access_token", "jwt", "session", "auth", "id"):
        if isinstance(body, dict) and k in body:
            token = body[k]; break
    # persist: mutate the COPY from disk, not the stale object reference
    pool = load()
    stored = next((a for a in pool["accounts"] if a["name"] == acc["name"]), acc)
    stored["cookies"] = cookies
    stored["token"] = token
    stored["logged_in_at"] = time.time()
    save(pool)
    acc.update({"cookies": cookies, "token": token, "logged_in_at": stored["logged_in_at"]})
    return {"cookies": cookies, "token": token, "body_keys": list(body)[:8]}, None


def auth_headers(acc):
    h = {"User-Agent": "account_pool/0.1"}
    if acc.get("token"):
        h["Authorization"] = f"Bearer {acc['token']}"
    elif acc.get("cookies"):
        h["Cookie"] = "; ".join(f"{k}={v}" for k, v in acc["cookies"].items())
    return h


def cmd_add(args):
    pool = load()
    if get(args.name):
        print(f"  [-] '{args.name}' already exists"); sys.exit(1)
    fields = {}
    for kv in args.fields:
        k, _, v = kv.partition("=")
        fields[k] = v
    acc = {"name": args.name, "base_url": args.base_url, "login_url": args.login_url,
           "fields": fields, "probe_path": args.probe_path, "cookies": {}, "token": None}
    pool["accounts"].append(acc)
    save(pool)
    print(f"  [+] added '{args.name}' ({args.login_url})")


def cmd_login(args):
    acc = get(args.name) or sys.exit(f"  [-] unknown account '{args.name}'")
    res, err = do_login(acc)
    if err: print(f"  [-] {err}"); sys.exit(1)
    kind = "bearer token" if res["token"] else "cookies"
    print(f"  [+] logged in via {kind}: cookies={list(res['cookies'])} body_keys={res['body_keys']}")


def cmd_probe(args):
    acc = get(args.name) or sys.exit(f"  [-] unknown account '{args.name}'")
    url = acc["base_url"].rstrip("/") + acc["probe_path"]
    req = urllib.request.Request(url, headers=auth_headers(acc))
    try:
        r = urllib.request.urlopen(req, timeout=15)
        print(f"  [+] session LIVE: {r.status} from {url}")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            print(f"  [-] session DEAD ({e.code}) — run login again"); sys.exit(1)
        print(f"  [~] got {e.code} — session probably live (endpoint may need params)")
    except Exception as e:
        print(f"  [-] probe error: {e}"); sys.exit(1)


def cmd_refresh(args):
    for acc in load()["accounts"]:
        res, err = do_login(acc)
        print(f"  [{'+' if not err else '-'}] {acc['name']}: {err or ('ok, ' + ('token' if res['token'] else 'cookies'))}")


def cmd_export(args):
    acc = get(args.name) or sys.exit(f"  [-] unknown account '{args.name}'")
    url = acc["base_url"].rstrip("/") + args.path
    if args.fmt == "curl":
        h = " ".join(f"-H '{k}: {v}'" for k, v in auth_headers(acc).items())
        print(f"curl -s {h} '{url}'")
    elif args.fmt == "header":
        h = auth_headers(acc)
        print("\n".join(f"{k}: {v}" for k, v in h.items()))
    else:
        h = auth_headers(acc)
        print(h.get("Authorization") or h.get("Cookie", ""))


def cmd_list(args):
    pool = load()
    if not pool["accounts"]:
        print("  (empty pool — add with: add --name a --login-url ... --fields user=x&pass=y)")
        return
    for a in pool["accounts"]:
        kind = "token" if a.get("token") else ("cookies" if a.get("cookies") else "NO SESSION")
        print(f"  - {a['name']:<16} {a['base_url']}  [{kind}] probe={a['probe_path']}")


def cmd_delete(args):
    pool = load()
    pool["accounts"] = [a for a in pool["accounts"] if a["name"] != args.name]
    save(pool)
    print(f"  [-] deleted '{args.name}'")


def main():
    ap = argparse.ArgumentParser(prog="account_pool", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add"); s.add_argument("--name", required=True)
    s.add_argument("--base-url", required=True); s.add_argument("--login-url", required=True)
    s.add_argument("--fields", nargs="+", required=True, help="user=bob&pass=... as user=bob pass=...")
    s.add_argument("--probe-path", default="/api/me"); s.set_defaults(fn=cmd_add)
    s = sub.add_parser("login"); s.add_argument("--name", required=True); s.set_defaults(fn=cmd_login)
    s = sub.add_parser("probe"); s.add_argument("--name", required=True); s.set_defaults(fn=cmd_probe)
    s = sub.add_parser("refresh"); s.set_defaults(fn=cmd_refresh)
    s = sub.add_parser("export"); s.add_argument("--name", required=True)
    s.add_argument("--path", required=True); s.add_argument("--fmt", choices=["curl", "header", "raw"], default="curl")
    s.set_defaults(fn=cmd_export)
    s = sub.add_parser("list"); s.set_defaults(fn=cmd_list)
    s = sub.add_parser("delete"); s.add_argument("--name", required=True); s.set_defaults(fn=cmd_delete)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
