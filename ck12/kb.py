"""CK12 个人教材库。只有明确输入 HTTPS 直链时才联网。"""

import argparse
import hashlib
import heapq
import http.client
import io
import ipaddress
import json
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import ssl
import subprocess
import sys
import tempfile
from contextlib import closing, contextmanager
from urllib.parse import urlsplit, unquote


PROJECT = Path(__file__).resolve().parents[1]
MAX_BYTES = 256 * 1024 * 1024
SCHEMA = """
CREATE TABLE IF NOT EXISTS assets(
    sha TEXT PRIMARY KEY, count INTEGER, missing INTEGER, toc TEXT);
CREATE TABLE IF NOT EXISTS revisions(
    rev INTEGER PRIMARY KEY, book TEXT, title TEXT, edition TEXT, sha TEXT,
    first INTEGER, imported TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(book, title, edition, sha, first));
CREATE TABLE IF NOT EXISTS origins(
    rev INTEGER, source TEXT, locator TEXT, PRIMARY KEY(rev, source, locator));
CREATE TABLE IF NOT EXISTS pages(
    sha TEXT, page INTEGER, body TEXT, method TEXT, PRIMARY KEY(sha,page));
"""


def sources(path=None):
    if path is None:
        from .catalog import records as read_catalog
        return read_catalog()
    paths = [path]
    records = []
    for source in paths:
        records.extend(json.loads(source.read_text(encoding="utf-8-sig")))
    index = {str(row["id"]): row for row in records}
    if len(index) != len(records):
        raise ValueError("来源 id 重复，请先修正来源清单")
    return index


def discover(args):
    matches = 0
    for row in sources(args.sources).values():
        content = " ".join(map(str, row.values())).casefold()
        if all(word.casefold() in content for word in args.query):
            print(f"[{row['id']}] {row['title']}  {row['url']}")
            print("  ", row.get("rights", "许可待核"), row.get("note", ""))
            matches += 1
    print(f"符合条件的来源共 {matches} 条。请到原网站核实适用版本和许可。")


def open_library(root):
    if root == PROJECT or PROJECT in root.parents:
        raise ValueError("请把私有知识库放在仓库外")
    for entry in (root / "pdf", root / "index.sqlite3"):
        if entry.resolve() != entry:
            raise ValueError("知识库文件不可链接到其他路径")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    (root / "pdf").mkdir(mode=0o700, exist_ok=True)
    db = sqlite3.connect(root / "index.sqlite3")
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


@contextmanager
def download(url):
    """只连接用户给出的公开 HTTPS 资源，不发送账号信息，不跟随重定向。"""
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or parts.port not in (None, 443)
            or parts.username is not None or parts.query or parts.fragment
            or not parts.path.lower().endswith(".pdf") or not url.isascii()):
        raise ValueError("仅接受无账号、无参数的 HTTPS PDF 直链。其他资料请按平台许可手动下载")
    host = parts.hostname
    addrs = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    ips = [ipaddress.ip_address(row[4][0]) for row in addrs]
    if not ips or any(not ip.is_global or ip.is_multicast for ip in ips):
        raise ValueError("仅允许公网地址")
    # 使用已检查的地址连接，证书和 SNI 仍按原域名验证。
    tls = ssl.create_default_context()
    with closing(http.client.HTTPSConnection(host, timeout=30, context=tls)) as conn:
        with socket.create_connection((str(ips[0]), 443), timeout=30) as raw:
            conn.sock = tls.wrap_socket(raw, server_hostname=host)
            conn.request("GET", parts.path, headers={"Accept": "application/pdf"})
            with conn.getresponse() as response:
                if response.status != 200:
                    raise ValueError(f"下载返回 HTTP {response.status}。请通过官方页面核实访问许可")
                yield response


def pdf_path(root, sha):
    if not re.fullmatch("[0-9a-f]{64}", sha):
        raise ValueError("索引标识损坏")
    return root / "pdf" / (sha + ".pdf")


def check_file(root, sha):
    path = pdf_path(root, sha)
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024**2), b""):
            digest.update(chunk)
    if digest.hexdigest() != sha:
        raise ValueError(f"本地原书校验失败，暂停引用 {sha[:12]}")
    return path


def save_pdf(root, stream):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        path = Path(tmp) / "download.part"
        digest = hashlib.sha256()
        with path.open("wb") as out:
            for chunk in iter(lambda: stream.read(1024**2), b""):
                if out.tell() == 0 and not chunk.startswith(b"%PDF-"):
                    raise ValueError("文件缺少 PDF 标识，请核实文件格式")
                if out.tell() + len(chunk) > MAX_BYTES:
                    raise ValueError("单份资料超过 256 MiB")
                digest.update(chunk)
                out.write(chunk)
            if not out.tell():
                raise ValueError("文件为空")
        sha = digest.hexdigest()
        target = pdf_path(root, sha)
        if target.exists():
            check_file(root, sha)
        else:
            # 登记为新版前先检查页数和加密状态，避免无效文件掩盖已入库的版本。
            reader_for(path)
            path.replace(target)
        return sha


def register(db, sha, *, book, title, edition, first, source, locator):
    with db:
        db.execute("INSERT OR IGNORE INTO assets(sha) VALUES(?)", (sha,))
        values = (book, title, edition, sha, first)
        added = db.execute(
            "INSERT OR IGNORE INTO revisions(book,title,edition,sha,first) VALUES(?,?,?,?,?)",
            values).rowcount
        rev = db.execute(
            "SELECT rev FROM revisions WHERE book=? AND title=? AND edition=? AND sha=? AND first=?",
            values).fetchone()[0]
        db.execute("INSERT OR IGNORE INTO origins VALUES(?,?,?)", (rev, source, locator))
    print("已登记" if added else "重复，沿用", f"v{rev} 《{title}》 {edition}  {sha[:12]}")
    return rev


def fetch(db, args):
    if not args.authorized:
        raise ValueError("确认许可允许下载、保存和本地索引后，再添加 --authorized")
    if args.source_id and args.source_id not in sources(args.sources):
        raise ValueError("未找到该来源，请先用 discover 核对来源 id")
    files = []
    for name in args.inputs:
        if "://" in name:
            files.append(name)
            continue
        path = Path(name).expanduser()
        if path.is_dir():
            paths = sorted(p for p in path.rglob("*") if p.suffix.lower() == ".pdf"
                           and p.is_file() and not p.is_symlink() and args.root not in p.resolve().parents)
            if not paths:
                raise ValueError(f"目录没有可导入的 PDF 文件 {path.name}")
            files.extend(paths)
        else:
            files.append(path)
    if len(files) > 1 and (args.book_id or args.title):
        raise ValueError("--book-id 和 --title 只能用于单文件，以免将多本资料合并")
    if args.printed_first < 0:
        raise ValueError("印刷第 1 页对应的 PDF 页序应为正数，未知时留空")
    failed = 0
    for i, item in enumerate(files, 1):
        try:
            if isinstance(item, Path):
                locator = item.name
                title = args.title or item.stem
                incoming = item.open("rb")
            else:
                locator = item
                title = args.title or Path(unquote(urlsplit(item).path)).stem
                incoming = download(item)
            with incoming as stream:
                sha = save_pdf(args.root, stream)
            # 缺少书号时按内容独立入库，避免同名卷互相遮蔽。
            register(db, sha, book=args.book_id or sha, title=title, edition=args.edition,
                     first=args.printed_first, source=args.source_id, locator=locator)
        except Exception as exc:
            failed += 1
            print(f"第 {i} 个导入项失败，{exc}", file=sys.stderr)
    if failed:
        raise ValueError(f"{failed} 份资料未入库。其余成功登记的资料可继续索引")


def reader_for(path):
    from pypdf import PdfReader
    reader = PdfReader(path)
    if reader.is_encrypted:
        raise ValueError("不处理加密 PDF，请使用授权的未加密文件")
    if not 1 <= len(reader.pages) <= 3000:
        raise ValueError("单个文件仅支持 1 至 3000 页")
    return reader


def outline(reader):
    def flatten(items, level=1):
        for item in items:
            if isinstance(item, list):
                yield from flatten(item, level + 1)
            else:
                n = reader.get_destination_page_number(item)
                if n is not None and 0 <= n < len(reader.pages):
                    yield [level, n + 1, str(item.title)]
    return json.dumps(list(flatten(reader.outline)), ensure_ascii=False)


def ocr_page(path, index):
    import pypdfium2
    executable = shutil.which("tesseract")
    if not executable:
        raise ValueError("缺少本机 Tesseract，无法核验 OCR")
    with pypdfium2.PdfDocument(path) as pdf:
        page = pdf[index]
        scale = min(3.0, 3500 / max(page.get_size()))
        image = io.BytesIO()
        page.render(scale=scale).to_pil().save(image, format="PNG")
    result = subprocess.run([executable, "stdin", "stdout", "-l", "chi_sim+eng"],
                            input=image.getvalue(), capture_output=True, timeout=90, check=True)
    return result.stdout.decode("utf-8").strip()


def index_asset(db, root, sha, ocr):
    path = check_file(root, sha)
    reader = reader_for(path)
    missing = 0
    with db:
        for num, page in enumerate(reader.pages, 1):
            text = clean_text(page.extract_text())
            method = "文字层"
            if ocr and len(text) < 12:
                if ocr == "windows":
                    from .winocr import page as read_page
                elif ocr == "rapid":
                    from .recognition import page as read_page
                else:
                    read_page = ocr_page
                extracted = read_page(path, num - 1)
                if len(extracted) > len(text):
                    text, method = extracted, {"rapid":"RapidOCR","windows":"WindowsOCR"}.get(ocr, "OCR")
            if len(text) < 12:
                missing += 1
            db.execute("INSERT OR REPLACE INTO pages VALUES(?,?,?,?)", (sha, num, text, method))
        db.execute("UPDATE assets SET count=?, missing=?, toc=? WHERE sha=?",
                   (len(reader.pages), missing, outline(reader), sha))
    print(f"{sha[:12]} · 已索引 {len(reader.pages)} 页，文字稀少或待识别 {missing} 页")


def build(db, args):
    if args.ocr and not shutil.which("tesseract"):
        raise ValueError("请先安装 Tesseract 与 chi_sim、eng 语言包，并设置 PATH")
    assets = db.execute("SELECT * FROM assets WHERE count IS NULL OR (missing>0 AND ?) OR ?",
                        (bool(args.ocr or args.rapid or args.windows), args.rebuild)).fetchall()
    failed = 0
    for row in assets:
        try:
            index_asset(db, args.root, row["sha"], "windows" if args.windows else "rapid" if args.rapid else args.ocr)
        except Exception as exc:
            # 单本异常回滚本书的页记录，其余已授权文件继续。
            print(f"{row['sha'][:12]} 索引失败，{exc}", file=sys.stderr)
            failed += 1
    if failed:
        raise ValueError(f"{failed} 个文件索引失败，请核对原书和依赖")
    if not assets:
        print("没有新增待索引文件")


def catalog(db):
    for row in db.execute("SELECT * FROM revisions JOIN assets USING(sha) ORDER BY rev"):
        count = row["count"]
        state = f"{count} 页，文字稀少 {row['missing']} 页" if count else "待索引"
        print(f"v{row['rev']} 《{row['title']}》 {row['edition']}  {state}  {row['imported']} UTC")
        print(f"  书号 {row['book']}  pdf/{row['sha']}.pdf")
        for origin in db.execute("SELECT * FROM origins WHERE rev=?", (row["rev"],)):
            print("  来源", origin["source"], origin["locator"])
        for level, page, name in json.loads(row["toc"] or "[]"):
            print("  " * level + f"PDF {page}  {name}")


def clean_text(text):
    """部分数学字体被拆成 UTF-16 代理项，保留完整字符，标出孤立代理项。"""
    return text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace").strip()


def confirmed_text(path, row):
    """对照原书重新抽取，不把本地索引本身当成引用依据。"""
    if row["method"] == "WindowsOCR":
        from .winocr import page
        return page(path, row["page"] - 1)
    if row["method"] == "RapidOCR":
        from .recognition import page
        return page(path, row["page"] - 1)
    if row["method"] == "OCR":
        return ocr_page(path, row["page"] - 1)
    return clean_text(reader_for(path).pages[row["page"] - 1].extract_text())


def label(db, row):
    page = row["page"]
    first = row["first"]
    printed = f"，印刷约第 {page-first+1} 页" if first and page >= first else ""
    status = "OCR 转写待人工核图" if row["method"].endswith("OCR") else "文字层复核通过"
    toc = db.execute("SELECT toc FROM assets WHERE sha=?", (row["sha"],)).fetchone()[0]
    section = ""
    for _, num, heading in json.loads(toc):
        if num <= page:
            section = f" · 参考书签「{heading}」"
    return (f"《{row['title']}》{row['edition']} v{row['rev']} · PDF 第 {page} 页"
            f"{printed}{section} · {status}\n库内定位  pdf/{row['sha']}.pdf#page={page}")


def verify(db, args):
    row = db.execute("""SELECT * FROM revisions JOIN pages USING(sha)
                        WHERE rev=? AND page=?""", (args.revision, args.page)).fetchone()
    if not row or not args.quote.strip():
        raise ValueError("版次、页码或引文无效")
    path = check_file(args.root, row["sha"])
    if args.quote not in confirmed_text(path, row):
        raise ValueError("该版该页找不到连续原文，请对照原书，不引用")
    print(label(db, row))


def rank(page, query):
    text = page["body"].lower()
    full = text.find(query)
    if full >= 0:
        return 2.0, full
    terms = set(re.findall(r"(?=([\u3400-\u9fff]{2}))|([a-z0-9]+)", query))
    matches = [text.find(a or b) for a, b in terms if (a or b) in text]
    if not matches or len(matches) * 3 < len(terms):
        return 0.0, -1
    return len(matches) / len(terms), min(matches)


def ask(db, args):
    query = args.question.strip().lower()
    if not query or not 1 <= args.limit <= 10:
        raise ValueError("请输入检索词，条数须在 1 到 10 之间")
    sql = """SELECT * FROM revisions JOIN pages USING(sha)
             WHERE (book=? OR ? IS NULL) AND
             (rev=? OR (? IS NULL AND rev IN (SELECT MAX(rev) FROM revisions GROUP BY book)))"""
    rows = db.execute(sql, (args.book_id, args.book_id, args.revision, args.revision))

    def candidates():
        seen = set()
        for row in rows:
            key = (row["sha"], row["page"])
            if key not in seen:
                seen.add(key)
                score, pos = rank(row, query)
                if score:
                    yield score, pos, row

    best = heapq.nlargest(args.limit, candidates(), key=lambda match: match[0])
    if not best:
        print("未找到可靠页码。请确认版次和索引状态，改用关键词，或提供已脱敏原页。")
        return
    print("以下是候选证据。请核对上下文、符号和图表，再说说自己的理解。")
    for score, pos, row in best:
        path = check_file(args.root, row["sha"])
        body = confirmed_text(path, row)
        if not body or row["body"] != body:
            raise ValueError("页面复核不一致，请核图并执行 pdf-to-kb --rebuild")
        start = max(0, pos - 24)
        print(label(db, row), "原词命中" if score == 2 else "部分词命中")
        print(body[start:start+96])


def sample():
    """生成原创两页讲义，供离线安装验收。"""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.pdfgen.canvas import Canvas
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    out = io.BytesIO()
    c = Canvas(out, pagesize=(500, 450), invariant=True)
    c.setTitle("CK12 分数的意义")
    c.setAuthor("CK12")
    for page, heading, parts, explanation, prompt in [
        (1, "先看每份是否一样大", 4, "把一张纸平均分成四份，涂色的一份占整张纸的四分之一。",
         "如果有一份比其他三份宽，还能这样说吗？"),
        (2, "分数与整体", 8, "用分数表示涂色部分前，要先说明把什么看作一个整体。",
         "把两页的纸条看作同样长，哪一页涂色更长？说说理由。"),
    ]:
        key = str(page)
        c.bookmarkPage(key)
        c.addOutlineEntry(heading, key)
        c.setFillColorRGB(0.00, 0.35, 0.36)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, 405, "CK12    /    0" + key)
        c.setFillColorRGB(0.09, 0.16, 0.27)
        c.setFont("STSong-Light", 24)
        c.drawString(40, 358, heading)
        c.setFont("STSong-Light", 14)
        c.drawString(40, 308, explanation)
        c.setStrokeColorRGB(0.09, 0.27, 0.35)
        for part in range(parts):
            c.setFillColorRGB(*((0.07, 0.60, 0.54) if part == 0 else (0.93, 0.97, 0.96)))
            c.rect(40 + part * 416 / parts, 210, 416 / parts, 54, fill=1)
        c.setFillColorRGB(0.09, 0.16, 0.27)
        c.drawString(40, 158, prompt)
        c.setLineWidth(0.4)
        for y in (112, 76):
            c.line(40, y, 456, y)
        c.setFont("STSong-Light", 10)
        c.drawString(40, 27, "原创演示讲义    /    小学数学")
        c.drawRightString(455, 27, key)
        c.showPage()
    c.save()
    out.seek(0)
    return out


def demo(db, args):
    sha = save_pdf(args.root, sample())
    register(db, sha, book="ck12-demo", title="分数的意义", edition="原创演示版",
             first=1, source="CK12", locator="demo")
    index_asset(db, args.root, sha, False)
    print("请在同一知识库运行 ask-kb 分数 --book-id ck12-demo")


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path.home() / ".ck12" / "library",
                   help="仓库外的私有目录")
    p.add_argument("--sources", type=Path,
                   help="指定单个来源清单 JSON，默认检索内置来源和书目")
    commands = p.add_subparsers(dest="command", required=True)
    search = commands.add_parser("discover", help="筛选来源目录，不联网")
    search.add_argument("query", nargs="*")
    commands.add_parser("demo", help="生成原创演示讲义并索引")
    fetch_cmd = commands.add_parser("fetch-pdf", help="导入有权保存和索引的资料")
    fetch_cmd.add_argument("inputs", nargs="+", help="PDF 文件、目录或公开 HTTPS PDF 直链")
    fetch_cmd.add_argument("--authorized", action="store_true", help="确认已取得必要授权")
    fetch_cmd.add_argument("--source-id", default="", help="来源清单 id")
    fetch_cmd.add_argument("--book-id", help="跨版本共用的书号，单文件适用")
    fetch_cmd.add_argument("--title", help="书名或卷名，单文件适用")
    fetch_cmd.add_argument("--edition", default="版次待核")
    fetch_cmd.add_argument("--printed-first", type=int, default=0, help="印刷第一页对应的 PDF 页序")
    build_cmd = commands.add_parser("pdf-to-kb", help="建立或增量更新索引")
    engines = build_cmd.add_mutually_exclusive_group()
    engines.add_argument("--ocr", action="store_true", help="对少于 12 字符的页面尝试 Tesseract")
    engines.add_argument("--rapid", action="store_true", help="对少于 12 字符的页面使用 RapidOCR")
    engines.add_argument("--windows", action="store_true", help="使用本机 Windows 中文识别包")
    build_cmd.add_argument("--rebuild", action="store_true", help="重建所有索引")
    commands.add_parser("catalog", help="查看版本、来源、书签与文件名")
    ask_cmd = commands.add_parser("ask-kb", help="检索并复核页码和证据片段")
    ask_cmd.add_argument("question", help="短语或问题")
    ask_cmd.add_argument("--book-id")
    ask_cmd.add_argument("--revision", type=int, help="指定 catalog 中 v 后的数字")
    ask_cmd.add_argument("--limit", type=int, default=3)
    verify_cmd = commands.add_parser("verify", help="对照指定版本、PDF 页序和引文")
    verify_cmd.add_argument("revision", type=int)
    verify_cmd.add_argument("page", type=int)
    verify_cmd.add_argument("quote")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "discover":
            discover(args)
        else:
            args.root = args.root.expanduser().resolve()
            actions = {"demo": demo, "fetch-pdf": fetch, "pdf-to-kb": build,
                       "ask-kb": ask, "verify": verify}
            with closing(open_library(args.root)) as db:
                if args.command == "catalog":
                    catalog(db)
                else:
                    actions[args.command](db, args)
    except Exception as exc:
        print(f"知识库操作未完成，{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
