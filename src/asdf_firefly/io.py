from __future__ import annotations

from pathlib import Path
from typing import Any

from astropy.table import Table

from asdf_firefly.data_products import export_image, export_table


def write_table(value: Any, output: str) -> Path:
    path = Path(output)
    return export_table(_to_table(value), path)


def write_image(value: Any, output: str, *, plane: int | None = None) -> Path:
    path = Path(output)
    return export_image(value, path, plane=plane)


def _to_table(value: Any) -> Any:
    if isinstance(value, Table):
        return value
    return value
