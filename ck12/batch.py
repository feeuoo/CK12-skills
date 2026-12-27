"""按带来源和授权依据的清单，批量登记本地 PDF、建索引或续跑。"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import re
import argparse
import sqlite3
import time
from contextlib import closing
from . import kb


def extract(path, mode):
    reader = kb.reader_for(path)
    pages = []
    for number, sheet in enumerate(reader.pages,1):
        try:
            text = kb.clean_text(sheet.extract_text())
        except (ValueError,KeyError,IndexError,TypeError):
            text = ""
        method = "文字层"
        if mode != "text" and (len(text.strip()) < 24 or text.count("/G")>4 or text.count("�")>5):
            if mode == "windows":
                from .winocr import page
                mark = "WindowsOCR"
            elif mode == "rapid":
                from .recognition import page
                mark = "RapidOCR"
            else:
                page,mark = kb.ocr_page,"OCR"
            value = page(path,number-1)
            if len(value)>len(text) or (len(value)>15 and (text.count("/G")>4 or text.count("�")>5)):
                text,method=value,mark
        pages.append((number,text,method))
    return pages,kb.outline(reader)


def eligible(row):
    return (row.get("access")=="local" and row.get("basis","").startswith("https://")
            and bool(row.get("scope")) and re.fullmatch("[a-zA-Z0-9_-]+",row["id"]))


def ingest(root, rows, folder, engine, jobs, authorized, refresh=False):
    if not authorized:
        raise ValueError("请先确认每项许可适用于个人下载、保存和本地检索，再加 --authorized")
    failed=0
    with closing(kb.open_library(root)) as db, ProcessPoolExecutor(max_workers=jobs) as executor:
        tasks={}
        seen=set()
        for r in rows:
            key=r["id"]
            try:
                if not eligible(r):
                    raise ValueError("非可导入来源")
                url=r["url"]
                source=folder/(key+".pdf") if folder else None
                if source is not None:
                    if source.is_symlink() or source.resolve().parent!=folder or not source.is_file():
                        raise ValueError("缺少同编号 PDF 或文件路径无效")
                    stream=source.open("rb")
                else:
                    prior=db.execute("SELECT sha,edition FROM revisions WHERE book=? ORDER BY rev DESC LIMIT 1",(key,)).fetchone()
                    if (prior and not refresh and prior["edition"]==str(r["year"])
                            and r.get("sha256")==prior["sha"]):
                        stream=kb.check_file(root,prior["sha"]).open("rb")
                    else:
                        if not url.lower().endswith(".pdf"):
                            raise ValueError("需按来源页面手动下载并以本地文件导入")
                        time.sleep(1)
                        stream=kb.download(url)
                with stream as incoming:
                    sha=kb.save_pdf(root,incoming)
                if r.get("sha256") and r["sha256"]!=sha:
                    raise ValueError("文件指纹与清单不符，请核实新版")
                kb.register(db,sha,book=key,title=r["title"],edition=str(r["year"]),first=int(r.get("printed_first") or 0),
                            source=key,locator=url)
                if sha in seen:
                    continue
                seen.add(sha)
                prior=db.execute("SELECT count,missing FROM assets WHERE sha=?",(sha,)).fetchone()
                short=db.execute("SELECT 1 FROM pages WHERE sha=? AND method='文字层' AND (length(body)<24 OR instr(body,'/G')>0 OR instr(body,'�')>0) LIMIT 1",(sha,)).fetchone()
                if prior["count"] and not refresh and (engine=="text" or (not prior["missing"] and not short)):
                    continue
                tasks[executor.submit(extract,kb.check_file(root,sha),engine)]=(key,sha)
            except Exception as exc:
                failed+=1
                print(f"{key} 导入失败 {exc}",flush=True)
        for task in as_completed(tasks):
            key,sha=tasks[task]
            try:
                pages,toc=task.result()
                missing=sum(len(text)<12 for _,text,_ in pages)
                with db:
                    db.execute("DELETE FROM pages WHERE sha=?",(sha,))
                    db.executemany("INSERT INTO pages VALUES(?,?,?,?)",[(sha,*p) for p in pages])
                    db.execute("UPDATE assets SET count=?,missing=?,toc=? WHERE sha=?",
                               (len(pages),missing,toc,sha))
                print(f"{key} 已入库 {len(pages)} 页，短页 {missing}",flush=True)
            except Exception as exc:
                failed+=1
                print(f"{key} 索引失败 {exc}",flush=True)
    return failed


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path.home()/".ck12/library")
    parser.add_argument("--sources",type=Path)
    parser.add_argument("--folder",type=Path,help="存放 来源编号.pdf 的目录")
    parser.add_argument("--ids",nargs="+")
    parser.add_argument("--engine",choices=["text","windows","rapid","tesseract"],default="text")
    parser.add_argument("--jobs",type=int,choices=range(1,5),default=1)
    parser.add_argument("--refresh",action="store_true")
    parser.add_argument("--authorized",action="store_true")
    args=parser.parse_args()
    index=kb.sources(args.sources)
    wanted=list(dict.fromkeys(args.ids)) if args.ids else [k for k,r in index.items() if eligible(r)]
    if any(k not in index or not eligible(index[k]) for k in wanted):
        parser.error("包含未登记或只允许查看的条目")
    if not wanted:
        parser.error("当前清单没有适用项目")
    rows=[index[k] for k in wanted]
    if not args.authorized:
        for row in rows:
            print(row["id"],row["title"],row["basis"],row["scope"])
        print("预览完成。未下载或写入。")
        return
    if not args.folder and not args.ids:
        parser.error("联网操作请用 --ids 明确列出核过许可的直链编号")
    failures=ingest(args.root.expanduser().resolve(),rows,
                    args.folder.resolve() if args.folder else None,
                    args.engine,args.jobs,args.authorized,args.refresh)
    if failures:
        raise SystemExit(f"未完成 {failures} 项，请检查日志后重试")


if __name__=="__main__":
    main()
