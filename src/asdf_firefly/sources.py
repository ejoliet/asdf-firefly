from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from urllib.parse import urlparse

import asdf

from asdf_firefly.errors import AsdfOpenError


def is_http_uri(source: str) -> bool:
    return urlparse(source).scheme in {"http", "https"}


def is_s3_uri(source: str) -> bool:
    return urlparse(source).scheme == "s3"


@contextmanager
def open_asdf_source(
    source: str,
    *,
    strict_extension_check: bool = False,
) -> Iterator[asdf.AsdfFile]:
    if is_s3_uri(source):
        with _open_s3_asdf(
            source,
            strict_extension_check=strict_extension_check,
        ) as af:
            yield af
        return

    if is_http_uri(source):
        with asdf.open(
            source,
            strict_extension_check=strict_extension_check,
        ) as af:
            yield af
        return

    with asdf.open(source, strict_extension_check=strict_extension_check) as af:
        yield af


@contextmanager
def _open_s3_asdf(
    source: str,
    *,
    strict_extension_check: bool,
) -> Iterator[asdf.AsdfFile]:
    try:
        import fsspec
    except ImportError as exc:
        raise AsdfOpenError(
            "S3 ASDF sources require optional remote dependencies. "
            'Install them with: pip install "asdf-firefly[remote]"'
        ) from exc

    with fsspec.open(source, mode="rb") as fileobj:
        with asdf.open(
            fileobj,
            uri=source,
            strict_extension_check=strict_extension_check,
        ) as af:
            yield af
