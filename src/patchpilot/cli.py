from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import apply_patch, extract_patch_text
from .report import write_report
from .verify import run_verify, suggest_commands
from .verify_report import write_verify_report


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

    p_verify = sub.add_parser("verify", help="Run post-apply verification commands")
    p_verify.add_argument("--repo", default=".", help="Target git repo (default: .)")
    p_verify.add_argument(
        "--cmd",
        action="append",
        default=[],
        help="Command to run (repeatable). Example: --cmd 'pnpm -s test'",
    )
    p_verify.add_argument(
        "--auto",
        action="store_true",
        help="Use best-effort suggested commands for the repo (runs them)",
    )
    p_verify.add_argument(
        "--max-output-chars",
        type=int,
        default=20000,
        help="Max characters to keep per stdout/stderr (default: 20000)",
    )
    p_verify.add_argument(
        "--report",
        default=None,
        help="Write a VERIFY_REPORT.md (default: <repo>/VERIFY_REPORT.md)",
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

    if args.cmd == "verify":
        repo = Path(args.repo)
        commands: list[str] = []
        if args.auto:
            commands += suggest_commands(repo)
        commands += list(args.cmd or [])

        # de-dupe while preserving order
        seen: set[str] = set()
        deduped: list[str] = []
        for c in commands:
            c = (c or "").strip()
            if c and c not in seen:
                deduped.append(c)
                seen.add(c)

        res = run_verify(repo=repo, commands=deduped, max_output_chars=args.max_output_chars)
        report_path = Path(args.report) if args.report else None
        rp = write_verify_report(res, out=report_path)

        if res.ok:
            print("OK: verify passed")
            print(f"Report: {rp.report_path}")
            return 0

        print("FAIL: verify failed")
        print(f"Report: {rp.report_path}")
        return 3

    return 1
