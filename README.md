# PatchPilot

PatchPilot is a **safe patch applier & validator** for AI agent output.

Paste whatever your agent produced (unified diff, markdown fenced blocks, mixed text) and get:

- a cleaned patch
- path validation (no repo escape)
- `git apply --check` preflight
- optional apply
- a paste-ready `PATCH_REPORT.md`

## Install (recommended)

This repo ships with a tiny wrapper that creates a local venv and installs PatchPilot into it.

```bash
cd /home/ubuntu/project/patchpilot
./bin/patchpilot --help
```

## Install (dev, explicit venv)

```bash
cd /home/ubuntu/project/patchpilot
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .

patchpilot --help
```

## Usage

### Apply a patch from stdin (dry-run by default)

```bash
cat agent-output.txt | ./bin/patchpilot apply
```

### Actually apply

```bash
cat agent-output.txt | ./bin/patchpilot apply --yes
```

### Input file + custom repo

```bash
./bin/patchpilot apply --in /tmp/agent.txt --repo /home/ubuntu/project/my-repo --yes
```

## Safety defaults

- refuses absolute paths / `..` / anything escaping the repo
- refuses patches that touch outside the repo (no `--unsafe-paths`)
- dry-run unless `--yes`

## Notes

This is an MVP. Future: `patchpilot verify` (format/lint/test runner) and richer patch format support.
