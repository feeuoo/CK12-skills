"""生成可直接在 GitHub Pages 或解压后的离线目录中阅读的学习指南。"""
from html import escape
from html.parser import HTMLParser
import re
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt

from . import ROOT, SKILL, dataset

READ = ROOT / "read"
PAGES = "https://feeuoo.github.io/CK12-skills/"
BLOB = "https://github.com/feeuoo/CK12-skills/blob/main/"
DATA_LINKS = {
    "graph": "graph.html", "bank": "../index.html#learn",
    "modes": "../guide.html#tasks", "subjects": "../guide.html#subjects",
    "packs": "../index.html#drill", "review": "../index.html#drill",
    **{name: "../index.html#library" for name in ("books", "textbooks", "sources", "standards", "exams","editions","courses","papers")},
}


def link(url, title):
    return f'<a href="{escape(url)}">{escape(title)}</a>'


def page(title, content, prefix):
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
<title>{escape(title)} · CK12 学习指南</title>
<link rel="stylesheet" href="{prefix}assets/style.css">
<link rel="stylesheet" href="{prefix}assets/reader.css"></head>
<body id="top"><header><div class="wrap bar">
<a class="logo" href="{prefix}index.html">CK<span>12</span> <small>学习桌</small></a>
<nav aria-label="主导航"><a href="{prefix}index.html#learn">自主练习</a>
<a href="{prefix}coach.html">拍题辅导</a><a href="{prefix}index.html#library">资料库</a>
<a class="active" href="{prefix}guide.html">使用指南</a></nav></div></header>
<main class="wrap">{content}</main>
<footer class="wrap line"><a href="{prefix}guide.html">指南目录</a>
<a href="#top">回到顶部 ↑</a><a href="{prefix}index.html">返回学习桌</a></footer>
</body></html>
"""


def target(url, origin):
    """同仓库的网页、文档和资料清单都指向相对路径。"""
    if url.startswith((PAGES, BLOB)):
        url = "../" + url.split(PAGES if url.startswith(PAGES) else BLOB, 1)[1]
        origin = ROOT / "docs"
    parts = urlsplit(url)
    if parts.scheme or parts.netloc or not parts.path:
        return url
    path = (origin / unquote(parts.path)).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError(f"链接越出项目目录 {url}")
    if path == ROOT or path == ROOT / "README.md":
        path = ROOT / "index.html"
    if path == SKILL:
        return "SKILL.html"
    if path in (ROOT/"agent", ROOT/"agent/CK12.md"):
        return "../agent/index.html"
    if path.suffix == ".json":
        return DATA_LINKS[path.stem]
    if path.suffix == ".md":
        return path.stem + ".html"
    href = "../" + quote(path.relative_to(ROOT).as_posix())
    return href + ("?" + parts.query if parts.query else "") + ("#" + parts.fragment if parts.fragment else "")


def arrows(code):
    """将项目中的 Mermaid 有向流程转成按顺序阅读的文字步骤。"""
    labels = {}
    steps = []
    for line in code.strip().splitlines()[1:]:
        # A["做法"] --> B{判断} 或 B -->|分支| C，虚线表示可选操作。
        for name, label in re.findall(r"(\w+)[\[{]([^\]}]+)[\]}]", line):
            labels[name] = label.strip('"')
        line = re.sub(r"[\[{][^\]}]+[\]}]", "", line.strip())
        edge = re.fullmatch(r"(\w+)\s*(?:-->(?:\|([^|]+)\|)?|-\.(.+?)\.->)\s*(\w+)", line)
        if not edge:
            raise ValueError(f"需要补充流程文字转换 {line}")
        start, branch, optional, end = edge.groups()
        condition = f"（{branch or optional}）" if branch or optional else ""
        steps.append(f"{labels[start]}{condition} → **{labels[end]}**")
    return "\n\n" + "\n".join(f"{n}. {s}" for n, s in enumerate(steps, 1)) + "\n\n"


def graph():
    """把原始 JSON 改成学生可以顺着前置目标查找的纸笔自测表。"""
    nodes = dataset("graph")
    names = {n["id"]: n["title"] for n in nodes}
    lines = ["# 知识点与先修关系", "先自己试着回答。遇到困难时，从右栏选一个相关目标复习，再回来重做。"]
    for subject in dataset("subjects"):
        lines.extend(["## " + subject["name"], "", "|学段|目标|试一试|可以先复习|", "|---|---|---|---|"])
        for n in nodes:
            if n["subject"] == subject["code"]:
                prior = "、".join(names[i] for i in n["requires"]) or "从本题开始"
                lines.append("|" + "|".join(s.replace("|", r"\|") for s in
                                           (n["stage"], n["title"], n["probe"], prior)) + "|")
        lines.append("")
    return "\n".join(lines)


def article(source, origin):
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    source = re.sub(r"\A---\n.*?\n---\n", "", source, count=1, flags=re.S)
    source = re.sub(r"```mermaid\n(.*?)```", lambda m: arrows(m[1]), source, flags=re.S)
    tokens = md.parse(source)
    title, sections = "", []
    for i, t in enumerate(tokens):
        if t.type in ("th_open", "td_open") and "style" in t.attrs:
            alignment = t.attrs.pop("style").split(":")[-1]
            t.attrSet("class", f"align-{alignment}")
        if t.type == "heading_open":
            heading = tokens[i+1].content
            if t.tag == "h1":
                title = heading
            if t.tag == "h2":
                anchor = "s" + str(len(sections) + 1)
                t.attrSet("id", anchor)
                sections.append(link("#" + anchor, heading.replace("**", "")))
        for child in t.children or ():
            if child.type in ("link_open", "image"):
                attr = "href" if child.type == "link_open" else "src"
                child.attrSet(attr, target(child.attrGet(attr), origin))
    body = md.renderer.render(tokens, md.options, {})
    body = body.replace("<table>", '<div class="table" tabindex="0"><table>').replace("</table>", "</table></div>")
    toc = "".join(sections)
    sidebar = (f'<aside class="sections"><strong>本页目录</strong>{toc}</aside>' if toc else "")
    return title, page(title, f"""
<p class="crumb"><a href="../guide.html">使用指南</a>　/　{escape(title)}</p>
<div class="reading"><article class="sheet">{body}</article>{sidebar}</div>""", "../")


def guide(titles):
    first = ["conversation", "dialogue", "media", "drill", "gaokao", "api", "dialogues", "peers", "vision", "learning", "privacy", "curriculum", "graph"]
    library = ["courses", "editions", "papers","resources", "textbooks", "exams", "coverage", "kb"]
    groups = [("先看怎么学", first), ("教材与真题", library)]
    content = ["""<div class="lead"><div><span class="flag">使用指南　/　学生自学</span>
<h1>从一道题开始</h1></div></div>
<div class="start"><a href="coach.html"><strong>我有一道题 ↗</strong>遮好姓名和学校，拍照或输入题目，写下第一步。</a>
<a href="index.html#learn"><strong>我想自己练 ↗</strong>选学段和知识点，独立试一题，卡住时看提示。</a>
<a href="index.html#library"><strong>我要找资料 ↗</strong>按学科查教材和历年试卷，核对版本和页码。</a></div>"""]
    sheet = ROOT / "examples" / "CK12 课时任务单 · 一元一次方程.html"
    samples = link("examples/" + quote(sheet.name), "一元一次方程 · 可打印任务单")
    content.append(f'<p class="samples">动手试试　{samples}　{link("examples/fractions.pdf", "分数讲义 · PDF")}</p>')
    remaining = dict(titles)
    for name, keys in groups:
        links = [link("read/" + key + ".html", remaining.pop(key)) for key in keys if key in remaining]
        content.append(f'<h2>{name}</h2><div class="cards">{"".join(links)}</div>')
    for key, name, group in (("subjects", "选一门学科", "subjects"), ("tasks", "选一项任务", "modes")):
        links = []
        for item in dataset(group):
            stem = "CK12-" + item["code"]
            remaining.pop(stem)
            links.append(link("read/" + stem + ".html", item["name"]))
        content.append(f'<h2 id="{key}">{name}</h2><div class="cards compact">{"".join(links)}</div>')
    links = "".join(link("read/" + stem + ".html", title) for stem, title in remaining.items())
    content.append(f'<h2>设置和使用说明</h2><div class="cards">{links}</div>')
    return page("从一道题开始", "\n".join(content), "")


class Links(HTMLParser):
    """发布前检查生成的页面。只检查站内可离线访问的链接。"""

    def __init__(self, path):
        super().__init__()
        self.path = path

    def handle_starttag(self, tag, attrs):
        for attr, url in attrs:
            if attr not in {"href", "src"} or not url:
                continue
            u = urlsplit(url)
            if u.scheme or u.netloc:
                continue
            dest = (self.path.parent / unquote(u.path)).resolve() if u.path else self.path
            if (not dest.is_relative_to(ROOT) or not dest.is_file()
                    or dest.suffix in {".md", ".json"}):
                raise ValueError(f"{self.path.name} 的本地链接不可阅读 {url}")
            if u.fragment and dest.suffix == ".html":
                if f'id="{unquote(u.fragment)}"' not in dest.read_text(encoding="utf-8"):
                    raise ValueError(f"{self.path.name} 的页内链接未找到 {url}")


def main():
    READ.mkdir(exist_ok=True)
    sources = [SKILL / "SKILL.md", *sorted((ROOT / "docs").glob("*.md")),
               *sorted((SKILL / "references").glob("*.md"))]
    titles = {}
    for path in [*sources, ROOT / "data" / "graph.json"]:
        if path.stem in titles:
            raise ValueError(f"阅读页重名 {path}")
        source = graph() if path.suffix == ".json" else path.read_text(encoding="utf-8-sig")
        title, html = article(source, path.parent)
        if not title:
            raise ValueError(f"缺少标题 {path}")
        titles[path.stem] = title
        (READ / (path.stem + ".html")).write_text(html, encoding="utf-8", newline="\n")
    (ROOT / "guide.html").write_text(guide(titles), encoding="utf-8", newline="\n")
    for page_path in [ROOT / "guide.html", *(READ / (stem + ".html") for stem in titles)]:
        Links(page_path).feed(page_path.read_text(encoding="utf-8"))
    print(f"已生成指南及 {len(titles)} 个阅读页")


if __name__ == "__main__":
    main()
