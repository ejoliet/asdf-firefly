from __future__ import annotations

import io
import json
from collections.abc import Iterator, Mapping, Sequence
from contextlib import redirect_stdout
from dataclasses import dataclass
from typing import Any

import asdf
import numpy as np
import yaml
from astropy.table import Table

from asdf_firefly.errors import AsdfPathNotFoundError


@dataclass(frozen=True)
class TreeOptions:
    depth: int | None = None
    show_arrays: bool = False
    show_types: bool = False
    find: str | None = None


def info_text(af: asdf.AsdfFile, source: str) -> str:
    counts = _count_objects(af.tree)
    keys = ", ".join(str(key) for key in _mapping_keys(af.tree)) or "(none)"
    standard = getattr(af, "version_string", None) or getattr(af, "version", "unknown")
    return "\n".join(
        [
            f"File: {source}",
            f"ASDF standard: {standard}",
            f"Tree keys: {keys}",
            f"Arrays: {counts['arrays']}",
            f"Tables: {counts['tables']}",
            f"FITS-like images: {counts['images']}",
        ]
    )


def tree_text(af: asdf.AsdfFile, options: TreeOptions) -> str:
    lines = [_format_node("/", af.tree, options.show_types)]
    find = options.find.lower() if options.find else None

    for path, value, level in _walk_tree(
        af.tree,
        max_depth=options.depth,
        include_arrays=options.show_arrays,
    ):
        type_name = type(value).__name__.lower()
        if find and find not in path.lower() and find not in type_name:
            continue
        indent = "  " * level
        name = path.rsplit("/", 1)[-1] or "/"
        lines.append(f"{indent}{name}: {_format_node(path, value, options.show_types)}")

    return "\n".join(lines)


def get_text(af: asdf.AsdfFile, path: str, output_format: str) -> str:
    value = resolve_path(af.tree, path)
    safe_value = to_builtin(value)
    if output_format == "json":
        return json.dumps(safe_value, indent=2, sort_keys=True)
    if output_format == "yaml":
        return yaml.safe_dump(safe_value, sort_keys=True).rstrip()
    return _format_value(value)


def validate_text(af: asdf.AsdfFile, output_format: str) -> str:
    af.validate()
    if output_format == "json":
        return json.dumps({"valid": True}, indent=2, sort_keys=True)
    return "Valid ASDF file"


def fits_header_text(af: asdf.AsdfFile) -> str:
    headers = []
    for key, value in af.tree.items():
        if key == "meta":
            headers.append("SIMPLE  = T")
            headers.append(f"HISTORY  ASDF key: {key}")
            headers.append(f"COMMENT  Contains {len(value)} metadata entries")
    return "\n".join(headers) if headers else "No FITS-style metadata found"


def asdf_info_render(af: asdf.AsdfFile) -> str:
    output = io.StringIO()
    with redirect_stdout(output):
        af.info(max_rows=24, max_cols=120)
    return output.getvalue().rstrip()


def resolve_path(tree: Any, path: str) -> Any:
    if path in {"", "/"}:
        return tree
    if not path.startswith("/"):
        raise AsdfPathNotFoundError(f"ASDF path must start with '/': {path}")

    node = tree
    current = ""
    for part in path.strip("/").split("/"):
        current = f"{current}/{part}"
        if isinstance(node, Mapping):
            if part not in node:
                raise AsdfPathNotFoundError(f"ASDF path not found: {current}")
            node = node[part]
        elif _is_sequence(node):
            try:
                index = int(part)
            except ValueError as exc:
                raise AsdfPathNotFoundError(
                    f"ASDF path segment is not a list index: {current}"
                ) from exc
            try:
                node = node[index]
            except IndexError as exc:
                raise AsdfPathNotFoundError(f"ASDF path not found: {current}") from exc
        else:
            raise AsdfPathNotFoundError(f"ASDF path not found: {current}")
    return node


def to_builtin(value: Any, *, max_depth: int = 4) -> Any:
    if max_depth < 0:
        return _format_value(value)
    if _is_scalar(value):
        return value.item() if isinstance(value, np.generic) else value
    if _is_table(value):
        table = Table(value)
        return {
            "type": type(value).__name__,
            "rows": len(table),
            "columns": list(table.colnames),
        }
    if _is_array(value):
        return {
            "type": type(value).__name__,
            "shape": list(value.shape),
            "dtype": str(value.dtype),
        }
    if isinstance(value, Mapping):
        return {
            str(key): to_builtin(child, max_depth=max_depth - 1)
            for key, child in value.items()
        }
    if _is_sequence(value):
        return [to_builtin(child, max_depth=max_depth - 1) for child in value[:50]]
    return _format_value(value)


def _walk_tree(
    node: Any,
    *,
    max_depth: int | None,
    include_arrays: bool,
    path: str = "",
    level: int = 1,
) -> Iterator[tuple[str, Any, int]]:
    if max_depth is not None and level > max_depth:
        return

    if isinstance(node, Mapping):
        for key, child in node.items():
            child_path = f"{path}/{key}"
            if _is_array(child) and not include_arrays:
                continue
            yield child_path, child, level
            if _can_descend(child):
                yield from _walk_tree(
                    child,
                    max_depth=max_depth,
                    include_arrays=include_arrays,
                    path=child_path,
                    level=level + 1,
                )
    elif _is_sequence(node):
        for index, child in enumerate(node):
            child_path = f"{path}/{index}"
            if _is_array(child) and not include_arrays:
                continue
            yield child_path, child, level
            if _can_descend(child):
                yield from _walk_tree(
                    child,
                    max_depth=max_depth,
                    include_arrays=include_arrays,
                    path=child_path,
                    level=level + 1,
                )


def _count_objects(node: Any) -> dict[str, int]:
    counts = {"arrays": 0, "tables": 0, "images": 0}
    for _, value, _ in _walk_tree(node, max_depth=None, include_arrays=True):
        if _is_table(value):
            counts["tables"] += 1
        elif _is_array(value):
            counts["arrays"] += 1
            if len(value.shape) == 2:
                counts["images"] += 1
    return counts


def _format_node(path: str, value: Any, show_type: bool) -> str:
    formatted = _format_value(value)
    if show_type:
        formatted = f"{formatted} [{type(value).__name__}]"
    return formatted


def _format_value(value: Any) -> str:
    if _is_table(value):
        table = Table(value)
        return f"table rows={len(table)} columns={len(table.colnames)}"
    if _is_array(value):
        shape = " x ".join(str(part) for part in value.shape) or "scalar"
        return f"array shape={shape} dtype={value.dtype}"
    if isinstance(value, Mapping):
        return f"mapping keys={len(value)}"
    if _is_sequence(value):
        return f"sequence length={len(value)}"
    if _is_scalar(value):
        return repr(value.item() if isinstance(value, np.generic) else value)
    return type(value).__name__


def _can_descend(value: Any) -> bool:
    return (isinstance(value, Mapping) or _is_sequence(value)) and not _is_array(value)


def _mapping_keys(value: Any) -> list[Any]:
    return list(value.keys()) if isinstance(value, Mapping) else []


def _is_table(value: Any) -> bool:
    return isinstance(value, Table)


def _is_array(value: Any) -> bool:
    return (
        not _is_table(value)
        and not isinstance(value, (str, bytes, bytearray))
        and hasattr(value, "shape")
        and hasattr(value, "dtype")
    )


def _is_sequence(value: Any) -> bool:
    return isinstance(value, Sequence) and not isinstance(
        value,
        (str, bytes, bytearray),
    )


def _is_scalar(value: Any) -> bool:
    return value is None or isinstance(value, (str, int, float, bool, np.generic))
