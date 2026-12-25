# DocAuto

**Desktop and document automation in Python.** DocAuto sorts the files in a folder into category folders, previews every change first, and never overwrites anything.

![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Status](https://img.shields.io/badge/status-Stage%201%20complete-green)
![Tests](https://img.shields.io/badge/tests-18%20passing-brightgreen)

> **Project status:** Stage 1 (safe file organiser) is built and tested. The rule engine, history and undo, document reading, folder watching and the desktop interface are planned. See the [roadmap](#roadmap).

## Contents

- [What it does today](#what-it-does-today)
- [Quick start](#quick-start)
- [Usage](#usage)
- [How it works](#how-it-works)
- [Project structure](#project-structure)
- [Adding things](#adding-things)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [Limitations](#limitations)
- [Future scope](#future-scope)
- [License](#license)

## What it does today

Point DocAuto at a folder and it moves each file into a category folder based on its extension.

```text
photo.jpg    ->  Images/photo.jpg
Report.PDF   ->  Documents/Report.PDF
setup.exe    ->  Installers/setup.exe
mystery.xyz  ->  Others/mystery.xyz
```

Three promises:

1. **Preview first.** `--dry-run` lists every planned move and changes nothing.
2. **Never overwrite.** If the destination exists, the file becomes `name_2.ext`, then `name_3.ext`.
3. **One failure never stops the rest.** A locked file is reported and skipped, and the others still move.

It also cleans file names that are invalid on Windows, and ignores hidden, temporary and half-downloaded files.

## Quick start

### Requirements

- Python 3.11 or newer
- Git

### Install

```bash
git clone https://github.com/harshnayan18/DocAuto.git
cd DocAuto
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# Linux, macOS, Git Bash
source .venv/bin/activate
```

Install the project and its test tools:

```bash
python -m pip install -e ".[dev]"
```

### Check that it works

```bash
python -m pytest
python scripts/make_sample_folder.py sample_messy_folder
python -m docauto run sample_messy_folder --dry-run
```

## Usage

```bash
# Preview: show every planned move, change nothing
python -m docauto run <folder> --dry-run

# Real run: move the files
python -m docauto run <folder>

# Show the version
python -m docauto --version
```

Put quotes around a path that contains a space:

```powershell
python -m docauto run "C:\Users\Your Name\Downloads" --dry-run
```

Always use `--dry-run` first on real folders. Undo arrives in Stage 3, so until then use the sample folder for real runs.

**Exit codes:** `0` success, `1` some files failed to move, `2` the folder does not exist.

## How it works

DocAuto works in two separate phases.

```text
plan_moves(folder)  ->  list of planned moves   (nothing changes on disk)
apply_moves(plan)   ->  carries the plan out    (verifies each move)
```

A dry run is "plan, then stop". For each file, the plan uses `categories.py` to choose the folder and `safety.py` to get a clean, unused name.

```text
__main__.py --> cli.py --> organiser.py --> categories.py
                                        \-> safety.py
```

## Project structure

What exists now:

```text
DocAuto/
├── README.md
├── LICENSE
├── pyproject.toml            # name, dependencies, the docauto command
├── .gitignore
├── scripts/
│   └── make_sample_folder.py # builds a messy test folder
├── src/
│   └── docauto/
│       ├── __init__.py       # package marker and version
│       ├── __main__.py       # lets you run: python -m docauto
│       ├── cli.py            # command line interface
│       ├── categories.py     # extension -> category folder
│       ├── safety.py         # clean names, never overwrite
│       └── organiser.py      # plan and apply the moves
└── tests/
    └── test_organiser.py
```

Folders created ahead of later stages: `docs/`, `packaging/` and `rules/`, plus empty placeholders inside `src/docauto/`: `actions/`, `engine/` (rules), `extractors/` (reading documents), `watcher/` (folder watching), `storage/` (history and undo) and `ui/` (desktop interface). The empty `config.py` and `logging_setup.py` are also reserved for later stages.

## Adding things

### A file type in an existing category

Edit `src/docauto/categories.py` and add the extension to the set:

```python
"Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic"},
```

### A new category

Add a line to the `CATEGORIES` dictionary:

```python
"Ebooks": {".epub", ".mobi"},
```

An extension should be in only one set. If it appears in two, the first category listed wins.

### A new Python file

1. Create it: `New-Item src\docauto\report.py -ItemType File` (PowerShell) or `touch src/docauto/report.py` (Linux).
2. Write the code and save.
3. Import it from another file: `from docauto.report import my_function`.
4. If you create a new folder inside `src/docauto`, add an empty `__init__.py` to it.
5. If it needs a new library, add the library to `dependencies` in `pyproject.toml` and run `python -m pip install -e ".[dev]"` again.

### A new test

Create `tests/test_something.py` with functions named `test_...`, then run `python -m pytest`.

### Save your work with Git

```bash
git status
git add <file>        # or: git add .
git commit -m "Describe the change"
git log --oneline
```

Check `git status` first. `.venv`, `sample_messy_folder` and `__pycache__` must not appear in it.

## Development

```bash
python -m pytest          # run all tests
python -m pytest -v       # show each test
```

The tests use temporary folders, so they never touch real files. They cover sorting, capital letters in extensions, dry run, never overwriting, repeat runs, ignored files, failed moves, name cleaning and the command line.

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `docauto` is not recognized | Not installed, or the environment is not active | Activate `.venv`, install again, or use `python -m docauto` |
| `pip.exe` blocked by an Application Control policy | Windows blocks small `.exe` launchers | Use `python -m pip ...` and `python -m docauto ...` and `python -m pytest` |
| `ModuleNotFoundError: docauto` | Project not installed | `python -m pip install -e ".[dev]"` |
| `cannot import name ...` | A file is empty, unsaved or incomplete | Save with `Ctrl+S` and check the file contents |
| `pyproject.toml` fails to parse | Text outside the TOML code was pasted into it | Replace the whole file with the correct contents |
| 20 sample files instead of 21 | Windows ignores capital letters in names | Expected on Windows |

## Roadmap

- [x] **Stage 1:** command line file organiser with dry run
- [ ] **Stage 2:** YAML rule engine
- [ ] **Stage 3:** history and undo
- [ ] **Stage 4:** document text extraction and OCR
- [ ] **Stage 5:** folder watching and scheduling
- [ ] **Stage 6:** desktop interface and packaging
- [ ] **Stage 7:** intelligent classification (optional)

## Limitations

- Sorts by file extension only, with no custom rules yet
- Looks at the top level of a folder only, not subfolders
- No undo yet
- Cannot read the contents of files yet
- Runs only when started, and has no window

## Future scope

- Rules you write yourself in a YAML file
- History and one-click undo
- Matching by what is inside a document, including scanned pages
- Automatic organising of new downloads in the background
- A desktop app with a preview table and a system tray icon
- Category suggestions learned from how you sort files

## License

Released under the MIT License. See the [LICENSE](LICENSE) file.

## Author

**Harsh**