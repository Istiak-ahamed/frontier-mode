#!/usr/bin/env python3
"""Lint this repo for leaks and house-style breaks. Exits 1 on any hit.

Usage:
    CHECK_BANNED_WORDS=path/to/banned.txt python3 -I tools/check_repo.py [--root .]

Checks every text file in the repo (skips .git, caches and build output):

  names       private words that must never appear. They are never stored in this repo.
              Point CHECK_BANNED_WORDS at a local text file with one word per line.
              The check refuses to run without it or with an empty list (# starts a
              comment). A names hit prints only file:line and [redacted], and any other
              hit on such a line is redacted too. CHECK_ALLOW_PATTERNS may point at a
              local file of regexes (one per line): a name inside a span they match is
              allowed. Set but missing, empty or invalid stops the run.
  unreadable  a file that cannot be read or is not UTF-8 (the check fails closed)
  em-dash     the em dash character
  oxford      a comma before the final "and" or "or" in a list of three or more
  path        local machine paths (home folders)
  email       email addresses
  phone       phone numbers (10 or more digits)

LICENSE is excluded from the em-dash and oxford checks. It is the verbatim Apache 2.0
text and must not be edited.

Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import re
import sys

_BANNED = os.environ.get("CHECK_BANNED_WORDS")
if not _BANNED or not os.path.isfile(_BANNED):
    sys.exit("check_repo: set CHECK_BANNED_WORDS to a local file of banned words (one per line)")
try:
    with open(_BANNED, encoding="utf-8") as _fh:
        NAMES = [w.strip() for w in _fh if w.strip() and not w.lstrip().startswith("#")]
except (OSError, UnicodeDecodeError):
    sys.exit("check_repo: the CHECK_BANNED_WORDS file could not be read as UTF-8 text")
if not NAMES:
    # Fail closed: an empty list would otherwise match every line or nothing at all.
    sys.exit("check_repo: the CHECK_BANNED_WORDS file has no words (blank lines and # comments do not count)")

# Optional allowlist. CHECK_ALLOW_PATTERNS names a local file of regular expressions, one per line (# starts a
# comment). A names hit that sits wholly inside a span one of them matches does not count: the spans are blanked
# and the names check runs again on what is left, so another word on the same line is still caught. It fails
# closed like the word list: set but missing, unreadable, empty or holding a bad pattern stops the run. The
# patterns are never printed.
ALLOW: list = []
_ALLOW = os.environ.get("CHECK_ALLOW_PATTERNS")
if _ALLOW is not None:
    if not _ALLOW or not os.path.isfile(_ALLOW):
        sys.exit("check_repo: CHECK_ALLOW_PATTERNS is set but is not a readable file")
    try:
        with open(_ALLOW, encoding="utf-8") as _fh:
            _PATS = [p.rstrip("\n") for p in _fh if p.strip() and not p.lstrip().startswith("#")]
    except (OSError, UnicodeDecodeError):
        sys.exit("check_repo: the CHECK_ALLOW_PATTERNS file could not be read as UTF-8 text")
    if not _PATS:
        sys.exit("check_repo: the CHECK_ALLOW_PATTERNS file has no patterns (blank lines and # comments do not count)")
    try:
        ALLOW = [re.compile(p) for p in _PATS]
    except re.error:
        sys.exit("check_repo: the CHECK_ALLOW_PATTERNS file has a line that is not a valid regular expression")


def unallowed(line: str) -> str:
    """The line with every allowlisted span blanked out, so only names outside those spans count."""
    if not ALLOW:
        return line
    chars = list(line)
    for pat in ALLOW:
        for m in pat.finditer(line):
            chars[m.start():m.end()] = " " * (m.end() - m.start())
    return "".join(chars)

SKIP_DIRS = {".git", "node_modules", "out", "dist", "build", "__pycache__", ".venv"}
TEXT_EXT = {".md", ".py", ".json", ".jsonl", ".txt", ".ts", ".js", ".yml", ".yaml", ".toml", ".html", ".css", ".sh", ""}
STYLE_EXEMPT = {"LICENSE"}

RE_NAMES = re.compile("|".join(re.escape(n) for n in NAMES), re.I)
RE_EMDASH = re.compile(chr(0x2014))
RE_OXFORD = re.compile(r"[^,.;:!?()\n|]+,[^,.;:!?()\n|]+,\s+(and|or)\s", re.I)
# Built from parts so this file does not flag itself.
RE_PATH = re.compile("/" + "Users" + "/|/" + "home" + r"/[a-z]|[A-Z]:\\\\" + "Users")
RE_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
RE_PHONE = re.compile(r"(?<![\w.#/:-])\+?\d[\d ()-]{8,}\d(?![\w.])")


def iter_files(root: pathlib.Path):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            p = pathlib.Path(dp) / fn
            if p.suffix.lower() in TEXT_EXT:
                yield p


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    root = pathlib.Path(args.root).resolve()
    hits: list[str] = []
    scanned = 0
    for p in iter_files(root):
        rel = p.relative_to(root).as_posix()
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            hits.append(f"{rel}: unreadable: [redacted]")  # fail closed, never print the bytes
            continue
        scanned += 1
        style = rel not in STYLE_EXEMPT
        for i, line in enumerate(text.splitlines(), 1):
            named = RE_NAMES.search(unallowed(line)) is not None

            def hit(kind, named=named, line=line, i=i):
                shown = "[redacted]" if named else line.strip()[:120]
                hits.append(f"{rel}:{i}: {kind}: {shown}")
            if named:
                hit("names")
            if style and RE_EMDASH.search(line):
                hit("em-dash")
            if RE_PATH.search(line):
                hit("path")
            if RE_EMAIL.search(line):
                hit("email")
            for m in RE_PHONE.finditer(line):
                if len(re.sub(r"\D", "", m.group(0))) >= 10:
                    hit("phone")
                    break
        if style:
            # Prose is hard-wrapped: join single newlines so a list split over lines is still seen.
            flat = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
            for m in RE_OXFORD.finditer(flat):
                line_no = text.count("\n", 0, m.end() - 1) + 1
                shown = "[redacted]" if RE_NAMES.search(m.group(0)) else m.group(0).strip()[-100:]
                hits.append(f"{rel}:{line_no}: oxford: {shown}")
    for h in hits:
        print(h)
    print(f"check_repo: {scanned} files scanned, {len(hits)} hits", file=sys.stderr)
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
