---
title: 'Bootstrap the kitwise package on Relate 1.2.0'
type: feature
ticket: '1'
created: '2026-11-21'
status: built
baseline_revision: 'a8859aed2c578fc8397c794728fdfbfb6dd3640d'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - '{project-root}/AGENTS.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The repo has no kitwise package, so a developer cannot import Relate 1.2.0 from this project or run RETURN 1 against it. Later epics need that package before they can build the store.

**Approach:** Add the phase 0 skeleton only: pin relate-db==1.2.0, an Apache-2.0 LICENSE, the §3 gitignore, and a kitwise package whose __init__ sets __version__ to 1.0.0. __main__.py exists and does not import cli.py. tests/ has no test modules. The phase 0 gate is the proof.

</frozen-after-approval>

## Implementation Notes

Oneshot: the code is a handful of lines across five files, and the story already names every file and the gate. The Apache-2.0 LICENSE text is boilerplate, not product code.

- Copyright line in LICENSE is "Copyright 2026 merttoprak1", the GitHub owner. The spec names Apache-2.0 and does not name a copyright holder.
- tests/.gitkeep exists so git keeps the empty tests directory. It is not a test module.
- The phase 0 gate was run with .venv/bin/python after pip install -r requirements.txt. The system python had no relate package. The relate CLI is absent, and the gate printed the fallback sentence.
- kitwise/__main__.py is only the future import and a comment. It does not import cli.

Phase 0 gate, run from the repo root with `DO_NOT_TRACK=1` and `.venv/bin/python`:

```
relate-db 1.2.0
[{'ok': 1}]
relate CLI not installed: use python -m kitwise query for later gates
1.0.0
```

## Plan Change Log

## Review Triage Log

- quick review, one finding. Verdict medium. The phase 0 stdout was not in the plan. Patched: the gate was re-run with DO_NOT_TRACK=1 and the stdout is in Implementation Notes.

## Verification

**Commands:**
- `python -c "import sys; assert sys.version_info >= (3, 9), sys.version; import relate; print('relate-db', relate.__version__)"` -- expected: prints `relate-db 1.2.0`
- `python -c "import relate; print(relate.connect(':memory:').execute('RETURN 1 AS ok').fetchall())"` -- expected: prints `[{'ok': 1}]`
- `relate --version || echo "relate CLI not installed: use python -m kitwise query for later gates"` -- expected: a version line, or the fallback sentence when the CLI is absent
- `python -c "import kitwise; print(kitwise.__version__)"` -- expected: prints `1.0.0`
