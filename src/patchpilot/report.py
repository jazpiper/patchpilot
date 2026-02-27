from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .core import ApplyResult


@dataclass
class ReportPaths:
    report_path: Path


def write_report(result: ApplyResult, out: Path | None = None) -> ReportPaths:
    repo = result.repo
    if out is None:
        out = repo / "PATCH_REPORT.md"

    ts = datetime.now().astimezone().isoformat(timespec="seconds")

    lines: list[str] = []
    lines.append("# PatchPilot Report")
    lines.append("")
    lines.append(f"Generated: {ts}")
    lines.append(f"Repo: {repo}")
    lines.append("")

    lines.append("## Result")
    lines.append(f"- ok: {'yes' if result.ok else 'no'}")
    lines.append("")

    lines.append("## Touched files (from patch)")
    if result.touched_files:
        for p in result.touched_files:
            lines.append(f"- {p}")
    else:
        lines.append("- (none detected)")
    lines.append("")

    lines.append("## Patch file")
    lines.append(f"- {result.patch_path}")
    lines.append("")

    if not result.ok:
        lines.append("## Failure")
        lines.append("Paste this back to your agent and ask for a corrected unified diff.")
        lines.append("")
        lines.append("### Common fixes")
        lines.append("- Ensure paths are repo-relative (no absolute paths, no `..`).")
        lines.append("- Output a standard unified diff: `diff --git a/... b/...` with context.")
        lines.append("- Avoid partial snippets; include full hunks.")
        lines.append("")

    if result.stdout.strip():
        lines.append("## stdout")
        lines.append("```")
        lines.append(result.stdout.rstrip())
        lines.append("```")
        lines.append("")

    if result.stderr.strip():
        lines.append("## stderr")
        lines.append("```")
        lines.append(result.stderr.rstrip())
        lines.append("```")
        lines.append("")

    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return ReportPaths(report_path=out)
