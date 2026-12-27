#define shape of rule once program has loaded


"""The shape of a rule after it has been loaded and checked."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Rule:
    name: str
    priority: int
    when: dict[str, Any]   # condition name -> checked value
    then: dict[str, Any]   # action name -> checked value
    enabled: bool = True


@dataclass
class RuleRunReport:
    """What one rule-based run planned, did, and skipped."""
    plan: list = field(default_factory=list)       # list[PlannedMove]
    result: Any = None                             # RunResult, or None on dry run
    unmatched: list = field(default_factory=list)  # files no rule matched