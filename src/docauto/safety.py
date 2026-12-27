#protect files , cleans file names for their validity
#stops overwriting an existing files
#every moves goes through it

"""File safety helpers: clean names and never overwrite."""

import re
from pathlib import Path

_ILLEGAL = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
MAX_NAME_LENGTH = 200


def clean_name(name: str) -> str:
    """Make a file name valid on Windows and Linux."""
    path = Path(name)
    stem, suffix = path.stem, path.suffix
    stem = _ILLEGAL.sub("_", stem).strip(" .") or "file"
    suffix = _ILLEGAL.sub("_", suffix)
    if stem.upper() in _RESERVED:
        stem = f"_{stem}"
    stem = stem[: max(1, MAX_NAME_LENGTH - len(suffix))]
    return stem + suffix


def unique_path(path: Path, reserved: set[Path] | None = None) -> Path:
    """Return a path that does not exist and is not already reserved.

    Adds _2, _3, ... before the extension: report.pdf -> report_2.pdf
    """
    reserved = reserved if reserved is not None else set()
    candidate = path
    counter = 2
    while candidate.exists() or candidate in reserved:
        candidate = path.with_name(f"{path.stem}_{counter}{path.suffix}")
        counter += 1
    return candidate


def clean_segment(name: str) -> str:
    """Clean one folder name. '..' and '.' become '_', so paths cannot escape."""
    return _ILLEGAL.sub("_", name).strip(" .") or "_"


def is_inside(path: Path, folder: Path) -> bool:
    """True if path is the folder itself or somewhere below it."""
    try:
        path.resolve().relative_to(folder.resolve())
        return True
    except ValueError:
        return False