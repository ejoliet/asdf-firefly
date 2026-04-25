# Agent Instructions

This repository is documentation-first right now. Keep implementation work aligned with the project docs.

## Required Reading

Before making code or behavior changes, read:

- `README.md`
- `DEVELOPER.md`
- `IMPLEMENTATION_PLAN.md`
- `CONTRIBUTING.md`

## Working Rules

- Update documentation in the same change as implementation behavior.
- Keep the CLI contract consistent with `README.md`.
- Keep architecture and dependency decisions consistent with `DEVELOPER.md`.
- Update `IMPLEMENTATION_PLAN.md` status when completing or changing phases.
- Add tests for behavior changes once the package scaffold exists.
- Do not load large ASDF arrays or tables unless the command explicitly requires it.
- Preserve Firefly integration as an export-and-open handoff until a deeper API integration is documented.

## Verification

When dependencies or external APIs are relevant, verify against current upstream documentation before changing the design:

- ASDF Python and ASDF standard docs.
- Astropy table, FITS, and WCS docs.
- Firefly GitHub repository and Firefly user/API docs.
- Rich docs for terminal rendering behavior.

Record any meaningful new assumptions in `DEVELOPER.md` or `IMPLEMENTATION_PLAN.md`.
