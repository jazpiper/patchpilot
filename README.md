# PatchPilot

PatchPilot is a **safe patch applier & validator** for AI agent output.

Paste whatever your agent produced (unified diff, markdown fenced blocks, mixed text) and get:

- a cleaned patch
- path validation (no repo escape)
- `git apply --check` preflight
- optional apply
- paste-ready reports (`PATCH_REPORT.md`, `VERIFY_REPORT.md`)

## Install (recommended)

This repo ships with a tiny wrapper that creates a local venv and installs PatchPilot into it.

```bash
cd /home/ubuntu/project/patchpilot
./bin/patchpilot --help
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

### Apply + Verify (chained)

```bash
cat agent-output.txt | ./bin/patchpilot apply --yes --verify --verify-auto
# or
cat agent-output.txt | ./bin/patchpilot apply --yes --verify \
  --verify-cmd 'pnpm -s lint' \
  --verify-cmd 'pnpm -s test'
```

### Verify only

```bash
./bin/patchpilot verify --repo /home/ubuntu/project/my-repo \
  --cmd 'pnpm -s lint' \
  --cmd 'pnpm -s test'

./bin/patchpilot verify --repo /home/ubuntu/project/my-repo --auto
```

## Safety defaults

- refuses absolute paths / `..` / anything escaping the repo
- refuses patches that touch outside the repo (no `--unsafe-paths`)
- apply is dry-run unless `--yes`
- verify output is truncated (default: 20k chars per stream)

## Notes

This is an MVP. Next: richer patch format support.
