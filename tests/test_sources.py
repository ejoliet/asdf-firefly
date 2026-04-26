import builtins
import unittest
from contextlib import nullcontext
from unittest.mock import MagicMock, patch

from asdf_firefly.errors import AsdfOpenError
from asdf_firefly.sources import open_asdf_source


class SourceTests(unittest.TestCase):
    def test_http_source_is_passed_to_asdf_open(self) -> None:
        fake_af = object()
        with patch(
            "asdf_firefly.sources.asdf.open",
            return_value=nullcontext(fake_af),
        ) as asdf_open:
            with open_asdf_source("https://archive.example.org/file.asdf") as af:
                self.assertIs(af, fake_af)

        asdf_open.assert_called_once_with(
            "https://archive.example.org/file.asdf",
            strict_extension_check=False,
        )

    def test_s3_source_preserves_uri_when_opening_asdf(self) -> None:
        fake_file = object()
        fake_af = object()
        fsspec_open = MagicMock(return_value=nullcontext(fake_file))

        def fake_import(name, *args, **kwargs):
            if name == "fsspec":
                module = MagicMock()
                module.open = fsspec_open
                return module
            return original_import(name, *args, **kwargs)

        original_import = builtins.__import__
        with (
            patch("builtins.__import__", side_effect=fake_import),
            patch(
                "asdf_firefly.sources.asdf.open",
                return_value=nullcontext(fake_af),
            ) as asdf_open,
        ):
            with open_asdf_source("s3://bucket/file.asdf") as af:
                self.assertIs(af, fake_af)

        fsspec_open.assert_called_once_with("s3://bucket/file.asdf", mode="rb")
        asdf_open.assert_called_once_with(
            fake_file,
            uri="s3://bucket/file.asdf",
            strict_extension_check=False,
        )

    def test_s3_source_without_remote_dependency_has_install_hint(self) -> None:
        def fake_import(name, *args, **kwargs):
            if name == "fsspec":
                raise ImportError("missing fsspec")
            return original_import(name, *args, **kwargs)

        original_import = builtins.__import__
        with patch("builtins.__import__", side_effect=fake_import):
            with self.assertRaises(AsdfOpenError) as raised:
                with open_asdf_source("s3://bucket/file.asdf"):
                    pass

        self.assertIn("asdf-firefly[remote]", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
