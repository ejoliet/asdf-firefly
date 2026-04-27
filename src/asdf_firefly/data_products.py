from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from astropy.io import fits
from astropy.table import Table

from asdf_firefly.errors import UnsupportedConversionError


@dataclass(frozen=True)
class DiscoveredObject:
    path: str
    kind: str
    description: str


def discover_objects(tree: Any) -> list[DiscoveredObject]:
    objects: list[DiscoveredObject] = []
    _discover(tree, path="", objects=objects)
    return objects


def list_table_objects(tree: Any) -> list[DiscoveredObject]:
    return [obj for obj in discover_objects(tree) if obj.kind == "table"]


def list_image_objects(tree: Any) -> list[DiscoveredObject]:
    return [obj for obj in discover_objects(tree) if obj.kind == "image"]


def export_table(value: Any, output: Path) -> Path:
    table = _coerce_table(value)
    table.write(output, overwrite=True)
    return output


def export_image(value: Any, output: Path, *, plane: int | None = None) -> Path:
    data = _coerce_image(value, plane=plane)
    fits.PrimaryHDU(data=data).writeto(output, overwrite=True)
    return output


def _discover(node: Any, *, path: str, objects: list[DiscoveredObject]) -> None:
    if isinstance(node, Table):
        objects.append(DiscoveredObject(path or "/", "table", _table_description(node)))
        return
    if _is_array_like(node):
        if node.ndim == 2:
            objects.append(
                DiscoveredObject(path or "/", "image", _image_description(node))
            )
        elif _is_table_like(node):
            objects.append(
                DiscoveredObject(path or "/", "table", _table_description(node))
            )
        return

    if isinstance(node, dict):
        for key, child in node.items():
            _discover(child, path=f"{path}/{key}", objects=objects)
        return

    if isinstance(node, (list, tuple)):
        for index, child in enumerate(node):
            _discover(child, path=f"{path}/{index}", objects=objects)


def _is_table_like(value: Any) -> bool:
    return _is_array_like(value) and value.dtype.names is not None


def _is_array_like(value: Any) -> bool:
    return hasattr(value, "shape") and hasattr(value, "dtype") and not isinstance(
        value, (str, bytes, bytearray)
    )


def _table_description(value: Any) -> str:
    table = _coerce_table(value)
    return f"rows={len(table)} columns={len(table.colnames)}"


def _image_description(value: Any) -> str:
    return f"shape={' x '.join(str(part) for part in value.shape)} dtype={value.dtype}"


def _coerce_table(value: Any) -> Table:
    if isinstance(value, Table):
        return value
    if _is_table_like(value):
        return Table(np.asarray(value))
    raise UnsupportedConversionError(
        f"Value at path is not table-like: {type(value).__name__}"
    )


def _coerce_image(value: Any, *, plane: int | None) -> np.ndarray:
    if not _is_array_like(value):
        raise UnsupportedConversionError(
            f"Value at path is not image-like: {type(value).__name__}"
        )
    value = np.asarray(value)
    if value.ndim == 2:
        return value
    if value.ndim == 3:
        if plane is None:
            return value[0]
        return value[plane]
    raise UnsupportedConversionError(f"Unsupported image dimensions: {value.ndim}")
