from __future__ import annotations


class AsdfFireflyError(Exception):
    """Base class for user-facing CLI failures."""

    exit_code = 1


class AsdfOpenError(AsdfFireflyError):
    exit_code = 3


class AsdfPathNotFoundError(AsdfFireflyError):
    exit_code = 4


class UnsupportedConversionError(AsdfFireflyError):
    exit_code = 5
