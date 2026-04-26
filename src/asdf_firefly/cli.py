from __future__ import annotations

import argparse
from collections.abc import Sequence

from asdf_firefly import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="asdf-firefly",
        description="Inspect Roman WFI ASDF files and hand products to Firefly.",
    )
    parser.add_argument("--version", action="version", version=__version__)

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    _add_file_command(subparsers, "info", "Print a compact ASDF summary.")
    _add_file_command(subparsers, "tree", "Display the ASDF metadata tree.")
    _add_file_path_command(subparsers, "get", "Print a value at an ASDF tree path.")
    _add_file_command(subparsers, "validate", "Validate an ASDF file.")
    _add_file_command(subparsers, "tables", "List table-like objects.")
    _add_file_command(subparsers, "images", "List image-like arrays.")
    _add_file_command(subparsers, "fits-header", "Show FITS-style metadata.")

    table = subparsers.add_parser("table", help="Preview, export, and open tables.")
    table_subparsers = table.add_subparsers(dest="table_command", metavar="COMMAND")
    _add_file_path_command(table_subparsers, "show", "Preview tabular data.")
    _add_file_path_output_command(table_subparsers, "export", "Export tabular data.")
    _add_file_path_command(table_subparsers, "open", "Open a table in Firefly.")

    image = subparsers.add_parser("image", help="Export and open image arrays.")
    image_subparsers = image.add_subparsers(dest="image_command", metavar="COMMAND")
    _add_file_path_output_command(image_subparsers, "export", "Export image to FITS.")
    _add_file_path_command(image_subparsers, "open", "Open an image in Firefly.")

    return parser


def _add_file_command(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
    name: str,
    help_text: str,
) -> None:
    command = subparsers.add_parser(name, help=help_text)
    command.add_argument("file")
    command.set_defaults(handler=_not_implemented)


def _add_file_path_command(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
    name: str,
    help_text: str,
) -> None:
    command = subparsers.add_parser(name, help=help_text)
    command.add_argument("file")
    command.add_argument("path")
    command.set_defaults(handler=_not_implemented)


def _add_file_path_output_command(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
    name: str,
    help_text: str,
) -> None:
    command = subparsers.add_parser(name, help=help_text)
    command.add_argument("file")
    command.add_argument("path")
    command.add_argument("output")
    command.set_defaults(handler=_not_implemented)


def _not_implemented(args: argparse.Namespace) -> int:
    command = getattr(args, "command", "command")
    return 1 if command else 2


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0
    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
