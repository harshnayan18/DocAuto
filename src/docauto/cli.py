#read termianl and the print result

"""Command line interface."""

import argparse
import sys
from pathlib import Path

from docauto import __version__
from docauto.organiser import organise


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="docauto", description="Organise your files.")
    parser.add_argument("--version", action="version", version=f"docauto {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="sort the files in a folder")
    run.add_argument("folder", type=Path, help="folder to organise")
    run.add_argument("--dry-run", action="store_true", help="show changes, move nothing")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "run":
        try:
            plan, result = organise(args.folder, dry_run=args.dry_run)
        except NotADirectoryError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 2

        if not plan:
            print("Nothing to organise.")
            return 0

        label = "Would move" if args.dry_run else "Planned"
        for move in plan:
            print(f"{label}: {move.source.name}  ->  {move.category}/{move.destination.name}")

        if args.dry_run:
            print(f"\nDry run: {len(plan)} file(s) would move. Nothing was changed.")
            return 0

        print(f"\nMoved {len(result.moved)} file(s), {len(result.failed)} failed.")
        for move, reason in result.failed:
            print(f"  FAILED {move.source.name}: {reason}", file=sys.stderr)
        return 1 if result.failed else 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())