# Bundled third-party code

Copied unchanged from PyPI so agentCV needs no `pip install` and works the same on macOS, Windows and Linux.
Scripts load it through `scripts/pdf_text.py`, which puts this folder first on the import path.

| Package | Version | License | Why |
|---|---|---|---|
| pypdf | 6.21.4 | BSD-3-Clause (`pypdf/LICENSE`) | Read the text back out of built resume PDFs (parse checks) |
| SCOWL word list (`words_en.py`) | size 60, US, 2026-12-08 | permissive, see `scowl-LICENSE` | Spell check in resume_checks.py (a .py so every updater ships it) |
| typing_extensions | 4.16.0 | PSF-2.0 (`typing_extensions-LICENSE`) | Required by pypdf on Python older than 3.11 |

To update (maintainers): `python3 -m pip download pypdf typing_extensions --no-deps --only-binary=:all: -d <empty dir>`,
unzip each wheel, replace `pypdf/` and `typing_extensions.py`, copy each wheel's `licenses/LICENSE`, update this
table, then run `python3 scripts/pdf_text.py --selftest`.
