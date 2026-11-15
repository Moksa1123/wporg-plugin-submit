#!/usr/bin/env python3
"""
wporg.py — single entry point for the wporg-plugin-submit skill.

    python scripts/wporg.py search "<question, zh or en>" [--domain D] [-n 5] [--json]
    python scripts/wporg.py lookup <code-or-check-or-rule-id>
    python scripts/wporg.py preflight [<plugin-dir-or-zip>]      # runs scripts/preflight.py (= preflight.sh)
    python scripts/wporg.py build [build-zip.sh options]          # runs scripts/build-zip.sh
    python scripts/wporg.py stats                                 # rows per data file, PCP version
    python scripts/wporg.py pending                               # open questions (data/pending.csv)

Domains for search: rules, errors, codes, checks, refs, pending (default: all).
Every data row carries source / doc_url / trust; print them when you answer.
Exit codes: search/lookup 0 when something was found, 1 when nothing; preflight
and build pass through the shell script's exit code. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
REFS = ROOT / "references"

DOMAINS = {
    "rules": ("rules.csv", "id"),
    "errors": ("plugin-check-errors.csv", "code"),
    "codes": ("pcp-codes.csv", "code"),
    "checks": ("pcp-checks.csv", "check"),
    "pending": ("pending.csv", "question"),
}


def use_utf8_stdout() -> None:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")


def load(domain: str) -> list[dict]:
    if domain == "refs":
        return load_refs()
    fname, _ = DOMAINS[domain]
    with open(DATA / fname, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["_domain"] = domain
    return rows


def load_refs() -> list[dict]:
    """Each ## section of references/*.md becomes one searchable row."""
    rows = []
    for p in sorted(REFS.glob("*.md")):
        text = p.read_text(encoding="utf-8")
        parts = re.split(r"(?m)^(?=## )", text)
        for part in parts:
            head = part.splitlines()[0].lstrip("# ").strip() if part.strip() else ""
            rows.append({"_domain": "refs", "file": f"references/{p.name}", "section": head,
                         "text": part.strip()[:1200]})
    return rows


def terms() -> list[tuple[str, str]]:
    with open(DATA / "terms-zh.csv", encoding="utf-8", newline="") as f:
        return [(r["zh"].lower(), r["en"].lower()) for r in csv.DictReader(f)]


def tokens(query: str) -> list[str]:
    q = query.lower()
    toks = [t for t in re.split(r"[^\w.\-:*]+", q) if len(t) > 1 or re.match(r"[一-鿿]", t)]
    for zh, en in terms():
        if zh in q:
            toks += en.split()
    # Chinese runs also match as 2-char pieces, so 「被退件說 hidden files」 finds 退件.
    for run in re.findall(r"[一-鿿]+", q):
        toks += [run[i:i + 2] for i in range(len(run) - 1)] or [run]
    return list(dict.fromkeys(toks))


def score(row: dict, toks: list[str], key: str | None) -> int:
    blob = " ".join(str(v) for k, v in row.items() if not k.startswith("_")).lower()
    head = (str(row.get(key, "")) if key else str(row.get("section", ""))) + " " + str(row.get("zh", ""))
    head = head.lower()
    s = 0
    for t in toks:
        if t in head:
            s += 3
        if t in blob:
            s += 1
    # Rules are the answer-level rows; codes/checks back them up.
    return s + 2 if s and row.get("_domain") == "rules" else s


def search(query: str, domain: str | None = None, n: int = 5) -> list[dict]:
    toks = tokens(query)
    hits = []
    for d in ([domain] if domain else list(DOMAINS) + ["refs"]):
        key = DOMAINS[d][1] if d in DOMAINS else None
        for r in load(d):
            s = score(r, toks, key)
            if s:
                hits.append((s, r))
    hits.sort(key=lambda x: -x[0])
    return [dict(r, _score=s) for s, r in hits[:n]]


def lookup(code: str) -> list[dict]:
    want = code.lower()
    out = []
    for d in DOMAINS:
        key = DOMAINS[d][1]
        for r in load(d):
            v = str(r.get(key, "")).lower()
            if v == want or (v.endswith("*") and want.startswith(v[:-1])):
                out.append(r)
    if not out:  # partial: sniff code given without its last part, or a longer sniff code
        for d in ("errors", "codes"):
            for r in load(d):
                v = r["code"].lower()
                if want.startswith(v + ".") or v.startswith(want + "."):
                    out.append(r)
    if not out and want.count(".") >= 3:  # same sniff, different error code
        sniff = ".".join(want.split(".")[:3])
        for d in ("errors", "codes"):
            out += [r for r in load(d) if r["code"].lower().startswith(sniff)]
    return out


def show(r: dict) -> str:
    d = r["_domain"]
    if d == "refs":
        return f"[refs] {r['file']} § {r['section']}\n    {r['text'][:300].replace(chr(10), ' ')}"
    key = DOMAINS[d][1]
    lines = [f"[{d}] {r.get(key, '')}"]
    for k in ("zh", "rule", "gate", "meaning", "fix", "severity", "message", "description", "preflight", "reference",
              "why_not_found", "status"):
        if r.get(k):
            lines.append(f"    {k}: {r[k]}")
    if d != "pending":
        lines.append(f"    trust: {r.get('trust', '?')} | source: {r.get('source', '')}")
        if r.get("doc_url"):
            lines.append(f"    doc_url: {r['doc_url']}")
    return "\n".join(lines)


def stats() -> dict:
    out = {d: len(load(d)) for d in DOMAINS}
    out["refs"] = len(list(REFS.glob("*.md")))
    with open(DATA / "pcp-checks.csv", encoding="utf-8", newline="") as f:
        src = next(csv.DictReader(f))["source"]
    out["pcp_source"] = src
    return out


def bash() -> str:
    """Git Bash on Windows (not the WSL launcher in System32), bash elsewhere."""
    if os.name == "nt":
        git = shutil.which("git")
        if git:
            for cand in (Path(git).parent.parent / "bin" / "bash.exe", Path(git).parent / "bash.exe"):
                if cand.is_file():
                    return str(cand)
    b = shutil.which("bash")
    if not b:
        sys.exit("bash not found (install Git for Windows on Windows)")
    return b


def run_script(name: str, args: list[str]) -> int:
    return subprocess.call([bash(), str(HERE / name), *args])


def main(argv: list[str] | None = None) -> int:
    use_utf8_stdout()
    ap = argparse.ArgumentParser(description="wporg-plugin-submit entry point")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--domain", choices=list(DOMAINS) + ["refs"])
    s.add_argument("-n", type=int, default=5)
    s.add_argument("--json", action="store_true")
    lk = sub.add_parser("lookup")
    lk.add_argument("code")
    lk.add_argument("--json", action="store_true")
    pf = sub.add_parser("preflight")
    pf.add_argument("target", nargs="?")
    sub.add_parser("build", add_help=False)
    sub.add_parser("stats")
    sub.add_parser("pending")

    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["build"]:
        return run_script("build-zip.sh", argv[1:])
    a = ap.parse_args(argv)

    if a.cmd == "preflight":  # same checks as preflight.sh, no bash needed
        return subprocess.call([sys.executable, str(HERE / "preflight.py"), *([a.target] if a.target else [])])
    if a.cmd == "stats":
        for k, v in stats().items():
            print(f"{k}: {v}")
        return 0
    if a.cmd == "pending":
        rows = [r for r in load("pending") if r.get("status") != "closed"]
        for r in rows:
            print(show(r))
        return 0
    hits = search(a.query, a.domain, a.n) if a.cmd == "search" else lookup(a.code)
    if a.json:
        print(json.dumps(hits, ensure_ascii=False, indent=1))
    elif not hits:
        print("Nothing found. Say so, do not guess; record it in data/pending.csv (待補).")
    else:
        print("\n".join(show(r) for r in hits))
    return 0 if hits else 1


if __name__ == "__main__":
    sys.exit(main())
