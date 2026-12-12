"""Command line for crypto-post-lint."""

from __future__ import annotations

import argparse
import json
import os
import sys

from .counting import MAX_LENGTH
from .lint import OK_SCORE, MAX_SCORE, append_history, lint, load_banned, load_history

DEFAULT_BANNED = "banned_terms.local.txt"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="crypto-post-lint",
        description="Check a draft crypto post before you publish it. Offline. Scores 0 to 50.",
    )
    p.add_argument("file", nargs="?", help="text file with the draft, or - for stdin (default: stdin)")
    p.add_argument("-t", "--text", help="the draft text, given directly")
    p.add_argument("--history", help="history file (JSON lines) to check repeats against")
    p.add_argument("--banned", help="local banned-terms file, one term per line (default: ./%s if it exists)" % DEFAULT_BANNED)
    p.add_argument("--save", action="store_true", help="append the draft to --history if its verdict is not FIX")
    p.add_argument("--limit", type=int, default=MAX_LENGTH, help="character limit (default %(default)s)")
    p.add_argument("--min-score", type=int, default=OK_SCORE, help="exit 1 when the score is below this (default %(default)s)")
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    return p


def _read_input(args: argparse.Namespace) -> str:
    if args.text is not None:
        return args.text
    if args.file and args.file != "-":
        with open(args.file, encoding="utf-8") as fh:
            return fh.read()
    return sys.stdin.read()


def format_text(res) -> str:
    lines = [
        "Score: %d/%d  %s" % (res.score, MAX_SCORE, res.verdict),
        "Length: %d/%d" % (res.length, res.limit),
    ]
    if not res.findings:
        lines.append("No problems found.")
    for f in res.findings:
        extra = ""
        if f.matches:
            extra = "  [" + ", ".join(f.matches[:6]) + "]"
        lines.append("- (-%d) %s: %s%s" % (f.penalty, f.rule, f.message, extra))
    lines.append("This is a style and wording check only. It is not financial advice and guarantees nothing.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        text = _read_input(args).strip()
    except OSError as exc:
        print("error: cannot read input: %s" % exc, file=sys.stderr)
        return 2
    if not text:
        print("error: the draft is empty", file=sys.stderr)
        return 2
    banned_path = args.banned
    if banned_path is None and os.path.exists(DEFAULT_BANNED):
        banned_path = DEFAULT_BANNED
    res = lint(text, history=load_history(args.history), banned=load_banned(banned_path), limit=args.limit)
    if args.json:
        print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(format_text(res))
    if args.save:
        if not args.history:
            print("error: --save needs --history", file=sys.stderr)
            return 2
        if res.verdict != "FIX":
            append_history(args.history, text)
    return 0 if (res.verdict != "FIX" and res.score >= args.min_score) else 1
