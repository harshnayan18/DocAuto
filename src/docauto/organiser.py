

"""Stage 1: sort the files of a folder into category folders."""

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from docauto.categories import categorise
from docauto.safety import clean_name, unique_path

IGNORED_SUFFIXES = {".tmp", ".crdownload", ".part", ".partial"}


@dataclass(frozen=True)
class PlannedMove:
    source: Path
    destination: Path
    category: str
    rule: str = ""


@dataclass
class RunResult:
    moved: list[PlannedMove] = field(default_factory=list)
    failed: list[tuple[PlannedMove, str]] = field(default_factory=list)


def should_ignore(path: Path) -> bool:
    """Skip hidden, temporary and half-downloaded files."""
    name = path.name
    return (
        name.startswith(".")
        or name.startswith("~$")
        or path.suffix.lower() in IGNORED_SUFFIXES
    )


def plan_moves(folder: Path) -> list[PlannedMove]:
    """Work out what would move where. Changes nothing."""
    folder = Path(folder).resolve()
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")

    reserved: set[Path] = set()
    plan: list[PlannedMove] = []
    for entry in sorted(folder.iterdir()):
        if not entry.is_file() or entry.is_symlink() or should_ignore(entry):
            continue
        category = categorise(entry)
        destination = unique_path(folder / category / clean_name(entry.name), reserved)
        reserved.add(destination)
        plan.append(PlannedMove(entry, destination, category))
    return plan


def apply_moves(plan: list[PlannedMove]) -> RunResult:
    """Carry out a plan. One failure never stops the rest."""
    result = RunResult()
    for move in plan:
        try:
            if move.destination.exists():
                raise FileExistsError("destination appeared during the run")
            move.destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(move.source), str(move.destination))
            if not move.destination.exists() or move.source.exists():
                raise OSError("move could not be verified")
            result.moved.append(move)
        except OSError as error:
            result.failed.append((move, str(error)))
    return result


def organise(folder: Path, dry_run: bool = False) -> tuple[list[PlannedMove], RunResult | None]:
    """Plan, then (unless dry_run) apply."""
    plan = plan_moves(folder)
    if dry_run:
        return plan, None
    return plan, apply_moves(plan)