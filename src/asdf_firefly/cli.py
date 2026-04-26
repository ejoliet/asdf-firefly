from __future__ import annotations

import argparse
from collections.abc import Sequence

from asdf_firefly import __version__
from asdf_firefly.asdf_nav import (
    TreeOptions,
    get_text,
    info_text,
    tree_text,
    validate_text,
)
from asdf_firefly.errors import AsdfFireflyError
from asdf_firefly.sources import open_asdf_source


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="asdf-firefly",
        description="Inspect Roman WFI ASDF files and hand products to Firefly.",
    )
    parser.add_argument("--version", action="version", version=__version__)

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    _add_info_command(subparsers)
    _add_tree_command(subparsers)
    _add_get_command(subparsers)
    _add_validate_command(subparsers)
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


def _add_info_command(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    command = subparsers.add_parser("info", help="Print a compact ASDF summary.")
    command.add_argument("file")
    command.set_defaults(handler=_handle_info)


def _add_tree_command(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    command = subparsers.add_parser("tree", help="Display the ASDF metadata tree.")
    command.add_argument("file")
    command.add_argument("--depth", type=int)
    command.add_argument("--arrays", action="store_true")
    command.add_argument("--types", action="store_true")
    command.add_argument("--find")
    command.set_defaults(handler=_handle_tree)


def _add_get_command(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    command = subparsers.add_parser("get", help="Print a value at an ASDF tree path.")
    command.add_argument("file")
    command.add_argument("path")
    command.add_argument("--format", choices=["text", "json", "yaml"], default="text")
    command.set_defaults(handler=_handle_get)


def _add_validate_command(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    command = subparsers.add_parser("validate", help="Validate an ASDF file.")
    command.add_argument("file")
    command.add_argument("--strict", action="store_true")
    command.add_argument("--format", choices=["text", "json"], default="text")
    command.set_defaults(handler=_handle_validate)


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


def _handle_info(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file) as af:
        print(info_text(af, args.file))
    return 0


def _handle_tree(args: argparse.Namespace) -> int:
    options = TreeOptions(
        depth=args.depth,
        show_arrays=args.arrays,
        show_types=args.types,
        find=args.find,
    )
    with open_asdf_source(args.file) as af:
        print(tree_text(af, options))
    return 0


def _handle_get(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file) as af:
        print(get_text(af, args.path, args.format))
    return 0


def _handle_validate(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file, strict_extension_check=args.strict) as af:
        print(validate_text(af, args.format))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0
    try:
        return handler(args)
    except AsdfFireflyError as exc:
        parser.exit(exc.exit_code, f"asdf-firefly: {exc}\n")
    except Exception as exc:
        parser.exit(3, f"asdf-firefly: Could not open or validate ASDF source: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
