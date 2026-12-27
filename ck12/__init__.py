"""CK12 学生自学工具。"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "ck12"


def dataset(name):
    return json.loads((ROOT / "data" / (name + ".json")).read_text(encoding="utf-8-sig"))


def allowed(subject, mode):
    return not "-" in mode or mode.split("-")[0] == subject
