# rate-extraction-skill — Development Workspace

This directory is the **development workspace** for the rate extraction skill.
It contains evals, iteration benchmarks, reference drafts, and experiment logs.

## Where to make changes

| Purpose | Directory |
|---------|-----------|
| **Edit extraction logic (runtime)** | `backend/src/skills/` |
| **Edit reference format docs (runtime)** | `backend/src/skills/references/` |
| **Run evals / benchmark iterations** | `rate-extraction-skill/workspace/` |
| **View reference source material** | `rate-extraction-skill/references/` |

The files in `rate-extraction-skill/references/` are source material used to
build and iterate on the runtime skill docs. The approved, agent-readable
versions live in `backend/src/skills/references/`.

## How to update the runtime skill

Prefer the skill draft/approve flow via the admin API:
```
POST /skill-drafts               # propose a patch
GET  /skill-drafts               # list pending drafts
POST /skill-drafts/{id}/approve  # actuary approves → applied to backend/src/skills/
```

For urgent fixes during development you can edit `backend/src/skills/SKILL.md`
or `backend/src/skills/references/*.md` directly — but these changes bypass the
review queue.

## Evals

Benchmark results for each iteration are stored in `workspace/`. Run evals via:
```bash
make eval   # from project root (if configured)
```
