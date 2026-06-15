# OFP v0.1.0 Release Checklist

Use this checklist before tagging or publishing `v0.1.0`.

## Release Scope

- [x] Protocol documentation is present in `docs/`
- [x] Canonical schemas are present in `spec/`
- [x] Conformance fixtures are present in `spec/conformance/`
- [x] Python reference implementation is present in `reference/python/`
- [x] Root editable install is supported via `pip install -e ".[dev]"`
- [x] GitHub Actions conformance workflow is present

## Non-Goals for v0.1.0

- [x] No protocol semantic changes during release engineering
- [x] No canonical event renaming
- [x] No conformance fixture changes
- [x] No UOM or Memory Adapter implementation
- [x] No TypeScript implementation
- [x] No new product features

## Local Verification

Run from the repository root:

```bash
pip install -e ".[dev]"
ofp demo
ofp conformance run spec/conformance/
```

Expected conformance result:

```text
PASS  TC-01
PASS  TC-02
PASS  TC-03
PASS  TC-04
PASS  TC-05
PASS  TC-06
PASS  TC-07

7 fixtures  |  71 checks passed  |  0 violations
```

## Repository Hygiene

- [x] `.gitignore` excludes Python caches, virtual environments, build output, egg-info, local env files, and `.DS_Store`
- [x] No `__pycache__/`, `*.pyc`, `*.egg-info/`, `.pytest_cache/`, `dist/`, `build/`, or `.DS_Store` artifacts are present in the release worktree
- [x] Local-only `.claude/` configuration remains ignored and out of release scope

## CI Verification

GitHub Actions workflow:

- [x] Runs on `push`
- [x] Runs on `pull_request`
- [x] Runs on Linux, macOS, and Windows
- [x] Covers Python 3.10 and 3.12
- [x] Installs with `pip install -e ".[dev]"`
- [x] Runs `python -m ofp.conformance run spec/conformance/`

## Release Steps

- [ ] Confirm `CHANGELOG.md` has the intended v0.1.0 notes
- [ ] Confirm repository metadata is ready on GitHub
- [ ] Push branch and verify GitHub Actions passes
- [ ] Tag `v0.1.0`
- [ ] Create GitHub Release from the tag
