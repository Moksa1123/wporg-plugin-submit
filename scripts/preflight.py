#!/usr/bin/env python3
"""
preflight.py — pre-upload checks for a wordpress.org plugin package (stdlib only).

The implementation behind scripts/preflight.sh: same checks, same output lines,
same exit codes. preflight.sh hands over to this file whenever Python 3.8+ is on
PATH and keeps its own bash version as the fallback (WPORG_PREFLIGHT_BASH=1 forces
the bash version; the self-test checks both agree on the fixtures).

Usage:
    python scripts/preflight.py <plugin-dir>   |   <built.zip>   |   (no arg = cwd)
    WPORG_PREFIX=abcd,Abcd   override the detected plugin prefix for check [7]

Exit code 0 = all pass, 1 = at least one FAIL, 2 = bad target.
Rule sources: data/rules.csv (`python scripts/wporg.py search <topic>`).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

COMMENT = re.compile(r"^\s*(\*|//|#|/\*)")
NONCE_RX = re.compile(r"check_ajax_referer|check_admin_referer|wp_verify_nonce")
IGNORE_RX = re.compile(r"phpcs:(ignore|disable).*WordPress\.Security\.NonceVerification")
HANDLER_RX = re.compile(r"""add_action\s*\(\s*['"](wp_ajax_|admin_post_)""")
RAW_TAG_RX = re.compile(r"<script|<style|<link[^>]*stylesheet", re.I)
TEMPLATE_RX = re.compile(r"""type=[\\"']*text/(template|x-template|html)""", re.I)
FORBID_RX = re.compile(r"(^|[^A-Za-z0-9_>:$])(eval|create_function|passthru|proc_open|str_rot13|move_uploaded_file)\s*\(")
B64_RX = re.compile(r"(^|[^A-Za-z0-9_>:$])base64_decode\s*\(")
HEADER_RX = re.compile(r"^\s*\*?\s*Plugin Name:", re.M)
CONST_RX = re.compile(r"""(?:VERSION|_VER)\s*=\s*['"]([0-9][^'"]*)['"]""")
DEFINE_VER_RX = re.compile(r"""define\s*\(\s*['"][A-Za-z0-9_]*(?:VERSION|_VER)['"]\s*,\s*['"]([0-9][^'"]*)['"]""")
FUNC_RX = re.compile(r"^function\s+&?([A-Za-z_][A-Za-z0-9_]*)")
CLASS_RX = re.compile(r"^(?:(?:abstract|final|readonly)\s+)*(?:class|interface|trait|enum)\s+([A-Za-z_][A-Za-z0-9_]*)")
DEFINE_RX = re.compile(r"""define\s*\(\s*["']([A-Za-z_][A-Za-z0-9_]*)["']""")
OPTION_RX = re.compile(r"""add_option\s*\(\s*["']([A-Za-z_][A-Za-z0-9_-]*)["']""")
NAMESPACE_RX = re.compile(r"^\s*namespace\s+[A-Za-z]", re.M)
JUNK = ("node_modules", "tests", ".git", "phpcs.xml", "webpack.config.js", "package.json")
DEV_VENDOR = re.compile(r"^(squizlabs|phpunit|phpcompatibility.*|phpcsstandards)$", re.I)


class Report:
    def __init__(self) -> None:
        self.fails = 0

    def head(self, s: str) -> None:
        print(s)

    def ok(self, s: str) -> None:
        print(f"  ✓ {s}")

    def fail(self, s: str) -> None:
        print(f"  ✗ FAIL: {s}")
        self.fails += 1

    def warn(self, s: str) -> None:
        print(f"  ! warn: {s}")

    def lines(self, items) -> None:
        for i in items:
            print(f"        {i}")


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def walk(d: Path) -> list[Path]:
    return sorted(d.rglob("*"), key=lambda p: p.as_posix())


def third_party(rel: Path) -> bool:
    return "vendor" in rel.parts[:-1] or "node_modules" in rel.parts[:-1]


def code_lines(files: list[Path], root: Path, rx: re.Pattern) -> list[str]:
    """rel:line:text for non-comment lines matching rx."""
    out = []
    for f in files:
        for n, line in enumerate(read(f).splitlines(), 1):
            if not COMMENT.match(line) and rx.search(line):
                out.append(f"{f.relative_to(root).as_posix()}:{n}:{line}")
    return out


def first_match(text: str, rx: re.Pattern) -> str:
    m = rx.search(text)
    return m.group(1) if m else ""


def req_of(text: str, label: str) -> str:
    for line in text.splitlines():
        if re.match(r"^[\s*]*" + re.escape(label), line, re.I):
            m = re.search(r"[0-9]+(\.[0-9]+)*", line)
            return m.group(0) if m else ""
    return ""


def first_word(name: str) -> str:
    s = name.lstrip("_")
    s = re.sub(r"([a-z0-9])([A-Z]).*", r"\1", s)
    return s.split("_")[0].lower()


def run(target: str) -> int:
    r = Report()
    tmp = None
    t = Path(target)
    if t.is_file() and t.suffix.lower() == ".zip":
        tmp = Path(tempfile.mkdtemp())
        with zipfile.ZipFile(t) as z:
            z.extractall(tmp)
        subdirs = sorted(p for p in tmp.iterdir() if p.is_dir())
        d = subdirs[0] if subdirs else tmp
    else:
        d = t
    if not d.is_dir():
        print(f"ERROR: not a dir or zip: {target}", file=sys.stderr)
        return 2
    try:
        return checks(d, r)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def checks(d: Path, r: Report) -> int:
    print(f"→ preflight: {d}")
    every = walk(d)
    php = [p for p in every if p.is_file() and p.suffix == ".php" and not third_party(p.relative_to(d))]
    main = next((p for p in sorted(d.glob("*.php")) if HEADER_RX.search(read(p))), None)
    if main is None:
        main = next((p for p in php if HEADER_RX.search(read(p))), None)
    readmes = sorted((p for p in every if p.name.lower() == "readme.txt" and len(p.relative_to(d).parts) <= 2),
                     key=lambda p: len(p.relative_to(d).parts))
    readme = readmes[0] if readmes else None
    rel = lambda p: p.relative_to(d).as_posix()  # noqa: E731

    r.head("[1] hidden files")
    hidden = [p for p in every if p.name.startswith(".")]
    if not hidden:
        r.ok("no hidden files")
    else:
        r.fail("hidden files present:")
        r.lines(rel(p) for p in hidden)

    r.head("[2] dev/junk in package")
    names = {p.name for p in every}
    for j in JUNK:
        (r.fail(f"ships '{j}'") if j in names else r.ok(f"no {j}"))

    r.head("[3] vendor --no-dev")
    vendor = d / "vendor"
    if vendor.is_dir():
        dev = [p for p in vendor.rglob("*") if p.is_dir() and len(p.relative_to(vendor).parts) <= 2 and DEV_VENDOR.match(p.name)]
        (r.fail("vendor/ contains dev deps (run composer install --no-dev)") if dev else r.ok("vendor/ looks --no-dev"))
    else:
        r.warn("no vendor/ (ok only if plugin doesn't require composer autoload)")

    r.head("[4] version sync")
    if main:
        mt = read(main)
        hv = re.search(r"^\s*\*?\s*Version:\s*(.*?)\s*$", mt, re.M)
        hdr = hv.group(1) if hv else ""
        const = first_match(mt, CONST_RX) or first_match(mt, DEFINE_VER_RX)
        if not const:
            allphp = "\n".join(read(p) for p in php)
            const = first_match(allphp, CONST_RX) or first_match(allphp, DEFINE_VER_RX)
        tag = ""
        if readme:
            m = re.search(r"[Ss]table tag:\s*(.*?)\s*$", read(readme), re.M | re.I)
            tag = m.group(1) if m else ""
        print(f"      header={hdr} constant={const or '?'} stable_tag={tag or '?'}")
        ok = True
        if const and const != hdr:
            r.fail(f"version constant ({const}) != header ({hdr})")
            ok = False
        if tag and tag != hdr:
            r.fail(f"readme Stable tag ({tag}) != header ({hdr})")
            ok = False
        if ok:
            r.ok(f"versions agree ({hdr})")
    else:
        r.warn("no main plugin file found")

    r.head("[5] requires headers (main file vs readme)")
    if main and readme:
        mt, rt = read(main), read(readme)
        for label in ("Requires at least", "Requires PHP", "WC requires at least"):
            m, v = req_of(mt, label), req_of(rt, label)
            if m or v:
                if m == v:
                    r.ok(f"{label} = {m or 'unset'} (matches)")
                else:
                    r.fail(f"{label} mismatch: main={m or 'unset'} readme={v or 'unset'}")
        if re.search(r"MIN_(WC|PHP|WP)", mt):
            r.warn("main file has MIN_* gate constant(s) — confirm they match the headers above")
    else:
        r.warn("need both main file and readme.txt to compare requires")

    r.head("[6] PHPCS")
    ruleset = next((d / n for n in ("phpcs.xml", "phpcs.xml.dist") if (d / n).is_file()), None)
    phpcs = shutil.which("phpcs")
    if phpcs and ruleset:
        # Whole plugin, not just src/: reviewers sample every file.
        rc = subprocess.call([phpcs, f"--standard={ruleset}", "-q", "--report=summary", "--extensions=php",
                              "--ignore=*/vendor/*,*/node_modules/*", str(d)],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (r.ok("PHPCS clean") if rc == 0 else r.fail("PHPCS reported issues (run phpcs to see)"))
    else:
        r.warn("phpcs not run (no phpcs binary or ruleset; package ships without ruleset by design)")

    r.head("[7] prefixes")
    decls = []
    for f in php:
        text = read(f)
        ns = bool(NAMESPACE_RX.search(text))
        for line in text.splitlines():
            if not ns:
                for kind, rx in (("function", FUNC_RX), ("class", CLASS_RX)):
                    m = rx.match(line)
                    if m:
                        decls.append((kind, m.group(1), f))
            for kind, rx in (("constant", DEFINE_RX), ("option", OPTION_RX)):
                m = rx.search(line)
                if m:
                    decls.append((kind, m.group(1), f))
    if not decls:
        r.ok("no global functions/classes/constants/options declared")
    else:
        env = os.environ.get("WPORG_PREFIX", "")
        if env:
            prefixes = env.lower().replace(",", " ").split()
        else:
            prefixes = [Counter(first_word(n) for _, n, _ in decls).most_common(1)[0][0]]
        pre = " ".join(prefixes)
        print(f"      prefix: {pre}")
        bad = []
        for kind, name, f in decls:
            low = name.lower()
            if low.startswith("wp_") or name.startswith("_"):
                why = "reserved prefix (wp_ / __ / _)"
            elif not any(low.startswith(p) for p in prefixes):
                why = f"not prefixed with {pre}"
            else:
                continue
            bad.append(f"{kind} {name} — {why}  ({rel(f)})")
        short = [p for p in prefixes if len(p) < 4]
        if short:
            r.fail("prefix shorter than 4 characters: " + " ".join(short) + " (WPCS MIN_PREFIX_LENGTH = 4)")
        if bad:
            r.fail("unprefixed or reserved global names:")
            r.lines(bad)
        if not short and not bad:
            r.ok(f"all {len(decls)} global names use '{pre}'")

    r.head("[8] enqueue (no raw script/style tags)")
    raw = [x for x in code_lines(php, d, RAW_TAG_RX) if not TEMPLATE_RX.search(x)]
    if not raw:
        r.ok("no raw <script>/<style> in PHP")
    else:
        r.fail("raw tags (use wp_enqueue_* / wp_add_inline_script|style):")
        r.lines(x[:160] for x in raw)

    r.head("[9] nonce + capability")
    no_nonce, no_cap = [], []
    for f in php:
        text = read(f)
        if not re.search(r"\$_(POST|REQUEST)\[", text):
            continue
        has_nonce = bool(NONCE_RX.search(text))
        if not has_nonce and not IGNORE_RX.search(text):
            no_nonce.append(rel(f))
        elif has_nonce and "current_user_can" not in text:
            no_cap.append(rel(f))
    handlers = code_lines(php, d, HANDLER_RX)
    nonce_any = code_lines(php, d, NONCE_RX)
    if handlers and not nonce_any:
        r.fail("wp_ajax_/admin_post_ handlers registered but no nonce check anywhere")
    if no_nonce:
        r.fail("reads $_POST/$_REQUEST with no nonce check (or documented phpcs:ignore) in the file:")
        r.lines(no_nonce)
    if no_cap:
        r.warn("nonce checked but no current_user_can() in:")
        r.lines(no_cap)
    if not no_nonce and (not handlers or nonce_any):
        r.ok("every file reading $_POST/$_REQUEST verifies a nonce")

    r.head("[10] eval & forbidden functions")
    forbid = code_lines(php, d, FORBID_RX)
    if not forbid:
        r.ok("no eval/create_function/passthru/proc_open/str_rot13/move_uploaded_file")
    else:
        r.fail("forbidden functions (PCP error):")
        r.lines(x[:160] for x in forbid)
    b64 = code_lines(php, d, B64_RX)[:3]
    if b64:
        r.warn("base64_decode() — reviewers check it is not hiding code:")
        r.lines(x[:160] for x in b64)

    print("")
    if r.fails == 0:
        print("✓ PREFLIGHT PASS — safe to upload")
        return 0
    print(f"✗ PREFLIGHT: {r.fails} check(s) failed — fix before uploading")
    return 1


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    argv = sys.argv[1:] if argv is None else argv
    return run(argv[0] if argv else os.getcwd())


if __name__ == "__main__":
    sys.exit(main())
