"""Build the current 14-page report in a temporary directory, then install it."""
from pathlib import Path
import shutil
import subprocess
import tempfile

import fitz


def main():
    root = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as out:
        for _ in range(2):
            subprocess.run(["pdflatex", "-halt-on-error", "-interaction=nonstopmode",
                            f"-output-directory={out}", "main.tex"],
                           cwd=root / "report", check=True)
        pdf = Path(out) / "main.pdf"
        with fitz.open(pdf) as doc:
            assert len(doc) == 14 and all("??" not in p.get_text() for p in doc)
        shutil.copyfile(pdf, root / "MANIP_Furumai.pdf")


if __name__ == "__main__":
    main()
