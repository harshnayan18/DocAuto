"""Turn rules into a list of planned moves. Changes nothing on disk."""

import re
from pathlib import Path

from docauto.engine.loader import RuleError
from docauto.engine.matcher import find_rule
from docauto.engine.models import Rule
from docauto.organiser import PlannedMove, should_ignore
from docauto.safety import clean_name, clean_segment, is_inside, unique_path
from docauto.utils.placeholders import fill


def _is_numbered_variant(entry: Path, desired: Path) -> bool:
    """True for report_2.pdf when the rule wants report.pdf in the same folder."""
    pattern = rf"{re.escape(desired.stem)}_\d+{re.escape(desired.suffix)}"
    return entry.parent == desired.parent and re.fullmatch(pattern, entry.name) is not None

def plan_with_rules(folder: Path, rules: list[Rule]) -> tuple[list[PlannedMove], list[Path]]:
    """Return (planned moves, files that matched no rule)."""
    folder = Path(folder).resolve()
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")

    reserved: set[Path] = set()
    plan: list[PlannedMove] = []
    unmatched: list[Path] = []

    for entry in sorted(folder.iterdir()):
        if not entry.is_file() or entry.is_symlink() or should_ignore(entry):
            continue
        rule = find_rule(rules, entry)
        if rule is None:
            unmatched.append(entry)
            continue

        target_dir = folder
        if "move_to" in rule.then:
            filled = fill(rule.then["move_to"], entry)
            segments = [clean_segment(s) for s in filled.replace("\\", "/").split("/") if s]
            target_dir = folder.joinpath(*segments)

        name = entry.name
        if "rename" in rule.then:
            name = fill(rule.then["rename"], entry) + entry.suffix   # keep the extension

        desired = target_dir / clean_name(name)
        if not is_inside(desired, folder):
            raise RuleError(f"rule '{rule.name}' would move '{entry.name}' outside the folder")
        if desired == entry or _is_numbered_variant(entry, desired):
            continue   # already where the rule wants it

        destination = unique_path(desired, reserved)
        reserved.add(destination)
        category = str(target_dir.relative_to(folder)) if target_dir != folder else "."
        plan.append(PlannedMove(entry, destination, category, rule.name))
    return plan, unmatched