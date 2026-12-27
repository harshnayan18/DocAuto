#safety net for stage 2

import os
import time
from pathlib import Path

import pytest

from docauto.cli import main
from docauto.engine.loader import RuleError, parse_rules
from docauto.engine.runner import run_rules
from docauto.utils.placeholders import fill, validate


def make(folder: Path, name: str, age_days: float = 0, size: int = 0) -> Path:
    path = folder / name
    path.write_bytes(b"x" * size)
    if age_days:
        stamp = time.time() - age_days * 86400
        os.utime(path, (stamp, stamp))
    return path


def rules(yaml_text: str):
    return parse_rules(yaml_text)


INVOICE = """
- name: Invoices
  priority: 10
  when: {extension: .pdf, name_contains: invoice}
  then: {rename: "Invoice_{date}", move_to: "Finance/{year}"}
"""


# ---------- loading and validation ----------

def test_loads_valid_rules_sorted_by_priority():
    loaded = rules("""
- {name: low, priority: 1, when: {any_file: true}, then: {move_to: X}}
- {name: high, priority: 9, when: {any_file: true}, then: {move_to: Y}}
""")
    assert [r.name for r in loaded] == ["high", "low"]


def test_equal_priority_keeps_file_order():
    loaded = rules("""
- {name: first, priority: 5, when: {any_file: true}, then: {move_to: A}}
- {name: second, priority: 5, when: {any_file: true}, then: {move_to: B}}
""")
    assert [r.name for r in loaded] == ["first", "second"]


@pytest.mark.parametrize("text, expected", [
    ("- {priority: 1, when: {any_file: true}, then: {move_to: X}}", "'name'"),
    ("- {name: a, when: {any_file: true}, then: {move_to: X}}", "priority"),
    ("- {name: a, priority: 1, then: {move_to: X}}", "'when'"),
    ("- {name: a, priority: 1, when: {any_file: true}}", "'then'"),
    ("- {name: a, priority: 1, when: {colour: red}, then: {move_to: X}}", "unknown condition 'colour'"),
    ("- {name: a, priority: 1, when: {any_file: true}, then: {explode: X}}", "unknown action 'explode'"),
    ("- {name: a, priority: 1, when: {any_file: true}, then: {move_to: '{yeer}'}}", "unknown placeholder"),
    ("- {name: a, priority: 1, when: {any_file: true}, then: {move_to: '/etc'}}", "absolute"),
    ("- {name: a, priority: 1, when: {any_file: true}, then: {move_to: 'C:/x'}}", "absolute"),
    ("- {name: a, priority: x, when: {any_file: true}, then: {move_to: X}}", "priority"),
    ("- {name: a, priority: 1, when: {name_matches: '('}, then: {move_to: X}}", "regular expression"),
    ("- {name: a, priority: 1, when: {older_than_days: -3}, then: {move_to: X}}", "number"),
    ("- {name: a, priority: 1, extra: 1, when: {any_file: true}, then: {move_to: X}}", "unknown field"),
    ("just text", "must be a list"),
    ("- [1, 2]", "name/priority/when/then"),
    ("- name: [unclosed", "could not read the YAML"),
])
def test_bad_rules_give_clear_errors(text, expected):
    with pytest.raises(RuleError) as info:
        rules(text)
    assert expected in str(info.value)


def test_duplicate_names_rejected():
    with pytest.raises(RuleError, match="used twice"):
        rules("""
- {name: a, priority: 1, when: {any_file: true}, then: {move_to: X}}
- {name: a, priority: 2, when: {any_file: true}, then: {move_to: Y}}
""")


def test_error_names_the_rule():
    with pytest.raises(RuleError, match="rule 'Bad one'"):
        rules("- {name: Bad one, priority: 1, when: {nope: 1}, then: {move_to: X}}")


def test_empty_file_means_no_rules():
    assert rules("") == []


def test_in_place_rename_with_original_name_rejected():
    with pytest.raises(RuleError, match="again on every run"):
        rules("- {name: r, priority: 1, when: {any_file: true}, then: {rename: 'x_{original_name}'}}")


def test_bool_looking_name_gets_a_hint():
    with pytest.raises(RuleError, match="put it in quotes"):
        rules("- {name: off, priority: 1, when: {any_file: true}, then: {move_to: X}}")

# ---------- placeholders ----------

def test_placeholders_validate():
    validate("Invoice_{date}/{year}")
    with pytest.raises(ValueError):
        validate("{nonsense}")
    with pytest.raises(ValueError):
        validate("oops {year")


def test_placeholders_fill(tmp_path):
    f = make(tmp_path, "Report.PDF", age_days=0)
    stamp = time.mktime((2026, 3, 7, 12, 0, 0, 0, 0, -1))
    os.utime(f, (stamp, stamp))
    assert fill("{year}-{month}-{day} {date} {original_name} {extension}", f) == \
        "2026-03-07 2026-03-07 Report pdf"


# ---------- matching ----------

def test_conditions_match_as_expected(tmp_path):
    make(tmp_path, "Big.ZIP", size=3 * 1024 * 1024)
    make(tmp_path, "small.txt", size=10)
    make(tmp_path, "old.exe", age_days=40)
    make(tmp_path, "fresh.exe")
    make(tmp_path, "Screenshot 1.png")
    make(tmp_path, "report_final.pdf")
    r = rules("""
- {name: big, priority: 9, when: {size_larger_than_mb: 2}, then: {move_to: Big}}
- {name: oldexe, priority: 8, when: {extension: exe, older_than_days: 30}, then: {move_to: OldExe}}
- {name: newexe, priority: 7, when: {extension: .EXE, newer_than_days: 30}, then: {move_to: NewExe}}
- {name: shot, priority: 6, when: {name_starts_with: screenshot}, then: {move_to: Shots}}
- {name: final, priority: 5, when: {name_matches: 'final\\.pdf$'}, then: {move_to: Final}}
- {name: tiny, priority: 4, when: {size_smaller_than_mb: 1, name_ends_with: .txt}, then: {move_to: Tiny}}
""")
    report = run_rules(tmp_path, r)
    where = {m.source.name: m.category for m in report.plan}
    assert where == {"Big.ZIP": "Big", "old.exe": "OldExe", "fresh.exe": "NewExe",
                     "Screenshot 1.png": "Shots", "report_final.pdf": "Final", "small.txt": "Tiny"}


def test_highest_priority_wins(tmp_path):
    make(tmp_path, "invoice.pdf")
    r = rules("""
- {name: general, priority: 1, when: {extension: .pdf}, then: {move_to: Docs}}
- {name: specific, priority: 9, when: {extension: .pdf, name_contains: invoice}, then: {move_to: Finance}}
""")
    report = run_rules(tmp_path, r)
    assert report.plan[0].rule == "specific"


def test_disabled_rule_is_skipped(tmp_path):
    make(tmp_path, "a.pdf")
    r = rules("- {name: switched off, priority: 1, enabled: false, when: {any_file: true}, then: {move_to: X}}")
    report = run_rules(tmp_path, r)
    assert report.plan == [] and len(report.unmatched) == 1


def test_all_conditions_must_match(tmp_path):
    make(tmp_path, "notes.pdf")
    r = rules(INVOICE)
    assert run_rules(tmp_path, r).plan == []


def test_unmatched_files_left_alone(tmp_path):
    make(tmp_path, "mystery.xyz")
    report = run_rules(tmp_path, rules(INVOICE))
    assert [p.name for p in report.unmatched] == ["mystery.xyz"]
    assert (tmp_path / "mystery.xyz").exists()


# ---------- actions ----------

def test_rename_and_move_keep_extension(tmp_path):
    f = make(tmp_path, "my INVOICE.pdf")
    stamp = time.mktime((2026, 12, 16, 12, 0, 0, 0, 0, -1))
    os.utime(f, (stamp, stamp))
    run_rules(tmp_path, rules(INVOICE))
    assert (tmp_path / "Finance" / "2026" / "Invoice_2026-12-16.pdf").exists()


def test_rename_in_place(tmp_path):
    make(tmp_path, "a.txt")
    r = rules("- {name: r, priority: 1, when: {extension: .txt}, then: {rename: 'note_{year}'}}")
    run_rules(tmp_path, r)
    assert (tmp_path / f"note_{time.strftime('%Y')}.txt").exists()


def test_never_overwrites_and_batches_do_not_collide(tmp_path):
    (tmp_path / "Docs").mkdir()
    (tmp_path / "Docs" / "a.txt").write_text("old")
    make(tmp_path, "a.txt")
    make(tmp_path, "b.txt")
    r = rules("""
- {name: r, priority: 1, when: {extension: .txt}, then: {rename: same, move_to: Docs}}
""")
    plan = run_rules(tmp_path, r, dry_run=True).plan
    assert len({m.destination for m in plan}) == 2
    run_rules(tmp_path, r)
    assert (tmp_path / "Docs" / "a.txt").read_text() == "old"


def test_second_run_is_noop(tmp_path):
    make(tmp_path, "invoice.pdf")
    make(tmp_path, "note.txt")
    r = rules(INVOICE + "\n- {name: t, priority: 1, when: {extension: .txt}, then: {rename: 'n_{original_name}', move_to: Notes}}")
    run_rules(tmp_path, r)
    assert run_rules(tmp_path, r).plan == []


def test_in_place_rename_is_stable_across_runs(tmp_path):
    make(tmp_path, "a.txt")
    make(tmp_path, "b.txt")
    r = rules("- {name: r, priority: 1, when: {extension: .txt}, then: {rename: note}}")
    run_rules(tmp_path, r)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["note.txt", "note_2.txt"]
    assert run_rules(tmp_path, r).plan == []


def test_dry_run_changes_nothing(tmp_path):
    make(tmp_path, "invoice.pdf")
    report = run_rules(tmp_path, rules(INVOICE), dry_run=True)
    assert len(report.plan) == 1 and report.result is None
    assert (tmp_path / "invoice.pdf").exists() and not (tmp_path / "Finance").exists()


def test_path_traversal_is_neutralised(tmp_path):
    inner = tmp_path / "inbox"
    inner.mkdir()
    make(inner, "a.txt")
    r = rules("- {name: sneaky, priority: 1, when: {any_file: true}, then: {move_to: '../../escape'}}")
    run_rules(inner, r)
    assert not (tmp_path / "escape").exists()
    assert (inner / "_" / "_" / "escape" / "a.txt").exists()


def test_temp_and_hidden_files_ignored(tmp_path):
    make(tmp_path, ".hidden")
    make(tmp_path, "x.part")
    r = rules("- {name: all, priority: 1, when: {any_file: true}, then: {move_to: X}}")
    assert run_rules(tmp_path, r).plan == []


# ---------- command line ----------

def test_cli_with_rules(tmp_path, capsys):
    folder = tmp_path / "inbox"
    folder.mkdir()
    make(folder, "invoice.pdf")
    make(folder, "mystery.xyz")
    rules_file = tmp_path / "rules.yaml"
    rules_file.write_text(INVOICE)

    assert main(["run", str(folder), "--rules", str(rules_file), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "[rule: Invoices]" in out and "1 file(s) matched no rule" in out
    assert (folder / "invoice.pdf").exists()

    assert main(["run", str(folder), "--rules", str(rules_file)]) == 0
    assert not (folder / "invoice.pdf").exists()


def test_cli_bad_rules_file(tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("- {name: a, priority: 1, when: {colour: red}, then: {move_to: X}}")
    assert main(["run", str(tmp_path), "--rules", str(bad)]) == 2
    assert "unknown condition" in capsys.readouterr().err
    assert main(["run", str(tmp_path), "--rules", str(tmp_path / "missing.yaml")]) == 2


def test_default_rules_file_is_valid():
    from docauto.engine.loader import load_rules
    root = Path(__file__).resolve().parent.parent
    assert len(load_rules(root / "rules" / "default.yaml")) == 6


    