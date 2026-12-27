"""Run a set of rules on a folder: plan first, then (optionally) apply."""

from pathlib import Path

from docauto.engine.models import Rule, RuleRunReport
from docauto.engine.planner import plan_with_rules
from docauto.organiser import apply_moves


def run_rules(folder: Path, rules: list[Rule], dry_run: bool = False) -> RuleRunReport:
    plan, unmatched = plan_with_rules(folder, rules)
    result = None if dry_run else apply_moves(plan)
    return RuleRunReport(plan=plan, result=result, unmatched=unmatched)