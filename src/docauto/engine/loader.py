#job is to turn each mistake into a clear message that names the rules and say what is wrong

"""Read a YAML rules file and check it carefully before anything runs."""

from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

import yaml

from docauto.engine.conditions import CONDITIONS
from docauto.engine.models import Rule
from docauto.utils import placeholders

ALLOWED_KEYS = {"name", "priority", "enabled", "when", "then"}
ACTIONS = {"move_to", "rename"}


class RuleError(ValueError):
    """A problem in the rules file, worded for the person who wrote it."""


def _text(value: Any, label: str) -> str:
    if isinstance(value, bool):
        raise ValueError(f"{label} was read as true/false; put it in quotes, e.g. \"off\"")
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be non-empty text")
    return value

def _parse_when(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict) or not raw:
        raise ValueError("'when' needs at least one condition")
    parsed = {}
    for key, value in raw.items():
        if key not in CONDITIONS:
            raise ValueError(f"unknown condition '{key}' (known: {', '.join(sorted(CONDITIONS))})")
        try:
            parsed[key] = CONDITIONS[key].parse(value)
        except ValueError as error:
            raise ValueError(f"condition '{key}' {error}")
    return parsed


def _parse_then(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict) or not raw:
        raise ValueError("'then' needs at least one action")
    parsed = {}
    for key, value in raw.items():
        if key not in ACTIONS:
            raise ValueError(f"unknown action '{key}' (known: {', '.join(sorted(ACTIONS))})")
        text = _text(value, f"action '{key}'")
        try:
            placeholders.validate(text)
        except ValueError as error:
            raise ValueError(f"action '{key}': {error}")
        if key == "move_to" and (PurePosixPath(text).is_absolute() or PureWindowsPath(text).anchor):
            raise ValueError("action 'move_to' must be a folder inside the watched folder, not an absolute path")
        parsed[key] = text
    if "rename" in parsed and "move_to" not in parsed and "{original_name}" in parsed["rename"]:
        raise ValueError(
            "renaming in place with {original_name} would rename the file again on every run; "
            "add 'move_to' so the file leaves the watched folder"
        )
    return parsed

def parse_rule(item: Any, position: int) -> Rule:
    label = f"rule #{position}"
    try:
        if not isinstance(item, dict):
            raise ValueError("each rule must be a block of name/priority/when/then")
        name = _text(item.get("name"), "'name'")
        label = f"rule '{name}'"
        unknown = set(item) - ALLOWED_KEYS
        if unknown:
            raise ValueError(f"unknown field(s): {', '.join(sorted(map(str, unknown)))}")
        priority = item.get("priority")
        if isinstance(priority, bool) or not isinstance(priority, int):
            raise ValueError("'priority' is required and must be a whole number")
        enabled = item.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError("'enabled' must be true or false")
        return Rule(name, priority, _parse_when(item.get("when")), _parse_then(item.get("then")), enabled)
    except ValueError as error:
        raise RuleError(f"{label}: {error}") from None


def parse_rules(text: str) -> list[Rule]:
    try:
        data = yaml.safe_load(text)   # safe_load: the file is data, never code
    except yaml.YAMLError as error:
        raise RuleError(f"could not read the YAML: {error}") from None
    if data is None:
        return []
    if not isinstance(data, list):
        raise RuleError("the rules file must be a list; start each rule with '- name:'")

    rules, seen = [], set()
    for position, item in enumerate(data, start=1):
        rule = parse_rule(item, position)
        if rule.name in seen:
            raise RuleError(f"rule '{rule.name}': name is used twice")
        seen.add(rule.name)
        rules.append(rule)
    return sorted(rules, key=lambda r: -r.priority)   # stable: ties keep file order


def load_rules(path: Path) -> list[Rule]:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise RuleError(f"cannot open {path}: {error.strerror}") from None
    return parse_rules(text)