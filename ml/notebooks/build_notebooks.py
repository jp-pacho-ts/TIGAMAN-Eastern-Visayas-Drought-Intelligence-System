"""Build the .ipynb notebooks from the reviewable percent-format sources in notebooks/src/.

Usage (stdlib only): python notebooks/build_notebooks.py
Cells start with `# %%` (code) or `# %% [markdown]` (markdown, each line prefixed with `# `).
A cell that is exactly `# %% SETUP` is replaced by the shared Colab/local setup cell below.
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

SETUP = '''# Setup: run first, and again after every runtime restart.
import os, sys, subprocess
from pathlib import Path

REPO_URL = "https://github.com/jp-pacho-ts/TIGAMAN-Eastern-Visayas-Drought-Intelligence-System"
BRANCH = "ml/pipeline"
IN_COLAB = "google.colab" in sys.modules

if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
    # All data, models and reports persist on Drive; the code is a fresh clone each session.
    os.environ.setdefault("TIGAMAN_ML_DATA", "/content/drive/MyDrive/tigaman-ml")
    repo = Path("/content/tigaman")
    if repo.exists():
        subprocess.run(["git", "-C", str(repo), "pull", "--ff-only"], check=True)
    else:
        subprocess.run(["git", "clone", "--depth", "1", "-b", BRANCH, REPO_URL, str(repo)], check=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(repo / "ml" / "requirements.txt")], check=True)
    ML = repo / "ml"
else:
    # Local run: set TIGAMAN_ML_DATA to choose where data goes (defaults to ml/).
    ML = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()

os.chdir(ML)
sys.path.insert(0, str(ML))
from src.config import CONFIG, DATA_ROOT, path  # noqa: E402

CODE_COMMIT = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
print(f"code: {ML} @ {CODE_COMMIT[:10]} | data: {DATA_ROOT}")'''


def cells(text: str) -> list[dict]:
    out, kind, buf = [], None, []

    def flush():
        if kind is None:
            return
        body = "\n".join(buf).strip("\n")
        if kind == "markdown":
            body = "\n".join(line[2:] if line.startswith("# ") else line.lstrip("#") for line in body.splitlines())
            out.append({"cell_type": "markdown", "metadata": {}, "source": body.splitlines(keepends=True)})
        else:
            out.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                        "source": body.splitlines(keepends=True)})

    for line in text.splitlines():
        if line.startswith("# %%"):
            flush()
            tag = line[4:].strip()
            kind, buf = ("markdown", []) if tag == "[markdown]" else ("code", [])
            if tag == "SETUP":
                buf = SETUP.splitlines()
        else:
            buf.append(line)
    flush()
    return out


def main():
    for src in sorted((HERE / "src").glob("*.py")):
        nb = {
            "cells": cells(src.read_text(encoding="utf-8")),
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python"}, "colab": {"provenance": []}},
            "nbformat": 4, "nbformat_minor": 5,
        }
        dest = HERE / f"{src.stem}.ipynb"
        dest.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", dest.name, len(nb["cells"]), "cells")


if __name__ == "__main__":
    main()
