from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .verify import VerifyResult


@dataclass
class VerifyReportPaths:
    report_path: Path


def write_verify_report(result: VerifyResult, out: Path | None = None) -> VerifyReportPaths:
    repo = result.repo
    if out is None:
        out = repo / "VERIFY_REPORT.md"

    ts = datetime.now().astimezone().isoformat(timespec="seconds")

    lines: list[str] = []
    lines.append("# PatchPilot Verify Report")
    lines.append("")
    lines.append(f"Generated: {ts}")
    lines.append(f"Repo: {repo}")
    lines.append("")

    lines.append("## Summary")
    lines.append(f"- ok: {'yes' if result.ok else 'no'}")
    lines.append("")

    lines.append("## Commands")
    if not result.results:
        lines.append("- (no commands executed)")
    else:
        for r in result.results:
            lines.append(f"- `{r.cmd}` → exit {r.returncode} ({r.duration_ms}ms)")
    lines.append("")

    for r in result.results:
        lines.append("---")
        lines.append("")
        lines.append(f"### `{r.cmd}`")
        lines.append("")
        lines.append(f"- exit: {r.returncode}")
        lines.append(f"- durationMs: {r.duration_ms}")
        lines.append("")

        if (r.stdout or "").strip():
            lines.append("#### stdout")
            lines.append("```")
            lines.append((r.stdout or "").rstrip())
            lines.append("```")
            lines.append("")

        if (r.stderr or "").strip():
            lines.append("#### stderr")
            lines.append("```")
            lines.append((r.stderr or "").rstrip())
            lines.append("```")
            lines.append("")

    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return VerifyReportPaths(report_path=out)
