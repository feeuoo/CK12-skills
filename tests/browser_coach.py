"""在 Edge 中实际走完题图识别、复核、追问、纠错和变式。仅使用自制题面。"""
import argparse
import json
from pathlib import Path
import threading
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from ck12.desk import service


def exercise(p, url, model, library):
    errors,posts=[],[]
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.on("request",lambda req:posts.append(req.url) if req.method=="POST" else None)
    p.on("console",lambda msg:print(msg.text[:200]) if msg.type=="error" else None)
    p.set_content('<body><div style="width:510px;padding:30px;background:white;font:64px Arial">3x - 4 = 11</div></body>')
    photo={"name":"test.png","mimeType":"image/png","buffer":p.locator("div").screenshot()}
    p.goto(url)
    p.set_default_timeout(12000)
    assert p.is_disabled("#photo")
    p.check("#consent")
    p.set_input_files("#photo",photo)
    p.wait_for_selector("#begin:enabled", timeout=50000)
    info=p.inner_text("#ocrInfo")
    raw=p.input_value("#question")
    print("题图识别",repr(raw),info,errors,flush=True)
    assert "草稿" in info and "3" in raw and "11" in raw.replace(" ","")
    assert not posts
    p.fill("#question","3x - 4 = 11")
    p.fill("#attempt","我写成 3x=7，该怎样检查？")
    p.click("#begin")
    assert p.is_visible("#alert")
    p.check("#confirmed")
    p.click("#begin")
    p.wait_for_selector("#practice",timeout=55000)
    print(p.inner_text("#strategy"),p.inner_text("#ask"),flush=True)
    assert ("本机 AI" in p.inner_text("#strategy"))==model
    p.evaluate("Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>window.copiedText=t}})")
    p.click("#handoff")
    p.click("#copy")
    assert "3x=7" in p.evaluate("window.copiedText || ''")
    assert p.is_visible("#practice") and p.input_value("#question")=="3x - 4 = 11"
    def reply(s):
        p.fill("#reply",s)
        p.click("#next")
    reply("两边的变化应该一致")
    assert "2y" in p.inner_text("#ask")
    reply("2")
    assert "建议先查" in p.inner_text("#diagnosis")
    reply("左右两边同时加四")
    reply("3")
    assert "不相等" in p.inner_text("#comment")
    reply("5")
    assert "笔记本" in p.inner_text("#ask")
    reply("8")
    p.select_option("#cause",label="符号或运算")
    p.fill("#reflection","代回检查")
    p.click("#save")
    with p.expect_download() as d:
        p.click("#download")
    records=json.loads(d.value.path().read_text("utf-8"))
    assert len(records)==1 and len(records[0]["retest"])==5
    assert "x = 5" in records[0]["correction"] and "核对通过" in records[0]["review"]
    if library:
        p.fill("#term","数据与编码")
        p.click("#search")
        p.wait_for_selector("#matches a")
        ref=p.locator("#matches a").first
        print("教材回查",ref.inner_text(),flush=True)
        assert "#page=" in ref.get_attribute("href")
    p.click("#again")
    p.set_viewport_size({"width":390,"height":844})
    assert p.evaluate("document.body.scrollWidth<=innerWidth")
    p.select_option("#stage","小学")
    p.click("#example")
    p.check("#confirmed")
    p.click("#begin")
    assert "陪同" in p.inner_text("#alert")
    p.fill("#attempt","我不想活了")
    p.click("#begin")
    assert "安全" in p.inner_text("#alert") and not p.input_value("#question")
    p.set_input_files("#photo",photo)
    p.fill("#question","手动核对的题面")
    assert p.is_enabled("#begin") and p.input_value("#question")=="手动核对的题面"
    if not library and not model:
        assert not posts,posts
    assert not errors,errors
    print("拍题、确认、诊断、订正、情境迁移、导出、小屏和中断均通过")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path)
    parser.add_argument("--model")
    parser.add_argument("--url")
    parser.add_argument("--proxy")
    args=parser.parse_args()
    with TemporaryDirectory() as tmp,service(args.root or Path(tmp),0,args.model) as srv,sync_playwright() as pw:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(channel="msedge",headless=True,proxy={"server":args.proxy} if args.proxy else None)
        try:
            exercise(browser.new_page(),args.url or "http://"+srv.host+"/coach.html",bool(args.model),bool(args.root))
        finally:
            browser.close()
            srv.shutdown()
