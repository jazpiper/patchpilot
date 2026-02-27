from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import apply_patch, extract_patch_text
from .report import write_report


def _read_input(path: str | None) -> str:
    if not path or path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="patchpilot")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_apply = sub.add_parser("apply", help="Validate and apply a patch (dry-run by default)")
    p_apply.add_argument("--in", dest="inp", default="-", help="Input file (default: stdin)")
    p_apply.add_argument("--repo", default=".", help="Target git repo (default: .)")
    p_apply.add_argument("--yes", action="store_true", help="Actually apply (default: dry-run)")
    p_apply.add_argument(
        "--allow-fuzz",
        action="store_true",
        help="Be more permissive about patch context (unidiff-zero, -C0, ignore-space-change)",
    )
    p_apply.add_argument(
        "--report",
        default=None,
        help="Write a PATCH_REPORT.md (default: <repo>/PATCH_REPORT.md)",
    )

    args = parser.parse_args(argv)

    if args.cmd == "apply":
        raw = _read_input(args.inp)
        patch = extract_patch_text(raw)
        repo = Path(args.repo)

        res = apply_patch(repo=repo, patch_text=patch, yes=args.yes, allow_fuzz=args.allow_fuzz)
        report_path = Path(args.report) if args.report else None
        rp = write_report(res, out=report_path)

        if res.ok and not args.yes:
            print("OK (dry-run): patch applies cleanly")
            print(f"Report: {rp.report_path}")
            return 0

        if res.ok and args.yes:
            print("OK: patch applied")
            print(f"Report: {rp.report_path}")
            return 0

        print("FAIL: patch did not apply")
        print(f"Report: {rp.report_path}")
        return 2

    return 1
