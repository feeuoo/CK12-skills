"""Generate portable conversation instructions from the installed skill's single source."""
from html import escape

from . import SKILL

BOUNDARY = "## 仅在需要时查资料"
EXAM_PATTERN = (r"正在(?:参加)?(?:正式)?考试|正式考试中|正在(?:参加)?(?:月考|中考|高考|期[中末]考)"
                r"|(?:现在|这场|^|[，。！])(?:月考|中考|高考|期[中末]考|考试)(?:试)?(?:时间)?"
                r"(?:还|只)?剩(?:下)?[零一二三四五六七八九十两百0-9]+(?:分钟|秒)(?!开考|开始)")


def prompt():
    body=(SKILL/"SKILL.md").read_text(encoding="utf8").split("---",2)[-1]
    if body.count(BOUNDARY)!=1:
        raise ValueError("请标明对话版与本地资源的分界")
    return body.split(BOUNDARY,1)[0].strip()


def render(root,write):
    text=prompt()
    write(root/"agent/CK12.md",text)
    write(root/"agent/index.html",'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; script-src 'self'; base-uri 'none'; form-action 'none'">
<title>把 CK12 带到对话里</title><link rel="stylesheet" href="../assets/style.css">
<script defer src="copy.js"></script></head><body>
<header><div class="wrap bar"><a class="logo" href="../index.html">CK<span>12</span> <small>学习伙伴</small></a>
<nav><a href="../read/conversation.html">对话入门</a><a href="../guide.html">学科指南</a></nav></div></header>
<main class="wrap"><div class="lead"><h1>把 CK12 带到对话里</h1></div><div class="grid">
<article class="sheet"><h2>普通 Kimi 聊天或其他 AI</h2>
<p>第一次把这份指引贴到对话开头，接着直接说你想问的事。也可以把文件作为附件发给支持读文件的 AI，告诉它“请按这份指引陪我学习”。换到新对话时可能需要再发一次。</p>
<div class="line"><button id="copyAgent">复制对话指引</button><a href="CK12.md" download>下载单文件指南</a></div>
<p role="status" id="copied"></p><label for="agentText">查看或手动复制</label>
<textarea id="agentText" readonly rows="12">'''+escape(text)+'''</textarea></article>
<aside><div class="side"><h2>已经装好技能？</h2><p>直接发问题就行。想指定使用 CK12，可在 Codex 中选 <code>$ck12</code>，Kimi Code CLI 用 <code>/skill:ck12</code>。</p></div>
<div class="side"><h2>这也算一个好问题</h2><p>“负负得正，那 −3−2 怎么还负啊？”</p>
<p>−3−2 是从 −3 再往左走两格，到 −5。换成 −3−(−2)，减去一个负数才会往右走两格，到 −1。</p></div></aside></div>
<footer>这页只提供指引，不收集问题。发题图前遮住姓名、学校等个人信息。小学使用 AI 请家长或老师陪同。</footer></main></body></html>''')
