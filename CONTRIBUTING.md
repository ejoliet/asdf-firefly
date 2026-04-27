# Contributing

Thanks for improving `asdf-firefly`. The project goal is narrow: make Roman Space Telescope ASDF files easier to inspect from the terminal and easier to hand off to Firefly for image and table visualization.

## Development Setup

```bash
git clone https://github.com/example/asdf-firefly.git
cd asdf-firefly
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

If optional export formats are being worked on, install the matching extras once they exist:

```bash
pip install -e ".[dev,parquet]"
```

If remote source support is being worked on, install the remote extra:

```bash
pip install -e ".[dev,remote]"
```

If Roman tagged-object, WCS, coordinate, or unit behavior is being worked on, install the Roman extra:

```bash
pip install -e ".[dev,roman]"
```

Use `python -m pip` from the same environment that provides `asdf-firefly`. If a configured private index rejects credentials, use PyPI explicitly:

```bash
python -m pip install asdf astropy numpy platformdirs rich pytest ruff -i https://pypi.org/simple
python -m pip install -e ".[dev]" --no-build-isolation
```

## Before You Start

Open or comment on an issue before large changes. Small documentation fixes, test improvements, and narrowly scoped bug fixes can go straight to a pull request.

Good first contribution areas:

- Roman ASDF path navigation edge cases.
- Better table detection.
- FITS export metadata preservation.
- Firefly launch configuration.
- Efficient remote ASDF access for HTTP(S) and S3 sources.
- Test fixtures for Roman-like ASDF structures.
- Documentation examples.

## Coding Standards

- Keep commands scriptable and deterministic.
- Preserve existing command names and flags unless a change is explicitly approved.
- Avoid loading large ASDF arrays unless the command requires data access.
- Avoid downloading full remote ASDF objects unless the command explicitly requires selected data or a documented fallback is necessary.
- Keep ASDF files open while reading memory-mapped array data.
- Keep remote file-like contexts open while ASDF lazy data may still be accessed.
- Summarize large values by default.
- Use typed functions for core logic where practical.
- Put user-facing failures in project-specific exceptions with clear messages.

## Documentation Standards

Documentation is part of the feature. Every command-level change should update:

- `README.md` for user-facing behavior.
- `DEVELOPER.md` for architecture, dependencies, or implementation rules.
- `IMPLEMENTATION_PLAN.md` when the roadmap or status changes.

Examples should use realistic Roman product names, stable Roman-like paths such as `/meta`, `/data`, `/err`, `/dq`, and `/catalog`, and explicit output files.

## Tests

Add tests with behavior changes. Prefer small generated fixtures over large binary test files.

Recommended checks:

```bash
pytest
ruff check .
ruff format --check .
```

If a test requires Firefly, mark it as an integration test and make it opt-in. The default test suite should not require a running Firefly server or browser.

## Pull Request Checklist

- The change is scoped to one feature, bug, or documentation update.
- User-facing command behavior is documented.
- New behavior is covered by tests or has a clear reason it is not.
- Large ASDF data is not loaded unnecessarily.
- Remote ASDF data is not downloaded wholesale for metadata-only commands when seekable access is available.
- Temporary export files are cleaned up unless `--keep-temp` is used.
- Errors use documented exit codes where applicable.
- Relevant docs are updated.

## Reporting Bugs

Include:

- `asdf-firefly --version`
- Python version and operating system.
- ASDF package version.
- Astropy package version.
- Roman extension package versions, such as `roman-datamodels`, `asdf-astropy`, or `gwcs`, if ASDF extension warnings appear.
- Remote dependency versions, such as `fsspec` and `s3fs`, if the input is a URI.
- Firefly URL or deployment mode if relevant.
- The exact command that failed.
- The error output.
- A minimal ASDF file or a description of the ASDF tree path involved.

Do not attach proprietary or embargoed science data to public issues. Provide a synthetic fixture or sanitized metadata tree instead.

## Feature Requests

Feature requests should describe:

- The Roman ASDF structure involved.
- The desired CLI command or flag.
- Whether the output is for terminal use, file export, or Firefly.
- The expected behavior for large arrays or tables.
- Any relevant astronomy standards or mission-specific conventions.

## Release Notes

Changes should be grouped as:

- Added
- Changed
- Fixed
- Deprecated
- Removed

Mention new commands, flags, output formats, exit code changes, and compatibility notes.
