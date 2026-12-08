#!/usr/bin/env python3
"""Read the text back out of a PDF, the way an applicant-tracking system would, on any OS.

Uses the copy of pypdf bundled in scripts/vendor/ (no install, no OS tools).
  python3 scripts/pdf_text.py <file.pdf>            print the text layer
  python3 scripts/pdf_text.py <file.pdf> --pages    also print a page marker before each page
  python3 scripts/pdf_text.py --selftest            confirm the bundled reader loads
Other scripts: `from pdf_text import pdf_text` -> str.
"""
import pathlib, sys

VENDOR = pathlib.Path(__file__).resolve().parent / "vendor"
if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))

import logging
logging.getLogger("pypdf").setLevel(logging.ERROR)  # keep pypdf's font warnings out of the output


def pdf_text(path, page_markers=False):
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    parts = []
    for i, page in enumerate(reader.pages, 1):
        if page_markers:
            parts.append(f"--- page {i} ---")
        parts.append(page.extract_text() or "")
    return "\n".join(parts)


def main(argv):
    if argv[:1] == ["--selftest"]:
        import pypdf
        print(f"pypdf {pypdf.__version__} loaded from {pathlib.Path(pypdf.__file__).parent}")
        return 0
    if not argv or not argv[0].lower().endswith(".pdf"):
        print(__doc__)
        return 1
    print(pdf_text(argv[0], page_markers="--pages" in argv))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
