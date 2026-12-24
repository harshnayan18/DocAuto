#creates a sample folder of dummy files for testing
#ncludes awkward cases on purpose: upper-case extensions, odd characters, a file with no extension, an unknown type, and the hidden and temporary files that should be ignored.


"""Create a messy folder for testing. Never test on your real files."""

import sys
from pathlib import Path

NAMES = [
    "invoice_march.pdf", "Invoice_March.PDF", "assignment1.docx", "notes.txt",
    "budget.xlsx", "slides.pptx", "photo1.jpg", "photo2.PNG", "Screenshot 2026-12-16.png",
    "setup.exe", "movie.mp4", "song.mp3", "backup.zip", "script.py",
    "weird:name?.pdf", "mystery_file", "data.xyz", "report.pdf", "report.pdf.tmp",
    ".hidden_file", "~$lock.docx",
] #list of dummy files to create.


def main() -> None:
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "sample_messy_folder")
    target.mkdir(exist_ok=True)
    for name in NAMES:
        safe = name.replace(":", "_").replace("?", "_")  # keep it creatable on Windows
        (target / safe).write_text(f"dummy content of {safe}\n")
    print(f"Created {len(NAMES)} sample files in {target.resolve()}")


if __name__ == "__main__":
    main()