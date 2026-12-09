#!/usr/bin/env python3
import argparse
import os
import sys

from guards import local
from guards.action import PROMPT, SHELL, WRITE, Action
from guards.engine import evaluate
from guards.verdict import ASK, DENY

EXIT_CODES = {DENY: 2, ASK: 3}


def parse():
    parser = argparse.ArgumentParser(prog="check.py")
    parser.add_argument("kind", choices=(SHELL, WRITE, PROMPT))
    parser.add_argument("value", nargs="?", default="")
    parser.add_argument("--cwd", default=os.getcwd())
    parser.add_argument("--session-dir")
    return parser.parse_args()


def main():
    args = parse()
    action = Action(
        args.kind,
        cwd=args.cwd,
        session_dir=args.session_dir or args.cwd,
        command=args.value if args.kind == SHELL else "",
        paths=(args.value,) if args.kind == WRITE else (),
    )
    verdict = evaluate(action)
    if verdict is None:
        note = local.context(action)
        if note:
            print(note)
        return 0
    print(f"{verdict.decision}: {verdict.reason}", file=sys.stderr)
    return EXIT_CODES[verdict.decision]


sys.exit(main())
