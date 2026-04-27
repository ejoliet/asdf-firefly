from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from asdf_firefly import __version__
from asdf_firefly.asdf_nav import (
    TreeOptions,
    fits_header_text,
    get_text,
    info_text,
    resolve_path,
    tree_text,
    validate_text,
)
from asdf_firefly.data_products import (
    export_image,
    export_table,
    list_image_objects,
    list_table_objects,
)
from asdf_firefly.errors import AsdfFireflyError
from asdf_firefly.firefly import keep_or_cleanup, load_firefly_config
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
    table_show = table_subparsers.add_parser("show", help="Preview tabular data.")
    table_show.add_argument("file")
    table_show.add_argument("path")
    table_show.set_defaults(handler=_handle_table_show)
    table_export = table_subparsers.add_parser("export", help="Export tabular data.")
    table_export.add_argument("file")
    table_export.add_argument("path")
    table_export.add_argument("output")
    table_export.set_defaults(handler=_handle_table_export)
    table_open = table_subparsers.add_parser("open", help="Open a table in Firefly.")
    table_open.add_argument("file")
    table_open.add_argument("path")
    table_open.add_argument("output")
    table_open.set_defaults(handler=_handle_table_open)

    image = subparsers.add_parser("image", help="Export and open image arrays.")
    image_subparsers = image.add_subparsers(dest="image_command", metavar="COMMAND")
    image_export = image_subparsers.add_parser("export", help="Export image to FITS.")
    image_export.add_argument("file")
    image_export.add_argument("path")
    image_export.add_argument("output")
    image_export.add_argument("--plane", type=int)
    image_export.set_defaults(handler=_handle_image_export)
    image_open = image_subparsers.add_parser("open", help="Open an image in Firefly.")
    image_open.add_argument("file")
    image_open.add_argument("path")
    image_open.add_argument("output")
    image_open.add_argument("--plane", type=int)
    image_open.set_defaults(handler=_handle_image_open)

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
    handlers = {
        "tables": _handle_tables,
        "images": _handle_images,
        "fits-header": _handle_fits_header,
    }
    command.set_defaults(handler=handlers[name])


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


def _handle_tables(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file) as af:
        for item in list_table_objects(af.tree):
            print(f"{item.path}: {item.description}")
    return 0


def _handle_images(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file) as af:
        for item in list_image_objects(af.tree):
            print(f"{item.path}: {item.description}")
    return 0


def _handle_fits_header(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file) as af:
        print(fits_header_text(af))
    return 0


def _handle_table_show(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file) as af:
        print(get_text(af, args.path, "text"))
    return 0


def _handle_table_export(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file) as af:
        path = export_table(resolve_path(af.tree, args.path), Path(args.output))
        print(path)
    return 0


def _handle_table_open(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file) as af:
        path = export_table(resolve_path(af.tree, args.path), Path(args.output))
        config = load_firefly_config()
        keep_or_cleanup(path, keep=config.keep_temp)
        print(f"{config.url}?file={path}")
    return 0


def _handle_image_export(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file) as af:
        path = export_image(
            resolve_path(af.tree, args.path),
            Path(args.output),
            plane=args.plane,
        )
        print(path)
    return 0


def _handle_image_open(args: argparse.Namespace) -> int:
    with open_asdf_source(args.file) as af:
        path = export_image(
            resolve_path(af.tree, args.path),
            Path(args.output),
            plane=args.plane,
        )
        config = load_firefly_config()
        keep_or_cleanup(path, keep=config.keep_temp)
        print(f"{config.url}?file={path}")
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
