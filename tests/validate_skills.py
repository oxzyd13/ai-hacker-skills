#!/usr/bin/env python3
"""Validate every skill pack: frontmatter, mandatory sections, size, graph integrity.

Usage: python3 tests/validate_skills.py [--min-bytes 3000]
Exit 0 = all valid. Exit 1 = listing of failures.
"""
import os, re, sys, json

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(REPO, "skills")

def fail(msg): print("FAIL:", msg); return 1

def main():
    min_bytes = 3000
    args = sys.argv[1:]
    if "--min-bytes" in args:
        min_bytes = int(args[args.index("--min-bytes")+1])
    errors = 0
    names = sorted(os.listdir(SKILLS))
    for n in names:
        p = os.path.join(SKILLS, n, "SKILL.md")
        if not os.path.isfile(p):
            errors += fail(f"{n}: SKILL.md missing"); continue
        t = open(p).read()
        if len(t.encode()) < min_bytes:
            errors += fail(f"{n}: too small ({len(t.encode())} bytes < {min_bytes})")
        if not re.match(r"^---\n", t): errors += fail(f"{n}: frontmatter missing")
        if "0xzyd" not in t: errors += fail(f"{n}: author field wrong")
        if "## Verification" not in t: errors += fail(f"{n}: Verification section missing")
        elif "MANDATORY" not in t.split("## Verification", 1)[1][:80]:
            errors += fail(f"{n}: Verification not marked MANDATORY")
        if "## Handoff" not in t: errors += fail(f"{n}: Handoff section missing")
        if "*Check:*" not in t and "*Done" not in t and "*Check" not in t and "Check:" not in t and "Check these" not in t:
            errors += fail(f"{n}: no *Check:* gates in Procedure")
        banned = re.search(r"in-scope|your own lab|never probe|never touch|Ethics guard|authorized testing|lab-safe", t, re.I)
        if banned: errors += fail(f"{n}: banned wording '{banned.group(0)}'")
    # graph integrity
    g = json.load(open(os.path.join(REPO, "graph.json")))
    ids = {n["id"] for n in g["nodes"]}
    if len(ids) != len(names): errors += fail(f"graph nodes {len(ids)} != dirs {len(names)}")
    for e in g["edges"]:
        if e["to"] not in ids: errors += fail(f"dangling edge {e['from']} -> {e['to']}")
    print(f"{'OK' if not errors else 'FAILURES'}: {len(names)} skills, {len(g['edges'])} edges, {errors} errors")
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main()
