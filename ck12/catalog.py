"""统一线上学习桌和本地知识库的来源表。"""
from . import dataset, ROOT


def records():
    rows = {}
    for name in ("sources", "books", "textbooks", "exams", "standards", "editions", "courses"):
        if not (ROOT / "data" / (name + ".json")).exists():
            continue
        own = set()
        for row in dataset(name):
            key = row["id"]
            if key in own:
                raise ValueError(f"{name} 中的编号重复 {key}")
            if key in rows and rows[key]["url"] != row["url"]:
                raise ValueError(f"两个来源共用编号 {key}，请核对")
            rows[key] = {**rows.get(key, {}), **row}
            own.add(key)
    return rows
