from __future__ import annotations

import shlex
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class CmdResult:
    cmd: str
    returncode: int
    duration_ms: int
    stdout: str
    stderr: str


@dataclass
class VerifyResult:
    ok: bool
    repo: Path
    results: list[CmdResult]


def _truncate(s: str, max_chars: int) -> str:
    if len(s) <= max_chars:
        return s
    return s[: max_chars - 200] + "\n...<truncated>...\n" + s[-200:]


def run_verify(
    *,
    repo: Path,
    commands: list[str],
    max_output_chars: int = 20000,
) -> VerifyResult:
    repo = repo.resolve()

    # ensure git repo
    cp = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=str(repo),
        text=True,
        capture_output=True,
        check=False,
    )
    if cp.returncode != 0:
        raise ValueError(f"Not a git repo: {repo}\n{cp.stderr.strip()}")

    repo_root = Path(cp.stdout.strip()).resolve()

    results: list[CmdResult] = []
    ok = True

    for cmd in commands:
        cmd = cmd.strip()
        if not cmd:
            continue

        t0 = time.time()
        # Use bash -lc so users can paste the exact commands they run manually.
        run_cp = subprocess.run(
            ["bash", "-lc", cmd],
            cwd=str(repo_root),
            text=True,
            capture_output=True,
            check=False,
        )
        dt_ms = int((time.time() - t0) * 1000)

        stdout = _truncate(run_cp.stdout or "", max_output_chars)
        stderr = _truncate(run_cp.stderr or "", max_output_chars)

        results.append(
            CmdResult(
                cmd=cmd,
                returncode=run_cp.returncode,
                duration_ms=dt_ms,
                stdout=stdout,
                stderr=stderr,
            )
        )

        if run_cp.returncode != 0:
            ok = False

    return VerifyResult(ok=ok, repo=repo_root, results=results)


def suggest_commands(repo: Path) -> list[str]:
    """Best-effort suggestions. These are not executed unless user passes --auto."""
    repo = repo.resolve()
    cmds: list[str] = []

    if (repo / "package.json").exists():
        # prefer pnpm if lock exists, else npm
        if (repo / "pnpm-lock.yaml").exists():
            cmds += ["pnpm -s lint", "pnpm -s test", "pnpm -s build"]
        elif (repo / "package-lock.json").exists():
            cmds += ["npm run -s lint", "npm test --silent", "npm run -s build"]
        elif (repo / "yarn.lock").exists():
            cmds += ["yarn -s lint", "yarn -s test", "yarn -s build"]
        else:
            cmds += ["npm run -s lint", "npm test --silent", "npm run -s build"]

    if (repo / "pyproject.toml").exists() or (repo / "requirements.txt").exists():
        # Keep python suggestions minimal; env management differs per repo.
        cmds += ["python3 -m pytest -q"]

    if (repo / "Makefile").exists():
        cmds += ["make test"]

    # de-dupe while preserving order
    seen: set[str] = set()
    out: list[str] = []
    for c in cmds:
        if c not in seen:
            out.append(c)
            seen.add(c)
    return out
