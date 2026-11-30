"""Configuration and paths. Code lives in the git checkout; data lives under TIGAMAN_ML_DATA (Drive on Colab)."""

import json
import os
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]  # ml/
REPO_ROOT = CODE_ROOT.parent
CONFIG = json.loads((CODE_ROOT / "config" / "pipeline.json").read_text(encoding="utf-8"))
DATA_ROOT = Path(os.environ.get("TIGAMAN_ML_DATA", CODE_ROOT))
PROVINCES = CONFIG["provinces"]
PROVINCE_IDS = [p["province_id"] for p in PROVINCES]
PROVINCE_NAMES = {p["province_id"]: p["province"] for p in PROVINCES}
CONTRACT_PATH = REPO_ROOT / "packages" / "contracts" / "drought-classes.json"


def path(*parts: str) -> Path:
    """Path under the data root; creates the parent folder."""
    p = DATA_ROOT.joinpath(*parts)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p
