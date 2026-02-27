from __future__ import annotations

import os
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


FENCE_RE = re.compile(
    r"```(?P<lang>[a-zA-Z0-9_-]*)\n(?P<body>.*?)\n```",
    re.DOTALL,
)


@dataclass
class ApplyResult:
    ok: bool
    repo: Path
    patch_path: Path
    touched_files: list[str]
    stdout: str
    stderr: str


def _is_probably_diff(text: str, lang: str) -> bool:
    lang = (lang or "").lower().strip()
    if lang in {"diff", "patch"}:
        return True
    # Heuristics for agent output that forgot the language tag
    s = text.lstrip()
    return (
        "diff --git" in text
        or (s.startswith("--- ") and "\n+++ " in text)
        or "@@" in text
    )


def extract_patch_text(raw: str) -> str:
    """Extract a unified diff from mixed agent output.

    - If there are fenced code blocks, we pick those that look like diffs.
    - Otherwise we treat the full input as the patch.
    """
    blocks: list[str] = []
    for m in FENCE_RE.finditer(raw):
        lang = m.group("lang")
        body = m.group("body")
        if _is_probably_diff(body, lang):
            blocks.append(body.strip("\n"))

    if blocks:
        return "\n\n".join(blocks).strip() + "\n"

    return raw.strip() + "\n"


def iter_patch_paths(patch: str) -> Iterable[str]:
    # diff header: diff --git a/foo b/foo
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            parts = line.split()
            if len(parts) >= 4:
                yield parts[2]
                yield parts[3]
        elif line.startswith("--- ") or line.startswith("+++ "):
            p = line.split(maxsplit=1)[1] if len(line.split(maxsplit=1)) == 2 else ""
            if p:
                yield p


def _normalize_patch_path(p: str) -> str | None:
    p = p.strip()
    if p in {"/dev/null", "dev/null"}:
        return None
    # common prefixes
    if p.startswith("a/") or p.startswith("b/"):
        p = p[2:]
    return p


def validate_patch_paths(patch: str, repo_root: Path) -> list[str]:
    """Return touched files; raise ValueError on unsafe paths."""
    repo_root = repo_root.resolve()
    touched: list[str] = []
    unsafe: list[str] = []

    for raw_p in iter_patch_paths(patch):
        p = _normalize_patch_path(raw_p)
        if not p:
            continue
        if os.path.isabs(p):
            unsafe.append(raw_p)
            continue
        # guard against path traversal
        if p.startswith("../") or "/../" in p or p == "..":
            unsafe.append(raw_p)
            continue

        resolved = (repo_root / p).resolve()
        try:
            resolved.relative_to(repo_root)
        except Exception:
            unsafe.append(raw_p)
            continue

        if p not in touched:
            touched.append(p)

    if unsafe:
        raise ValueError(
            "Unsafe paths detected in patch: " + ", ".join(sorted(set(unsafe)))
        )

    return touched


def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        text=True,
        capture_output=True,
        check=False,
    )


def apply_patch(
    *,
    repo: Path,
    patch_text: str,
    yes: bool,
    allow_fuzz: bool,
) -> ApplyResult:
    repo = repo.resolve()

    # Ensure repo
    cp = _run(["git", "rev-parse", "--show-toplevel"], cwd=repo)
    if cp.returncode != 0:
        raise ValueError(f"Not a git repo: {repo}\n{cp.stderr.strip()}")
    repo_root = Path(cp.stdout.strip()).resolve()

    touched_files = validate_patch_paths(patch_text, repo_root)

    with tempfile.NamedTemporaryFile(
        mode="w",
        prefix="patchpilot-",
        suffix=".patch",
        delete=False,
    ) as f:
        f.write(patch_text)
        patch_path = Path(f.name)

    base_args = ["git", "apply", "-3"]
    if allow_fuzz:
        base_args += ["--unidiff-zero", "-C0", "--ignore-space-change"]

    # Preflight
    check_cp = _run(base_args + ["--check", str(patch_path)], cwd=repo_root)
    if check_cp.returncode != 0:
        return ApplyResult(
            ok=False,
            repo=repo_root,
            patch_path=patch_path,
            touched_files=touched_files,
            stdout=check_cp.stdout,
            stderr=check_cp.stderr,
        )

    if not yes:
        return ApplyResult(
            ok=True,
            repo=repo_root,
            patch_path=patch_path,
            touched_files=touched_files,
            stdout=check_cp.stdout,
            stderr="(dry-run) patch applies cleanly; re-run with --yes to apply\n",
        )

    apply_cp = _run(base_args + [str(patch_path)], cwd=repo_root)
    return ApplyResult(
        ok=apply_cp.returncode == 0,
        repo=repo_root,
        patch_path=patch_path,
        touched_files=touched_files,
        stdout=apply_cp.stdout,
        stderr=apply_cp.stderr,
    )
