import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

import asdf
import numpy as np

from asdf_firefly import __version__
from asdf_firefly.cli import main


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.asdf_path = Path(self.tempdir.name) / "roman-wfi-product.asdf"
        tree = {
            "meta": {
                "telescope": "Roman",
                "instrument": {"name": "WFI"},
            },
            "data": np.arange(4, dtype=np.float32).reshape(2, 2),
        }
        asdf.AsdfFile(tree).write_to(self.asdf_path)

    def test_help_lists_documented_commands(self) -> None:
        output = StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as raised:
            main(["--help"])

        self.assertEqual(raised.exception.code, 0)
        self.assertIn("info", output.getvalue())
        self.assertIn("tree", output.getvalue())
        self.assertIn("validate", output.getvalue())
        self.assertIn("table", output.getvalue())
        self.assertIn("image", output.getvalue())

    def test_version_option(self) -> None:
        output = StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as raised:
            main(["--version"])

        self.assertEqual(raised.exception.code, 0)
        self.assertIn(__version__, output.getvalue())

    def test_module_version_exists(self) -> None:
        self.assertRegex(__version__, r"^\d+\.\d+\.\d+")

    def test_info_prints_compact_summary(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            code = main(["info", str(self.asdf_path)])

        self.assertEqual(code, 0)
        self.assertIn("ASDF standard:", output.getvalue())
        self.assertIn("Tree keys:", output.getvalue())
        self.assertIn("Arrays: 1", output.getvalue())

    def test_tree_respects_depth_and_arrays_flag(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            code = main(["tree", str(self.asdf_path), "--depth", "1", "--arrays"])

        self.assertEqual(code, 0)
        self.assertIn("meta:", output.getvalue())
        self.assertIn("data:", output.getvalue())

    def test_get_prints_json_for_path(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            code = main(
                [
                    "get",
                    str(self.asdf_path),
                    "/meta/instrument",
                    "--format",
                    "json",
                ]
            )

        self.assertEqual(code, 0)
        self.assertIn('"name": "WFI"', output.getvalue())

    def test_get_missing_path_exits_with_documented_code(self) -> None:
        with self.assertRaises(SystemExit) as raised:
            main(["get", str(self.asdf_path), "/missing"])

        self.assertEqual(raised.exception.code, 4)

    def test_validate_reports_valid_file(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            code = main(["validate", str(self.asdf_path)])

        self.assertEqual(code, 0)
        self.assertIn("Valid ASDF file", output.getvalue())


if __name__ == "__main__":
    unittest.main()
