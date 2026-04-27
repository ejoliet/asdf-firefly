# Agent Instructions

This repository is documentation-first. Keep implementation work aligned with the project docs.

## Codebase Map

### Entry Points

- **`src/asdf_firefly/cli.py`**: Main CLI entry point using `argparse`. Command handlers (`_handle_*`) are defined here. Entry point is `asdf-firefly.cli:main`.
- **`pyproject.toml`**: Package metadata, console script setup, dependencies, and optional extras (`dev`, `parquet`, `remote`, `roman`).

### Package Layout

```
src/asdf_firefly/
├── __init__.py              # Package metadata (__version__)
├── cli.py                   # argparse CLI scaffold and command handlers
├── sources.py               # ASDF source resolver (local, HTTP, S3)
├── asdf_nav.py              # ASDF tree navigation and formatting (info, tree, get, validate)
├── errors.py                # Project-specific exceptions with exit codes
├── (planned) discovery.py    # Object classification (tables, images, WCS)
├── (planned) tables.py       # Table export and operations
├── (planned) images.py       # Image export and FITS conversion
├── (planned) firefly.py      # Firefly URL handling and launch
├── (planned) render.py       # Terminal rendering (Rich-based)
├── (planned) config.py       # Config file loading (~/.config/asdf-firefly/config.toml)
```

### Test Layout

```
tests/
├── __init__.py
├── test_cli.py              # CLI integration tests
├── test_sources.py          # Source resolver tests
├── (planned) data/          # Minimal ASDF fixtures
├── (planned) test_asdf_nav.py
├── (planned) test_discovery.py
├── (planned) test_tables.py
├── (planned) test_images.py
```

### Dependency Structure

- **Core**: `asdf`, `astropy`, `numpy`, `rich`, `platformdirs`
- **Optional Roman**: `asdf-astropy`, `gwcs`, `roman-datamodels` (installed with `[roman]` extra)
- **Optional Remote**: `fsspec`, `s3fs` (installed with `[remote]` extra)
- **Optional Export**: `pyarrow` for Parquet (installed with `[parquet]` extra)
- **Dev**: `pytest`, `ruff`

## Naming Conventions

- **CLI commands**: Flat top-level (`info`, `tree`, `get`, `validate`, `tables`, `images`, `fits-header`) and hierarchical (`table show`, `table export`, `table open`, `image export`, `image open`).
- **ASDF paths**: Slash-separated format (e.g., `/meta/instrument/name`, `/data`, `/catalog`).
- **Error classes**: Suffix `Error`, inherit from `AsdfFireflyError`, define `exit_code` class attribute.
- **Formatting functions**: Suffix `_text` for CLI output (e.g., `info_text`, `tree_text`).
- **Helper functions**: Prefix `_` for private module-level functions.

## Configuration Wiring

- **Config file**: `~/.config/asdf-firefly/config.toml` (using `platformdirs` to locate it).
- **Environment variables**: `ASDF_FIREFLY_URL`, `ASDF_FIREFLY_KEEP_TEMP`, and future `ASDF_FIREFLY_BLOCK_SIZE` and `ASDF_FIREFLY_ANONYMOUS`.
- **Defaults**: Handled in individual command handlers; centralized in `config.py` (planned).

## CLI Contract

All commands that accept `FILE.asdf` support three input forms:
1. Local paths: `roman-wfi-product.asdf`
2. HTTP(S) URLs: `https://archive.example.org/roman-wfi-product.asdf`
3. S3 URIs (with `[remote]` extra): `s3://bucket/key.asdf`

Remote sources are opened through `fsspec` for seekable, cached streams where possible. Metadata-only commands avoid whole-object downloads.

## Exit Codes

Defined in `README.md` and implemented in `errors.py`:

| Code | Exception | Meaning |
|---:|---|---|
| 0 | (success) | Command completed successfully. |
| 1 | `AsdfFireflyError` | General runtime error. |
| 2 | (argparse) | Invalid command-line usage. |
| 3 | `AsdfOpenError` | ASDF file could not be opened or validated. |
| 4 | `AsdfPathNotFoundError` | Requested ASDF path was not found. |
| 5 | `UnsupportedConversionError` | Requested object cannot be converted. |
| 6 | (planned) | Firefly could not be reached or launched. |

## Key Implementation Rules

- **Never dump full arrays or large tables to the terminal by default.** Use `_count_objects` and preview functions.
- **Do not download full remote ASDF objects unless the command explicitly requires the selected data.** Prefer seekable streams.
- **Keep ASDF files and remote file contexts open while reading memory-mapped or lazy data.**
- **Treat ASDF metadata as hierarchical, not flat FITS cards.** Use `/meta/...` paths.
- **Preserve Roman observation metadata and WCS when exporting; report what could not be preserved.**
- **Make destructive writes opt-in with `--overwrite`.** Default behavior never overwrites.
- **Prefer ECSV for lossless table export, FITS for image handoff to Firefly.**
- **Return documented exit codes consistently.**

## Test Discovery

- Tests are in `tests/` and discovered by pytest.
- Minimal ASDF fixtures should be generated or synthesized, not binary checked in.
- Firefly-related tests should be mocked unless integration is explicitly enabled.
- CLI tests should use both direct handler invocation and subprocess for end-to-end checks.

## Local Norms

### Documentation-First Workflow

1. Before any code or behavior change, read the four required docs:
   - `README.md`: user-facing command contract
   - `DEVELOPER.md`: architecture and technical baseline
   - `IMPLEMENTATION_PLAN.md`: project phases and status
   - `CONTRIBUTING.md`: contributor workflow

2. Update documentation in the same change as implementation:
   - User-facing changes → update `README.md`
   - Architecture/dependency changes → update `DEVELOPER.md`
   - Phase completion/roadmap changes → update `IMPLEMENTATION_PLAN.md`
   - Tests → update in same PR

3. Keep CLI contract consistent with `README.md` examples.

### Upstream Verification

When dependencies or external APIs are relevant, verify against current upstream documentation:

- ASDF Python and ASDF standard docs
- Astropy table, FITS, WCS docs
- Firefly GitHub repository and user/API docs
- Rich terminal rendering docs

Record any meaningful new assumptions in `DEVELOPER.md` (Confirmed Technical Baseline section) or `IMPLEMENTATION_PLAN.md` (Open Decisions or Key Risks).

### Phase-Based Development

Phases are defined in `IMPLEMENTATION_PLAN.md`. Current status:

- **Phase 1: Project Scaffold** — ✅ Done
- **Phase 2: ASDF Inspection** — ✅ Done
- **Phase 3: Object Discovery** — Planned
- **Phase 4: Table Commands** — Planned
- **Phase 5: Image Commands** — Planned
- **Phase 6: Firefly Integration** — Planned
- **Phase 7: Packaging and Release** — Planned

When completing or changing a phase, update the status and acceptance criteria in `IMPLEMENTATION_PLAN.md`.

### Roman WFI Focus

- Target use case: Roman Space Telescope WFI ASDF products.
- Generic ASDF behavior is useful only where it supports Roman inspection and export workflows.
- Roman-specific tagged objects (from optional `[roman]` extra) may not be available; preserve raw fallback behavior.

### Optional Dependency Strategy

- **Roman extension packages** (`asdf-astropy`, `gwcs`, `roman-datamodels`) are optional. Missing packages produce ASDF conversion warnings; metadata inspection continues.
- **Remote dependencies** (`fsspec`, `s3fs`) are optional. Missing packages produce actionable error mentioning `pip install "asdf-firefly[remote]"`.
- **Parquet support** (`pyarrow`) is optional. Export format errors are clear.

### Firefly Handoff Model

Until deeper API integration is documented:

1. Export a temporary FITS image or supported table file.
2. Confirm the target file exists and is readable.
3. Launch or open Firefly with a configured URL.
4. Clean up temporary files by default; retain with `--keep-temp`.

## Self-Correction

### If the code map becomes stale:

1. Run a quick `get-github-data` call to list files in `src/asdf_firefly/` and `tests/`.
2. Check `IMPLEMENTATION_PLAN.md` for any completed phases.
3. Update the Package Layout section above to reflect current structure and file purposes.
4. Note what changed in a commit or comment for continuity.

### If a user gives a correction about how work should be done in this repo:

1. If it's a procedural or style correction (e.g., how to handle errors, naming, testing), add it to **Local Norms**.
2. If it's a technical or architectural decision (e.g., dependency choice, performance assumption), add it to `DEVELOPER.md` (Confirmed Technical Baseline or Open Decisions).
3. If it affects the roadmap or phase status, update `IMPLEMENTATION_PLAN.md`.
4. If it affects user-facing behavior, update `README.md`.
5. Always commit or include the correction in the same PR so future sessions inherit it.

### Common corrections to track:

- Dependency upgrade or downgrade reasons
- WCS/FITS header preservation strategies
- Firefly URL configuration discovery mechanisms
- S3/HTTP authentication patterns
- Test fixture generation approaches

## Verification Checklist for Agents

Before pushing code:

- [ ] Required reading docs are current (`README.md`, `DEVELOPER.md`, `IMPLEMENTATION_PLAN.md`, `CONTRIBUTING.md`).
- [ ] CLI contract matches `README.md` examples.
- [ ] Large ASDF data is not loaded unnecessarily; previews are bounded.
- [ ] Remote ASDF data avoids whole-object downloads where seekable access is available.
- [ ] File contexts (ASDF and remote sources) are kept open while lazy data is accessed.
- [ ] Exit codes match `README.md` and are defined in `errors.py`.
- [ ] Temporary files are cleaned up unless `--keep-temp` is used.
- [ ] Tests are added or updated to cover new behavior.
- [ ] Relevant docs are updated in the same change.

## References

- [ASDF documentation](https://www.asdf-format.org/en/latest/overview.html)
- [ASDF Python API](https://asdf.readthedocs.io/)
- [fsspec documentation](https://filesystem-spec.readthedocs.io/)
- [Firefly GitHub repository](https://github.com/Caltech-IPAC/firefly)
- [Rich library docs](https://rich.readthedocs.io/)
- [Astropy documentation](https://www.astropy.org/)
