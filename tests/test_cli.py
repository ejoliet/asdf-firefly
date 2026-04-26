import unittest
from contextlib import redirect_stdout
from io import StringIO

from asdf_firefly import __version__
from asdf_firefly.cli import main


class CliTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
