"""Every condition a rule can use in its 'when' section.

Each condition has two parts:
  parse(raw)         check the YAML value and convert it (raises ValueError)
  check(value, path) decide whether a file satisfies it
"""

import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from docauto.engine.models import Rule

_DAY = 86400


@dataclass(frozen=True)
class ConditionSpec:
    parse: Callable[[Any], Any]
    check: Callable[[Any, Path], bool]

def _text_list(raw: Any) -> list[str]:
    items = [raw] if isinstance(raw, str) else raw
    if not isinstance(items, list) or not items or not all(isinstance(i, str) and i for i in items):
        raise ValueError("must be text or a non-empty list of text")
    return items


def _extensions(raw: Any) -> list[str]:
    return [i.lower() if i.startswith(".") else "." + i.lower() for i in _text_list(raw)]


def _lower_list(raw: Any) -> list[str]:
    return [i.lower() for i in _text_list(raw)]


def _regex(raw: Any) -> re.Pattern:
    if not isinstance(raw, str) or not raw:
        raise ValueError("must be a regular expression in quotes")
    try:
        return re.compile(raw, re.IGNORECASE)
    except re.error as error:
        raise ValueError(f"bad regular expression: {error}")


def _number(raw: Any) -> float:
    if isinstance(raw, bool) or not isinstance(raw, (int, float)) or raw < 0:
        raise ValueError("must be a number, zero or more")
    return float(raw)


def _true(raw: Any) -> bool:
    if raw is not True:
        raise ValueError("must be true")
    return True


def _age_days(path: Path) -> float:
    return (time.time() - path.stat().st_mtime) / _DAY  

CONDITIONS: dict[str, ConditionSpec] = {
    "extension": ConditionSpec(_extensions, lambda v, p: p.suffix.lower() in v),
    "name_contains": ConditionSpec(_lower_list, lambda v, p: any(t in p.name.lower() for t in v)),
    "name_starts_with": ConditionSpec(_lower_list, lambda v, p: any(p.name.lower().startswith(t) for t in v)),
    "name_ends_with": ConditionSpec(_lower_list, lambda v, p: any(p.name.lower().endswith(t) for t in v)),
    "name_matches": ConditionSpec(_regex, lambda v, p: v.search(p.name) is not None),
    "size_larger_than_mb": ConditionSpec(_number, lambda v, p: p.stat().st_size > v * 1024 * 1024),
    "size_smaller_than_mb": ConditionSpec(_number, lambda v, p: p.stat().st_size < v * 1024 * 1024),
    "older_than_days": ConditionSpec(_number, lambda v, p: _age_days(p) > v),
    "newer_than_days": ConditionSpec(_number, lambda v, p: _age_days(p) < v),
    "any_file": ConditionSpec(_true, lambda v, p: True),
}


def matches(rule: Rule, path: Path) -> bool:
    """True when the file satisfies ALL of the rule's conditions."""
    return all(CONDITIONS[name].check(value, path) for name, value in rule.when.items())  