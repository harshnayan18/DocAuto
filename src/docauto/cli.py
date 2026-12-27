"""Command line interface."""

import argparse
import sys
from pathlib import Path

from docauto import __version__
from docauto.engine.loader import RuleError, load_rules
from docauto.engine.runner import run_rules
from docauto.organiser import organise


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="docauto", description="Organise your files.")
    parser.add_argument("--version", action="version", version=f"docauto {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="sort the files in a folder")
    run.add_argument("folder", type=Path, help="folder to organise")
    run.add_argument("--rules", type=Path, help="YAML rules file (default: sort by file type)")
    run.add_argument("--dry-run", action="store_true", help="show changes, move nothing")
    return parser


def _show(plan, folder: Path, dry_run: bool) -> None:
    root = folder.resolve()
    label = "Would move" if dry_run else "Planned"
    for move in plan:
        target = move.destination.relative_to(root)
        note = f"   [rule: {move.rule}]" if move.rule else ""
        print(f"{label}: {move.source.name}  ->  {target}{note}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command != "run":
        return 0

    unmatched: list[Path] = []
    try:
        if args.rules:
            rules = load_rules(args.rules)
            if not rules:
                print(f"Error: no rules found in {args.rules}", file=sys.stderr)
                return 2
            report = run_rules(args.folder, rules, dry_run=args.dry_run)
            plan, result, unmatched = report.plan, report.result, report.unmatched
        else:
            plan, result = organise(args.folder, dry_run=args.dry_run)
    except (NotADirectoryError, RuleError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    if not plan:
        print("Nothing to organise.")
    else:
        _show(plan, args.folder, args.dry_run)

    if unmatched:
        print(f"\n{len(unmatched)} file(s) matched no rule and were left alone.")

    if args.dry_run:
        if plan:
            print(f"\nDry run: {len(plan)} file(s) would move. Nothing was changed.")
        return 0

    if not plan:
        return 0
    print(f"\nMoved {len(result.moved)} file(s), {len(result.failed)} failed.")
    for move, reason in result.failed:
        print(f"  FAILED {move.source.name}: {reason}", file=sys.stderr)
    return 1 if result.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())