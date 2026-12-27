"""从公开课程和任务数据构建技能参考卡及离线数据，不读学习记录。"""
import json
import re
from . import ROOT, SKILL, dataset, allowed
from .catalog import records
from . import conversation

REF = SKILL / "references"


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8", newline="\n")


def build():
    data = {key: dataset(key) for key in ("subjects", "modes", "graph", "sources", "bank")}
    codes = [item["code"] for key in ["subjects", "modes"] for item in data[key]]
    if len(codes) != len(set(codes)) or not all(re.fullmatch("[a-z]+(-[a-z]+)?", c) for c in codes):
        raise ValueError("重复或不规范的代号")
    text = ["# CK12 学生入口", "", "先读总入口安全规则。按学段选学科卡，再按任务选下表的一张任务卡。教学用语遵从所在年级和实际单元。", "",
            "| 学科模块 | 学科 | 学段 | 教学组 |", "|---|---|---|---|"]
    for s in data["subjects"]:
        c = s["code"]
        routes = "\n".join(f"- **{k}**　{v}" for k,v in s["routes"].items())
        text.append(f"| [CK12-{c}](CK12-{c}.md) | {s['name']} | {'、'.join(s['routes'])} | {s['group']} |")
        probes = "\n".join(f"- {q['stage']} · {q['id']} {q['title']}　{q['probe']}（提示仅按需给出　{q['hint']}）" for q in data["graph"] if q["subject"] == c)
        write(REF / f"CK12-{c}.md", f"""# CK12-{c} · {s['name']}

当学生提出本学科问题或选择此入口时使用。与 [总入口](../SKILL.md) 和 [任务卡](index.md) 一起执行。输入学段、单元、尝试。输出一个能让学生继续行动的问题，以及学生完成后的反思。

{routes}

## 直接使用的学科指令

{s['prompt']} 可用追问“{s['question']}”

{s['boundary']} 超出本学段时请学生给当前所学方法。退回一条可验证的先修知识，结束请学生说出自己修正的一处。

## 按需选一题

{probes}""")
    text.extend(["", "## 任务卡", "", "通用模块可组合成 CK12-学科-任务，例如 CK12-math-transfer。专项卡本身已带学科名。", "", "| 模块 | 用途 | 什么时候用 |", "|---|---|---|"])
    for m in data["modes"]:
        c = m["code"]
        text.append(f"| [CK12-{c}](CK12-{c}.md) | {m['name']} | {m['trigger']} |")
        aliases = "、".join(f"CK12-{s['code']}-{c}" for s in data["subjects"] if allowed(s["code"], c)) if "-" not in c else "CK12-"+c
        write(REF / f"CK12-{c}.md", f"""# CK12-{c} · {m['name']}

与 [总入口](../SKILL.md) 及 [所选学科](index.md) 一起使用。下列学科对应的有效年级、课程目标与先修探针以学科卡为准，每次只取当前学段的一项。

{aliases}

- **触发**　{m['trigger']}
- **输入**　{m['input']}
- **输出**　{m['output']}

## 可以直接交给 AI 的指令

{m['action']}

一次只推进一个动作，等学生先试。必要时追问“{m['question']}” 请学生自己说出下一步或想暂停的原因。根据独立表现调整支持，不代答。超纲时回到学科卡的相邻先修点。

**停止或改用其他方式**　{m['limit']}

**家庭边界**　小学开放式生成由成人在场指导。家长可协助确认材料、约定陪伴或复核，尊重学生拒绝记录的选择。只分享学生愿意分享的下一步，不转发谈话、个人信息或情绪记录。""")
    write(REF / "index.md", "\n".join(text))
    write(REF / "graph.json", json.dumps(data["graph"], indent=2, ensure_ascii=False))
    conversation.render(ROOT,write)
    data["core"] = conversation.prompt()
    data["examPattern"] = conversation.EXAM_PATTERN
    data["sources"] = list(records().values())
    data["packs"] = dataset("packs")
    data["review"] = dataset("review")
    write(ROOT / "assets/papers.js", "window.CK_PAPERS=" + json.dumps(dataset("papers"),ensure_ascii=False,separators=(",",":")).replace("<", "\\u003c") + ";")
    data["books"] = []
    write(ROOT / "assets/content.js", "const CK = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + ";")
    print("已生成", len(codes), "张卡片及离线数据")


if __name__ == "__main__":
    build()
