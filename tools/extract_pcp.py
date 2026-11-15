#!/usr/bin/env python3
"""
extract_pcp.py — rebuild data/pcp-checks.csv and data/pcp-codes.csv from the
Plugin Check (PCP) source, so check names, error codes and severities come
from the tool itself instead of memory.

Maintainer tool. Usage:
    git clone --depth 1 https://github.com/WordPress/plugin-check.git <dir>
    python tools/extract_pcp.py <dir>            # writes both CSVs
    python tools/extract_pcp.py <dir> --dry-run  # prints counts only

Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
GH = "https://github.com/WordPress/plugin-check/blob/{ref}/{path}"

CALL = re.compile(r"add_result_(error|warning|message)_for_file\s*\(")
STR = re.compile(r"'((?:[^'\\]|\\.)*)'")
I18N = re.compile(r"(?:__|esc_html__)\(\s*'((?:[^'\\]|\\.)*)'")
CODE = re.compile(r"^[a-z0-9_]+$")


def _args(src: str, start: int) -> tuple[str, int]:
    """Return the text inside the parentheses that open at src[start-1]."""
    depth, i = 1, start
    while i < len(src) and depth:
        c = src[i]
        if c == "'":
            i += 1
            while i < len(src) and src[i] != "'":
                i += 2 if src[i] == "\\" else 1
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        i += 1
    return src[start:i - 1], i


def checks(pcp: Path) -> list[dict]:
    repo = (pcp / "includes/Checker/Default_Check_Repository.php").read_text(encoding="utf-8")
    out = []
    for slug, cls in re.findall(r"'([a-z0-9_]+)'\s*=>\s*new Checks\\(\w+\\\w+)\(\)", repo):
        rel = "includes/Checker/Checks/" + cls.replace("\\", "/") + ".php"
        src = (pcp / rel).read_text(encoding="utf-8")
        desc = re.search(r"function get_description\(\)[^{]*\{\s*return __\(\s*'((?:[^'\\]|\\.)*)'", src)
        cats = re.findall(r"Check_Categories::CATEGORY_(\w+)", src)
        sniffs = re.search(r"'sniffs'\s*=>\s*'([^']+)'", src)
        out.append({
            "check": slug,
            "group": cls.split("\\")[0],
            "categories": " ".join(c.lower() for c in dict.fromkeys(cats)),
            "description": desc.group(1).replace("\\'", "'") if desc else "",
            "sniffs": sniffs.group(1) if sniffs else "",
            "file": rel,
        })
    return out


def _split(body: str) -> list[str]:
    """Split a call's argument text on top-level commas."""
    out, depth, cur, i = [], 0, "", 0
    while i < len(body):
        c = body[i]
        if c == "'":
            j = i + 1
            while j < len(body) and body[j] != "'":
                j += 2 if body[j] == "\\" else 1
            cur += body[i:j + 1]
            i = j + 1
            continue
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        if c == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += c
        i += 1
    if cur.strip():
        out.append(cur.strip())
    return out


def codes(pcp: Path, chk: list[dict]) -> list[dict]:
    rows, seen = [], set()
    for c in chk:
        src = (pcp / c["file"]).read_text(encoding="utf-8")
        for m in CALL.finditer(src):
            body, _ = _args(src, m.end())
            args = _split(body)
            sev = m.group(1)
            # (result, message, code, ...) or, for *_message_*, (result, is_error, message, code, ...)
            mi = 2 if sev == "message" else 1
            if len(args) <= mi + 1:
                continue
            code_arg = args[mi + 1]
            lit = re.fullmatch(r"'([^']+)'", code_arg)
            if not lit:
                pre = re.match(r"'([^']+)'\s*\.", code_arg)  # 'prefix_' . $var
                if not pre:
                    continue  # code built from a variable: PHPCS sniff codes cover it
                code = pre.group(1) + "*"
            else:
                code = lit.group(1)
            msg = I18N.search(args[mi])
            if sev == "message":
                sev = "error or warning (depends on context)"
            key = (c["check"], code)
            if key in seen:
                continue
            seen.add(key)
            line = src.count("\n", 0, m.start()) + 1
            rows.append({
                "code": code,
                "check": c["check"],
                "severity": sev,
                "message": (msg.group(1).replace("\\'", "'") if msg else ""),
                "file": f"{c['file']}#L{line}",
            })
    return rows


def ruleset(pcp: Path) -> list[dict]:
    """Sniffs that the plugin_review_phpcs check runs (phpcs-rulesets/plugin-check.ruleset.xml)."""
    rel = "phpcs-rulesets/plugin-check.ruleset.xml"
    xml = (pcp / rel).read_text(encoding="utf-8")
    rows = []
    for m in re.finditer(r'<rule ref="([A-Za-z][\w.]+)"\s*(/>|>(.*?)</rule>)', xml, re.S):
        body = m.group(3) or ""
        typ = re.search(r"<type>(\w+)</type>", body)
        sev = re.search(r"<severity>(\d+)</severity>", body)
        funcs = re.findall(r'<element key="(\w+)"', body)
        note = []
        if sev:
            note.append(f"severity {sev.group(1)}")
        if funcs:
            note.append("functions: " + " ".join(funcs))
        line = xml.count("\n", 0, m.start()) + 1
        rows.append({
            "code": m.group(1),
            "check": "plugin_review_phpcs",
            "severity": typ.group(1) if typ else "sniff default",
            "message": "; ".join(note),
            "file": f"{rel}#L{line}",
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pcp", help="path to a plugin-check git checkout")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    pcp = Path(a.pcp)
    ver = re.search(r"\*\s*Version:\s*(\S+)", (pcp / "plugin.php").read_text(encoding="utf-8")).group(1)
    ref = subprocess.run(["git", "-C", str(pcp), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    day = subprocess.run(["git", "-C", str(pcp), "log", "-1", "--format=%cs"], capture_output=True, text=True).stdout.strip()
    today = dt.date.today().isoformat()
    chk = checks(pcp)
    cod = codes(pcp, chk) + ruleset(pcp)
    print(f"plugin-check {ver} ({ref[:7]}, {day}): {len(chk)} checks, {len(cod)} literal codes")
    if a.dry_run:
        return 0
    src = f"plugin-check {ver} @ {ref[:7]} ({day})"
    with open(DATA / "pcp-checks.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["check", "group", "categories", "description", "sniffs", "source", "doc_url", "trust", "checked_on"])
        w.writeheader()
        for c in chk:
            w.writerow({**{k: c[k] for k in ("check", "group", "categories", "description", "sniffs")},
                        "source": src, "doc_url": GH.format(ref=ref[:7], path=c["file"]),
                        "trust": "官方原始碼", "checked_on": today})
    with open(DATA / "pcp-codes.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["code", "check", "severity", "message", "source", "doc_url", "trust", "checked_on"])
        w.writeheader()
        for r in cod:
            path, line = r["file"].split("#")
            w.writerow({**{k: r[k] for k in ("code", "check", "severity", "message")},
                        "source": src, "doc_url": GH.format(ref=ref[:7], path=path) + "#" + line,
                        "trust": "官方原始碼", "checked_on": today})
    return 0


if __name__ == "__main__":
    sys.exit(main())
