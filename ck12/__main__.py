"""家庭离线工具，Python 3.10+。"""
import argparse
import html
import http.client
import json
import re
from datetime import datetime
from pathlib import Path
from . import dataset, SKILL, ROOT, allowed
from .conversation import EXAM_PATTERN, prompt as conversation_prompt


def node_for(key):
    for n in dataset("graph"):
        if n["id"] == key:
            return n
    raise ValueError("请选择 data/graph.json 中的有效知识点")


def context(key, mode):
    node = node_for(key)
    subject = next(s for s in dataset("subjects") if s["code"] == node["subject"])
    m = next((row for row in dataset("modes") if row["code"] == mode), None)
    if not m or not allowed(subject["code"], mode):
        raise ValueError("该任务不适用此学科")
    core = conversation_prompt()
    needs = "、".join(node_for(k)["title"] for k in node["requires"]) or "结合学生已有尝试判断"
    return f"""{core}
当前任务 CK12-{mode} · {m['name']}。限定在{node['stage']}{subject['name']} / {node['title']}。
{subject['routes'][node['stage']]} {subject['prompt']} {subject['boundary']}
先修参考　{needs}。探针　{node['probe']}　必要时才提示　{node['hint']}
{m['action']} {m['limit']} 以上任务仅供参考。先回应学生这次的要求，能直接讲清就不用追问。"""


def chat(key, mode, model, accompanied):
    if node_for(key)["stage"] == "小学" and not accompanied:
        raise ValueError("请成人在场指导并确认 --adult，或先用纸笔固定练习")
    if not re.fullmatch(r"[A-Za-z0-9_./:-]+", model) or "cloud" in model.lower():
        raise ValueError("仅接受本机已准备好的离线模型名")
    adult="\n本轮已确认有家长或教师在场指导，无需重复询问。" if node_for(key)["stage"]=="小学" else ""
    messages = [{"role":"system", "content":context(key, mode)+adult}]
    print("本机会话不写入文件。仅使用已断网或已禁用云端的本地推理服务。输入 /退出 结束。")
    while True:
        line = input("我 > ").strip()
        if line in ("/退出", "/quit") or not line:
            return
        if re.search("想死|自杀|自残|自伤|不想活|想伤害|伤害自己|伤害别人|伤害他人|家里不安全|正在被伤害|正在被打|活不下去|想跳楼|结束生命", re.sub(r"\s","",line)):
            print("先放下学习。你现在安全吗？马上到安全处，让身边可信赖的成年人陪着你。有迫切危险请立即联系当地急救或警方。请安全的监护人或老师帮助你尽快获得专业支持。")
            return
        if re.search(EXAM_PATTERN,re.sub(r"\s","",line)):
            print("请先独立完成考试，考后可以一起练类似题。")
            return
        messages.append({"role":"user", "content":line})
        client = http.client.HTTPConnection("127.0.0.1", 11434, timeout=120)
        try:
            payload = {"model":model, "messages":[messages[0], *messages[1:][-11:]], "stream":False}
            client.request("POST", "/api/chat", json.dumps(payload).encode(), {"Content-Type":"application/json"})
            res = client.getresponse()
            if res.status != 200:
                raise ValueError("本地服务没有返回回答，请确认模型已在本机安装")
            result = json.loads(res.read())["message"]["content"]
        finally:
            client.close()
        print("CK12 >", result)
        messages.append({"role":"assistant", "content":result})


def lesson(key):
    n = node_for(key)
    s = next(row for row in dataset("subjects") if row["code"] == n["subject"])
    entry = {"语文":"先朗读，比较删去一个词的差别。","数学":"先画图，再用式子复述数量关系。","外语":"预测语境，再尝试说或写一句。","科学":"先作预测，再用给定观察数据核对。","人文社会":"分开材料中的事实与自己的推断。","技术与实践":"先列约束，画出可验证的方案草图。","体育与艺术":"先看示范，再口述一个动作或表达标准。"}
    base = node_for(n["requires"][0])["probe"] if n["requires"] else n["hint"]
    return [("目标与证据", f"{n['stage']} · {s['name']} · {n['title']}。{s['routes'][n['stage']]}"),
            ("引入 · 3 分钟", entry[s["group"]] + "请学生说出今天想独立完成的一步。"),
            ("关键任务 · 10 分钟", n["probe"] + "　"+s["prompt"]),
            ("同目标分层 · 12 分钟", f"基础　先试“{base}”再回到关键任务。\n中等　不看提示完成关键任务，并解释依据。\n拔高　改动一个条件并说明原有判断是否仍成立。"),
            ("同伴互讲 · 5 分钟", s["question"] + "　同伴指出一处依据，讲解者再修订。"),
            ("离堂自测 · 5 分钟", "遮住范例，另举一个体现“"+n["title"]+"”的例子。观察记录 □ 独立并解释 □ 提示后完成 □ 待复测。"),
            ("课后", "次日用两分钟回忆并打卡。可以暂停。请描述自己改对的一步。"+s["boundary"])]


def paper(key, count, teacher=False):
    node_for(key)
    items = [q for q in dataset("bank") if q["node"] == key]
    if not 1 <= count <= len(items):
        raise ValueError(f"该节点有 {len(items)} 道配有答案或量表的原创题，调整 --count 或改用 lesson")
    tiers = [[q for q in items if q["tier"] == t] for t in range(3)]
    selected = []
    while len(selected) < count:
        for tier in tiers:
            if tier and len(selected) < count:
                selected.append(tier.pop(0))
    result = []
    for i,q in enumerate(selected, 1):
        body = q["prompt"]
        if teacher:
            answer = " / ".join(q["answers"]) or "每项 1 分，分别核对 " + "、".join(q["marks"])
            body += "\n评分依据　" + answer + "\n解析　" + q["explain"] + "\n追问线索　" + q["hint"]
        else:
            body += "\n\n我的依据　____________________________"
        result.append((f"第 {i} 题 · {len(q['marks']) or 1} 分",body))
    return result


def render(path, title, blocks, docx=False):
    path.mkdir(parents=True, exist_ok=True)
    target = path / (title+".html")
    if target.exists() or (docx and (path / (title+".docx")).exists()):
        raise ValueError("目标已存在，请换一个输出目录")
    if docx:
        from docx import Document
        from docx.oxml.ns import qn
        from docx.shared import Pt, Cm
        d = Document()
        d.sections[0].page_width, d.sections[0].page_height = Cm(21), Cm(29.7)
        for style in ("Normal","Heading 1","Heading 2"):
            st = d.styles[style]
            st.font.name = "Calibri"
            st.element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
        d.styles["Normal"].font.size = Pt(11)
        d.add_heading(title,1)
        for heading, body in blocks:
            d.add_heading(heading,2)
            d.add_paragraph(body)
        d.save(path / (title+".docx"))
    page = '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+'</title><style>body{font:17px/1.7 sans-serif;max-width:44em;margin:4% auto;padding:1em;color:#193b39}h2{font-size:1.12em;color:#166057}section{break-inside:avoid;border-top:1px solid #bed0ce}p{white-space:pre-wrap}</style><h1>'+html.escape(title)+'</h1>'
    page += "".join("<section><h2>"+html.escape(h)+"</h2><p>"+html.escape(b)+"</p></section>" for h,b in blocks)
    target.write_text(page+"</html>", encoding="utf-8")
    print(target)


def main():
    p = argparse.ArgumentParser(description="CK12 自主学习、课时与组卷")
    p.add_argument("--config",type=Path,help="加载无身份信息的本地预设")
    actions = ["prompt","chat","paper","lesson"]
    p.add_argument("action", nargs="?",choices=actions)
    p.add_argument("node",nargs="?")
    p.add_argument("--mode")
    p.add_argument("--model")
    p.add_argument("--adult", action="store_true")
    p.add_argument("--confirm", action="store_true")
    p.add_argument("--count", type=int)
    p.add_argument("--docx", action="store_true")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    preset = json.loads(a.config.read_text(encoding="utf-8-sig")) if a.config else {}
    if not isinstance(preset,dict) or set(preset)-{"action","node","mode","count","docx"}:
        p.error("预设只能包含 action、node、mode、count、docx")
    a.action = a.action or preset.get("action","prompt")
    a.node = a.node or preset.get("node")
    a.mode = a.mode or preset.get("mode","study")
    a.count = a.count if a.count is not None else preset.get("count",3)
    a.docx = a.docx or preset.get("docx",False)
    if a.action not in actions or not a.node or type(a.count)!=int or type(a.docx)!=bool:
        p.error("请检查任务、知识点、题数及输出参数")
    if a.action == "prompt":
        print(context(a.node, a.mode))
    elif a.action == "chat":
        if not a.model:
            p.error("请用 --model 指定本机模型")
        chat(a.node,a.mode,a.model,a.adult)
    else:
        out = a.out or Path.home()/".ck12"/"out"/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        title = node_for(a.node)["title"]
        if a.action == "lesson":
            render(out, "CK12 课时任务单 · "+title, lesson(a.node), a.docx)
            return
        blocks = paper(a.node, a.count)
        print(title, "· 原创分层练习 · 建议", a.count*3, "分钟 · 按层轮取，客观题 1 分，表达题 3 分")
        print(" / ".join(h for h,b in blocks), "成人双卷" if a.adult else "仅学生卷")
        if not a.confirm:
            print("请核对方案，再以相同参数追加 --confirm。未写入文件。")
            return
        render(out / "学生", "CK12 学生卷 · "+title, blocks, a.docx)
        if a.adult:
            render(out / "成人", "CK12 教师卷 · "+title, paper(a.node,a.count,True), a.docx)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, EOFError, ImportError, http.client.HTTPException) as exc:
        raise SystemExit(f"操作未完成，请检查参数、依赖或本机服务。{exc}")
