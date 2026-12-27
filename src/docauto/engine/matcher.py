"""Pick the rule that applies to a file."""

from pathlib import Path

from docauto.engine.conditions import matches
from docauto.engine.models import Rule


def find_rule(rules: list[Rule], path: Path) -> Rule | None:
    """First enabled rule that matches. Rules must already be in priority order."""
    for rule in rules:
        if rule.enabled and matches(rule, path):
            return rule
    return None