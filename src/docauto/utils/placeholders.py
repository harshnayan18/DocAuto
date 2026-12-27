"""Fill placeholders such as {year} and {date} in rule text."""

import re
from datetime import datetime
from pathlib import Path

ALLOWED = {"date", "year", "month", "day", "original_name", "extension"}
_PATTERN = re.compile(r"\{([^{}]*)\}")


def validate(text: str) -> None:
    """Raise ValueError if text has an unknown placeholder or stray brace."""
    for name in _PATTERN.findall(text):
        if name not in ALLOWED:
            allowed = ", ".join("{" + a + "}" for a in sorted(ALLOWED))
            raise ValueError(f"unknown placeholder {{{name}}} (allowed: {allowed})")
    leftover = _PATTERN.sub("", text)
    if "{" in leftover or "}" in leftover:
        raise ValueError("unbalanced curly brace in " + repr(text))


def fill(text: str, path: Path) -> str:
    """Replace placeholders using the file's name and last-modified date."""
    modified = datetime.fromtimestamp(path.stat().st_mtime)
    values = {
        "date": modified.strftime("%Y-%m-%d"),
        "year": modified.strftime("%Y"),
        "month": modified.strftime("%m"),
        "day": modified.strftime("%d"),
        "original_name": path.stem,
        "extension": path.suffix.lstrip(".").lower(),
    }
    return _PATTERN.sub(lambda m: values[m.group(1)], text)