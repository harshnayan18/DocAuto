#check everything above including unusual cases

from pathlib import Path

import pytest

from docauto import organiser
from docauto.cli import main
from docauto.organiser import apply_moves, organise, plan_moves
from docauto.safety import clean_name, unique_path


def make(folder: Path, *names: str) -> None:
    for name in names:
        (folder / name).write_text(name)


def test_sorts_by_category(tmp_path):
    make(tmp_path, "a.pdf", "b.jpg", "c.exe", "d.unknown")
    organise(tmp_path)
    assert (tmp_path / "Documents" / "a.pdf").exists()
    assert (tmp_path / "Images" / "b.jpg").exists()
    assert (tmp_path / "Installers" / "c.exe").exists()
    assert (tmp_path / "Others" / "d.unknown").exists()


def test_extension_case_insensitive(tmp_path):
    make(tmp_path, "A.PDF")
    organise(tmp_path)
    assert (tmp_path / "Documents" / "A.PDF").exists()


def test_dry_run_changes_nothing(tmp_path):
    make(tmp_path, "a.pdf", "b.jpg")
    plan, result = organise(tmp_path, dry_run=True)
    assert len(plan) == 2 and result is None
    assert (tmp_path / "a.pdf").exists()
    assert not (tmp_path / "Documents").exists()


def test_empty_folder(tmp_path):
    plan, result = organise(tmp_path)
    assert plan == [] and result.moved == []


def test_not_a_folder(tmp_path):
    with pytest.raises(NotADirectoryError):
        plan_moves(tmp_path / "missing")


def test_never_overwrites_existing_file(tmp_path):
    (tmp_path / "Documents").mkdir()
    (tmp_path / "Documents" / "a.pdf").write_text("old")
    (tmp_path / "a.pdf").write_text("new")
    organise(tmp_path)
    assert (tmp_path / "Documents" / "a.pdf").read_text() == "old"
    assert (tmp_path / "Documents" / "a_2.pdf").read_text() == "new"


def test_same_name_collision_inside_one_run(tmp_path):
    make(tmp_path, "x.png", "x.PNG")
    plan = plan_moves(tmp_path)
    assert len({m.destination for m in plan}) == len(plan)


def test_second_run_is_noop(tmp_path):
    make(tmp_path, "a.pdf", "b.jpg")
    organise(tmp_path)
    plan, _ = organise(tmp_path)
    assert plan == []


def test_ignores_hidden_temp_and_folders(tmp_path):
    make(tmp_path, ".hidden", "~$lock.docx", "x.part", "y.crdownload")
    (tmp_path / "subfolder").mkdir()
    assert plan_moves(tmp_path) == []


def test_failure_does_not_stop_the_run(tmp_path, monkeypatch):
    make(tmp_path, "a.pdf", "b.pdf")
    real_move = organiser.shutil.move

    def flaky(src, dst):
        if src.endswith("a.pdf"):
            raise PermissionError("locked")
        return real_move(src, dst)

    monkeypatch.setattr(organiser.shutil, "move", flaky)
    result = apply_moves(plan_moves(tmp_path))
    assert len(result.failed) == 1 and len(result.moved) == 1
    assert (tmp_path / "a.pdf").exists()
    assert (tmp_path / "Documents" / "b.pdf").exists()


@pytest.mark.parametrize("raw, expected", [
    ('we:ird?name*.pdf', "we_ird_name_.pdf"),
    ("CON.txt", "_CON.txt"),
    ("  spaced .txt", "spaced.txt"),
    ("....pdf", "file.pdf"),
])
def test_clean_name(raw, expected):
    assert clean_name(raw) == expected


def test_clean_name_limits_length():
    assert len(clean_name("a" * 500 + ".pdf")) <= 200


def test_unique_path_counts_up(tmp_path):
    (tmp_path / "f.txt").write_text("1")
    (tmp_path / "f_2.txt").write_text("2")
    assert unique_path(tmp_path / "f.txt").name == "f_3.txt"


def test_cli_dry_run_and_real_run(tmp_path, capsys):
    make(tmp_path, "a.pdf")
    assert main(["run", str(tmp_path), "--dry-run"]) == 0
    assert (tmp_path / "a.pdf").exists()
    assert main(["run", str(tmp_path)]) == 0
    assert (tmp_path / "Documents" / "a.pdf").exists()


def test_cli_bad_folder(tmp_path):
    assert main(["run", str(tmp_path / "nope")]) == 2