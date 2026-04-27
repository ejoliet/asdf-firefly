# Developer Guide

This document captures the implementation assumptions for `asdf-firefly`. Keep it updated when the CLI contract, Roman data model assumptions, dependencies, or Firefly integration strategy changes.

## Confirmed Technical Baseline

The current design is based on these verified APIs and project facts:

- ASDF Python exposes `asdf.open(...)`, context-manager usage, `af.tree`, `af.info()`, `af.search(...)`, and `af.validate()`.
- ASDF Python `asdf.open(...)` accepts local path strings, HTTP URI strings, and Python file-like objects.
- ASDF arrays may be loaded lazily or memory-mapped, so commands must keep the file context open while reading array data.
- `fsspec.open(...)` accepts protocol-prefixed paths such as `s3://...` and returns file-like objects.
- `s3fs` provides seekable binary file-like objects for S3 keys, with block caching and standard `read`, `tell`, and `seek` behavior.
- Astropy `Table.write(...)` supports astronomy table formats including ECSV, FITS tables, VOTable, and Parquet, with optional dependencies for some formats.
- Astropy FITS APIs can write image arrays through `astropy.io.fits.PrimaryHDU`, `ImageHDU`, `HDUList`, and `writeto(...)`.
- Rich provides `Tree` and `Table` renderers suitable for terminal metadata browsing and bounded table previews.
- Firefly is a web-based IPAC astronomy UI framework with FITS/HiPS visualization, table display, plotting, and Python wrapper documentation in the upstream repository.
- Firefly does not need native ASDF support for this CLI. The CLI should export FITS and table products that Firefly already understands.
- The primary user-facing target is Roman Space Telescope WFI ASDF products. Generic ASDF behavior is useful only where it supports Roman inspection and export workflows.

References are listed in `README.md`.

## Architecture

Use a small layered design:

```text
CLI commands
  -> ASDF inspection services
  -> conversion/export services
  -> Firefly launch/open services
  -> terminal rendering services
```

Recommended package layout:

```text
src/asdf_firefly/
  __init__.py
  cli.py
  sources.py
  asdf_nav.py
  discovery.py
  tables.py
  images.py
  firefly.py
  render.py
  config.py
  errors.py
tests/
  data/
  test_asdf_nav.py
  test_discovery.py
  test_tables.py
  test_images.py
  test_cli.py
```

## Local Development

Create an isolated environment and install the package in editable mode:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Run the current test and style checks:

```bash
python -m pytest
ruff check .
ruff format --check .
```

Run the CLI after editable install:

```bash
asdf-firefly --help
asdf-firefly --version
```

Run the CLI without installing, from a checkout:

```bash
PYTHONPATH=src python -m asdf_firefly.cli --help
PYTHONPATH=src python -m asdf_firefly.cli --version
```

If a configured package index cannot provide build or dev dependencies, use an explicit working index for dev tools, then install the local package without dependency resolution:

```bash
python -m pip install asdf astropy numpy platformdirs rich pytest ruff -i https://pypi.org/simple
python -m pip install -e . --no-build-isolation
```

Always install and run with the same Python environment. If `which asdf-firefly` points at conda base while dependencies were installed in `.venv`, the console script can fail before CLI error handling with `ModuleNotFoundError`.

## Dependency Roles

- `asdf`: open ASDF files, validate files, inspect `af.tree`, use `af.search` where it fits user-facing search.
- `asdf-astropy`: load Astropy-aware tagged objects when needed for coordinates, WCS, tables, and units.
- `gwcs`: load and inspect WCS-bearing tagged objects when optional Roman support is installed.
- `roman-datamodels`: support Roman mission-specific tagged objects when optional Roman support is installed.
- Roman ASDF extension packages: optional `roman` extra; missing packages may produce ASDF conversion warnings while metadata inspection continues with raw Python fallback objects.
- `astropy`: normalize tables, write FITS images, preserve WCS metadata where possible, write ECSV/FITS/VOTable/Parquet.
- `numpy`: identify array-like data and inspect shape, dtype, dimensionality, masks, and finite statistics.
- `rich`: render bounded trees and table previews.
- `argparse`: implement the initial CLI scaffold without external CLI framework dependencies.
- `platformdirs`: locate config and cache directories.
- `fsspec`: optional remote source abstraction for URI-style inputs and cache wrappers.
- `s3fs`: optional S3 filesystem implementation for `s3://` ASDF sources.
- `requests` or `httpx`: check Firefly reachability if remote open support needs HTTP probing.

## Core Rules

- Never dump full arrays or large tables to the terminal by default.
- Do not download full remote ASDF objects unless the command explicitly requires the selected data or a seekable stream cannot be provided.
- Keep ASDF files open while accessing memory-mapped arrays.
- Keep both ASDF and remote source contexts open while accessing lazy data from URI sources.
- Treat ASDF metadata as a hierarchical header, not as flat FITS cards.
- Preserve Roman observation metadata and WCS when exporting; report what could not be preserved.
- Use explicit output paths for persistent exports and temporary directories for Firefly handoff.
- Make destructive writes opt-in with `--overwrite`.
- Prefer ECSV for lossless human-readable table export.
- Prefer FITS for image handoff to Firefly.
- Return stable exit codes documented in `README.md`.

## Command Design

Top-level commands:

```text
asdf-firefly info FILE
asdf-firefly tree FILE
asdf-firefly get FILE PATH
asdf-firefly validate FILE
asdf-firefly tables FILE
asdf-firefly table show FILE PATH
asdf-firefly table export FILE PATH OUTPUT
asdf-firefly table open FILE PATH
asdf-firefly images FILE
asdf-firefly image export FILE PATH OUTPUT
asdf-firefly image open FILE PATH
asdf-firefly fits-header FILE
```

`FILE` means an ASDF source, not only a local filesystem path. Supported source forms:

- Local paths.
- HTTP(S) URLs handled by ASDF Python.
- S3 URIs handled through `fsspec` and `s3fs` when the optional remote dependencies are installed.

Command behavior should be deterministic and scriptable. Avoid interactive prompts unless an explicit future `browse` mode is added.

The initial scaffold uses Python's standard-library `argparse` to keep `asdf-firefly --help` verifiable before dependency installation is available. Revisit a higher-level CLI framework only if command complexity justifies the extra dependency.

## Source Access

All commands should open ASDF inputs through a single source resolver before calling `asdf.open(...)`.

Implementation notes:

- Use direct local paths for local files so memory mapping remains available where ASDF supports it.
- Pass HTTP(S) URI strings directly to `asdf.open(...)` unless a later requirement needs explicit HTTP configuration.
- Open `s3://` sources with `fsspec.open(..., mode="rb")` and pass the resulting file-like object plus the original URI to `asdf.open(fd, uri=source_uri)`.
- Prefer seekable, cached remote streams over whole-object temporary downloads.
- If a full local copy is required as a fallback, report that behavior clearly for large files.
- Surface missing optional remote dependencies as actionable errors that mention installing `asdf-firefly[remote]`.
- Credentials should come from the normal S3/AWS provider chain or explicit future config; do not add prompts for credentials.

## ASDF Navigation

Path syntax should be slash-separated:

```text
/meta/instrument/name
/data
/catalog
```

Implementation notes:

- Resolve paths against `af.tree`.
- Support dictionary keys and list indexes.
- Print clear errors for missing paths.
- Summarize values by type: scalar, mapping, sequence, table, array, object.
- Use `af.search(...)` for text search, type search, or future advanced filters when its behavior matches the CLI contract.

## Object Discovery

Discovery should walk the tree and classify nodes:

- Scalar metadata: strings, numbers, booleans, null values.
- Mapping metadata: dictionaries and ASDF objects with mapping-like behavior.
- Table-like objects: `astropy.table.Table`, `QTable`, structured NumPy arrays, and objects convertible to `Table`.
- Image-like arrays: 2D arrays by default; optional support for 3D cubes with `--plane`.
- WCS-bearing objects: objects with recognizable WCS/GWCS metadata or FITS-compatible WCS conversion.

Classification should be conservative. If a node cannot be safely converted, list it as unsupported with a reason instead of guessing.

## Table Export

Table commands should normalize data to an Astropy `Table` or `QTable`.

Supported initial formats:

- `ecsv`: preferred human-readable round-trip format.
- `csv`: broad compatibility, metadata loss expected.
- `fits`: useful for astronomy tooling and Firefly table handoff.
- `votable`: useful for VO-oriented tooling and Firefly table handoff.
- `parquet`: useful for large tables when optional dependencies are installed.

Report optional dependency failures clearly, especially for Parquet.

## Image Export

Image commands should normalize image-like arrays to FITS:

- 2D arrays become a primary HDU or named image extension.
- 3D cubes require `--plane` for initial implementation.
- WCS metadata should be written to the FITS header when it can be represented safely.
- Units, exposure metadata, object name, instrument, and observation metadata should be copied where practical.
- Roman-specific metadata should be copied conservatively into FITS headers only when it has a clear FITS representation.
- Unsupported metadata should be recorded in a warning rather than silently discarded.

## Firefly Integration

Initial implementation should use a handoff model:

1. Export a temporary FITS image or supported table file.
2. Confirm the target file exists and is readable.
3. Launch or open Firefly with a configured URL when possible.
4. Keep temporary files until Firefly has loaded them, or retain them with `--keep-temp`.

Future work may use Firefly's Python wrapper or JavaScript APIs for deeper session control.

Configuration keys:

```toml
[firefly]
url = "http://localhost:8080/firefly"
keep_temp = false

[remote]
anonymous = false
block_size = "default"
```

## Testing Strategy

Use focused test fixtures:

- Minimal ASDF file with scalar metadata.
- Source resolver tests for local path, HTTP URL pass-through, missing `s3fs`, and mocked S3 file-like opening.
- Roman-like ASDF file with nested `/meta` metadata.
- Roman-like ASDF file with a 2D `/data` NumPy array.
- Roman-like ASDF file with an Astropy `/catalog` table.
- Roman-like ASDF file with a structured NumPy array.
- Roman-like ASDF file with WCS metadata if supported.

Test layers:

- Unit tests for path resolution and classification.
- Export tests that read generated products back with Astropy.
- CLI tests against `argparse` entry points and subprocess invocation.
- Firefly tests should mock browser/server opening unless an integration environment is explicitly enabled.

## Documentation Maintenance

When adding or changing commands:

- Update `README.md` command examples.
- Update this developer guide if architecture or dependencies change.
- Update `IMPLEMENTATION_PLAN.md` status and next steps.
- Update `CONTRIBUTING.md` if workflow expectations change.
- Add or update tests in the same pull request.
