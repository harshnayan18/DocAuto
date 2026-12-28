# DocAuto

**Desktop and document automation in Python.** DocAuto organises the files in a folder using rules you write yourself, previews every change first, and never overwrites anything.

![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Status](https://img.shields.io/badge/status-Stage%202%20complete-green)
![Tests](https://img.shields.io/badge/tests-59%20passing-brightgreen)

> **Project status:** Stage 1 (safe file organiser) and Stage 2 (YAML rule engine) are built and tested. History and undo, document reading, folder watching and the desktop interface are planned. See the [roadmap](#roadmap).

## Contents

- [What it does today](#what-it-does-today)
- [Quick start](#quick-start)
- [Usage](#usage)
- [Writing rules](#writing-rules)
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

DocAuto has two modes.

**Default mode** sorts a folder by file type:

```text
photo.jpg    ->  Images/photo.jpg
Report.PDF   ->  Documents/Report.PDF
setup.exe    ->  Installers/setup.exe
mystery.xyz  ->  Others/mystery.xyz
```

**Rules mode** (`--rules`) does whatever your rules file says. A rule matches files by name, extension, size or age, then renames or moves them:

```text
scan invoice march.pdf  ->  Finance/2026/Invoice_2026-12-28.pdf   [rule: File invoices]
Screenshot 1.png        ->  Pictures/Screenshots/2026-12/Screenshot 1.png   [rule: Screenshots by month]
mystery.xyz             ->  left alone (no rule matched)
```

Both modes keep the same promises:

1. **Preview first.** `--dry-run` lists every planned move and changes nothing.
2. **Never overwrite.** If the destination exists, the file becomes `name_2.ext`, then `name_3.ext`.
3. **One failure never stops the rest.** A locked file is reported and skipped, and the others still move.
4. **Rules cannot leave your folder.** A destination such as `../../elsewhere` is neutralised.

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
python -m docauto run sample_messy_folder --rules rules/default.yaml --dry-run
```

## Usage

```bash
# Sort by file type (default mode)
python -m docauto run <folder> --dry-run
python -m docauto run <folder>

# Apply your own rules
python -m docauto run <folder> --rules rules/default.yaml --dry-run
python -m docauto run <folder> --rules rules/default.yaml

# Show the version
python -m docauto --version
```

Put quotes around a path that contains a space:

```powershell
python -m docauto run "C:\Users\Your Name\Downloads" --rules rules/default.yaml --dry-run
```

Always use `--dry-run` first on real folders. Undo arrives in Stage 3, so until then use the sample folder for real runs.

**Exit codes:** `0` success, `1` some files failed to move, `2` the folder does not exist or the rules file has a mistake.

## Writing rules

A rule says: when a file looks like this, do that. Rules live in a YAML file such as `rules/default.yaml`.

```yaml
- name: File invoices
  priority: 10
  when:
    extension: .pdf
    name_contains: invoice
  then:
    rename: "Invoice_{date}"
    move_to: "Finance/{year}"
```

| Field | Meaning |
|---|---|
| `name` | A unique label, shown in previews and errors |
| `priority` | A whole number. Higher numbers are checked first |
| `enabled` | Optional. `false` switches the rule off without deleting it |
| `when` | The conditions. **All** of them must match |
| `then` | The actions to perform |

### Conditions

| Condition | Matches |
|---|---|
| `extension` | A file type such as `.pdf`, or a list such as `[.jpg, .png]` |
| `name_contains` | Text anywhere in the file name, ignoring capital letters |
| `name_starts_with` | Text at the start of the name |
| `name_ends_with` | Text at the end of the name |
| `name_matches` | A regular expression, written in quotes |
| `size_larger_than_mb` | Files bigger than this many megabytes |
| `size_smaller_than_mb` | Files smaller than this many megabytes |
| `older_than_days` | Files last changed more than this many days ago |
| `newer_than_days` | Files last changed less than this many days ago |
| `any_file` | Every file. Use `true`, for a last-resort rule |

Text conditions accept one value or a list, and a list means "any of these".

### Actions

| Action | What it does |
|---|---|
| `move_to` | Moves the file into a folder inside the folder you are organising |
| `rename` | Gives the file a new name and keeps its extension |

### Placeholders

Use these in `move_to` and `rename`. They are filled in for each file, using its **last-modified date**.

| Placeholder | Example |
|---|---|
| `{date}` | `2026-12-28` |
| `{year}`, `{month}`, `{day}` | `2026`, `12`, `28` |
| `{original_name}` | The file name without its extension |
| `{extension}` | The extension without the dot |

### How rules are applied

- Rules are checked from the highest priority to the lowest, and the **first match wins**. Put specific rules above general ones.
- Rules with the same priority keep the order they have in the file.
- A file that matches no rule is left exactly where it is.
- `move_to` must be a folder inside the folder you are organising, not an absolute path.
- A rule that renames a file in place using `{original_name}` is rejected, because it would rename the same file again on every run. Add `move_to` to avoid it.
- The rules file is read safely: it is only ever data, and never runs code.

### Tips for writing YAML

- Indent with spaces, never the Tab key.
- Put text containing curly braces in quotes: `"Finance/{year}"`.
- Quote a name that YAML would read as true or false, such as `"off"` or `"yes"`.
- A mistake is reported before any file is touched, and the message names the rule, for example `rule 'File invoices': unknown condition 'extention'`.

## How it works

DocAuto works in two separate phases.

```text
plan_with_rules(folder, rules)  ->  list of planned moves   (nothing changes on disk)
apply_moves(plan)               ->  carries the plan out    (verifies each move)
```

A dry run is "plan, then stop". For each file, the planner finds the matching rule, builds the destination, checks it stays inside the folder, and asks for a free name so nothing is overwritten.

```text
__main__.py --> cli.py --> engine/runner.py --> engine/planner.py --> engine/matcher.py --> engine/conditions.py
                       \                                         \-> utils/placeholders.py
                        \-> organiser.py (default mode and apply_moves) --> categories.py, safety.py
                        \-> engine/loader.py (reads and checks the YAML file)
```

## Project structure

```text
DocAuto/
├── README.md
├── LICENSE
├── pyproject.toml            # name, dependencies, the docauto command
├── .gitignore
├── rules/
│   └── default.yaml          # your rules
├── scripts/
│   └── make_sample_folder.py # builds a messy test folder
├── src/
│   └── docauto/
│       ├── __init__.py       # package marker and version
│       ├── __main__.py       # lets you run: python -m docauto
│       ├── cli.py            # command line interface
│       ├── categories.py     # extension -> category folder (default mode)
│       ├── safety.py         # clean names, never overwrite, stay inside the folder
│       ├── organiser.py      # plan and apply moves
│       ├── engine/
│       │   ├── models.py     # Rule and run report
│       │   ├── conditions.py # every condition a rule can use
│       │   ├── loader.py     # reads and checks the YAML file
│       │   ├── matcher.py    # picks the rule for a file
│       │   ├── planner.py    # turns rules into planned moves
│       │   └── runner.py     # plans, then applies
│       └── utils/
│           └── placeholders.py  # fills {year}, {date} and so on
└── tests/
    ├── test_organiser.py     # Stage 1 tests
    └── test_rules.py         # Stage 2 tests
```

The folders `actions/`, `extractors/`, `storage/`, `ui/` and `watcher/` inside `src/docauto/` are empty placeholders for later stages, as are `config.py` and `logging_setup.py`.

## Adding things

### A file type or category (default mode)

Edit `src/docauto/categories.py`:

```python
"Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic"},
"Ebooks": {".epub", ".mobi"},
```

An extension should be in only one set. If it appears in two, the first category listed wins.

### A new rule

Add a block to `rules/default.yaml`, then check it with a dry run. No code changes are needed.

### A new condition

Add one entry to the `CONDITIONS` table in `src/docauto/engine/conditions.py`. Each entry has a `parse` function that checks the YAML value when the rules load, and a `check` function that tests each file. Add a test in `tests/test_rules.py`.

### A new Python file

1. Create it: `New-Item src\docauto\report.py -ItemType File` (PowerShell) or `touch src/docauto/report.py` (Linux).
2. Write the code and save.
3. Import it from another file: `from docauto.report import my_function`.
4. If you create a new folder inside `src/docauto`, add an empty `__init__.py` to it.
5. If it needs a new library, add the library to `dependencies` in `pyproject.toml` and run `python -m pip install -e ".[dev]"` again.

### Save your work with Git

```bash
git status
git add <file>        # or: git add .
git commit -m "Describe the change"
git push
```

Check `git status` first. `.venv`, `sample_messy_folder` and `__pycache__` must not appear in it.

## Development

```bash
python -m pytest          # run all 59 tests
python -m pytest -v       # show each test
python -m pytest tests/test_rules.py -q    # only the rule engine tests
```

The tests use temporary folders, so they never touch real files. They cover sorting, dry run, never overwriting, repeat runs, ignored files, failed moves, name cleaning, rule validation, every condition, priority and the on/off switch, placeholders, rename and move actions, paths that try to escape the folder, and the command line.

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `docauto` is not recognized | Not installed, or the environment is not active | Activate `.venv`, install again, or use `python -m docauto` |
| `pip.exe` blocked by an Application Control policy | Windows blocks small `.exe` launchers | Use `python -m pip ...`, `python -m docauto ...` and `python -m pytest` |
| `ModuleNotFoundError: docauto` | Project not installed | `python -m pip install -e ".[dev]"` |
| `ModuleNotFoundError: yaml` | PyYAML not installed | `python -m pip install -e ".[dev]"` |
| `cannot import name ...` | A file is empty, unsaved or incomplete | Save with `Ctrl+S` and check the file contents |
| `Error: rule '...': unknown condition ...` | A typo in the rules file | Fix the name; the message lists the valid ones |
| A rule name or value turns into `False` | YAML reads unquoted `off` or `no` as false | Put it in quotes |
| `pyproject.toml` fails to parse | Text outside the TOML code was pasted into it | Replace the whole file with the correct contents |
| 20 sample files instead of 21 | Windows ignores capital letters in names | Expected on Windows |

## Roadmap

- [x] **Stage 1:** command line file organiser with dry run
- [x] **Stage 2:** YAML rule engine
- [ ] **Stage 3:** history and undo
- [ ] **Stage 4:** document text extraction and OCR
- [ ] **Stage 5:** folder watching and scheduling
- [ ] **Stage 6:** desktop interface and packaging
- [ ] **Stage 7:** intelligent classification (optional)

## Limitations

- Looks at the top level of a folder only, not subfolders
- No undo yet, so use the sample folder for real runs
- Rules can match names, types, sizes and ages, but cannot read the contents of files yet
- Only `move_to` and `rename` actions exist
- Runs only when started, and has no window

## Future scope

- History of every action and one-click undo
- Matching by what is inside a document, including scanned pages
- More actions: copy, tag, archive, convert and delete duplicates to the recycle bin
- Automatic organising of new downloads in the background
- A desktop app with a rules editor, preview table and system tray icon
- Category suggestions learned from how you sort files

## License

Released under the MIT License. See the [LICENSE](LICENSE) file.

## Author

**Harsh**