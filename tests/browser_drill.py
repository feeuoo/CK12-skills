"""Run with Playwright and Edge. No real API keys or student content."""
import argparse
from pathlib import Path
import threading
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect
from ck12 import ROOT, dataset
from ck12.desk import service


def exercise(page, url, tmp, cached, live):
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.set_default_timeout(15000)
    page.goto(url+"#drill", wait_until="domcontentloaded")
    expect(page.locator("#dStem")).to_contain_text("7900")
    assert page.is_hidden("#dSource")
    page.fill("#dAnswer","4")
    page.click("#dCheck")
    assert "不同" in page.inner_text("#dResult")
    assert "#page=12" in page.get_attribute("#dSource","href")
    page.click("#dSolution summary")
    assert "1000" in page.inner_text("#dAnalysis")
    page.select_option("#dCause","概念")
    page.click("#dSave")
    page.click("#dSwitch")
    assert "69610" in page.inner_text("#dStem")
    page.click('nav a[href="#log"]')
    assert "概念" in page.inner_text("#drillLog")
    page.click("#drillLog button:first-of-type")
    assert not page.input_value("#dAnswer") and not page.inner_text("#dKey")
    page.fill("#dAnswer","3")
    page.click("#dCheck")
    assert "一致" in page.inner_text("#dResult")
    page.select_option("#dTopic","科学记数法")
    assert page.locator("#dItem option").count()==4
    assert "4 / 5" in page.inner_text("#dFreq")
    page.select_option("#dKind","exam")
    page.select_option("#dPack","g2026-beijing")
    if not cached:
        page.set_input_files("#dFile",dict(name="bad.tex",mimeType="text/plain",buffer=b"bad"))
        expect(page.locator("#dStatus")).to_contain_text("不匹配")
        if live:
            page.click("#dFetch")
        else:
            return
    expect(page.locator("#dWork")).to_be_visible(timeout=30000)
    assert page.locator("#dStem math").count()>0, page.inner_text("#dStem")
    page.locator("#dOptions button").nth(1).click()
    page.click("#dCheck")
    assert "一致" in page.inner_text("#dResult")
    page.click("#dAI")
    assert "集合" in page.input_value("#aiDraft") and "M=" not in page.input_value("#aiDraft")
    page.click("#aiClose")
    if cached:
        for i,p in enumerate(dataset("packs")):
            if i%10==0:
                print("Reading pack",i+1,p["id"],flush=True)
            kind="practice" if p["kind"]=="练" else "exam"
            page.evaluate("""([kind,stage,code,pack])=>{
              for(const [id,v] of Object.entries({dKind:kind,dStage:stage,dCode:code,dPack:pack})){
                const el=document.getElementById(id);
                if(el.value===v)continue;
                el.value=v;
                if(el.value!==v)throw Error(id+" "+v);
                el.dispatchEvent(new Event("change",{bubbles:true}));
              }
            }""",[kind,p["stage"],p["code"],p["id"]])
            page.wait_for_selector("#dWork", timeout=30000)
            assert page.input_value("#dPack")==p["id"]
            assert page.text_content("#dStem").strip() and page.is_hidden("#dFeedback")
        print("Verified all 104 study packs from the local cache.")
    page.select_option("#dKind","practice")
    page.select_option("#dStage","小学")
    if not cached:
        if page.is_visible("#dLoad"):
            page.click("#dFetch")
        expect(page.locator("#dWork")).to_be_visible(timeout=30000)
    page.click("#dAI")
    page.select_option("#aiProvider","custom")
    page.fill("#aiBase","https://mock.invalid/v1")
    page.fill("#aiModel","test")
    page.fill("#aiKey","local-test")
    page.check("#aiConfirm")
    page.click("#aiSend")
    assert "家长" in page.inner_text("#aiStatus")
    page.click("#aiClose")
    page.click('nav a[href="#learn"]')
    page.click("#aiOpen")
    calls=[]
    def mock(route):
        if route.request.method=="OPTIONS":
            return route.fulfill(headers={"access-control-allow-origin":"*","access-control-allow-headers":"authorization,content-type"})
        calls.append(route.request.post_data_json["messages"])
        ans=["由 x<1 可知，它在数轴上位于 1 的左边。","一根绳子分两段\n如果平分，每段占多少？\n每段占一半。\n再平分一次呢？"][len(calls)-1]
        route.fulfill(headers={"access-control-allow-origin":"*"},json={"choices":[{"message":{"content":ans}}]})
    page.route("https://mock.invalid/**",mock)
    page.fill("#aiDraft","还是不懂")
    page.check("#aiConfirm")
    page.click("#aiSend")
    expect(page.locator("#aiHistory")).to_contain_text("x<1")
    assert "换一个更小" in calls[0][0]["content"]
    page.select_option("#aiMode","card")
    page.fill("#aiDraft","给我一道自测")
    page.check("#aiConfirm")
    page.click("#aiSend")
    expect(page.locator("#aiHistory article")).to_be_visible()
    assert "四行" in calls[1][0]["content"]
    assert not page.locator("#aiHistory article strong").is_visible()
    page.fill("#aiHistory article textarea","private-prediction")
    with page.expect_download() as dl:
        page.click("#aiHistory article button")
    file=tmp/"test.html"
    dl.value.save_as(file)
    html=file.read_text("utf8")
    assert "private-prediction" not in html and "local-test" not in html and "<script" not in html
    page.goto(file.as_uri())
    page.click("summary")
    assert "一半" in page.inner_text("details")
    assert not errors,errors
    print("Answer, retry, transfer, filters, primary safeguard, adaptive dialogue and offline card passed.")


def media(page,url):
    page.set_viewport_size({"width":375,"height":812})
    page.goto(url+"skills/ck12/assets/lab.html#line")
    def change(slider,x):
        page.locator("#"+slider).evaluate("(el,n)=>{el.value=n;el.dispatchEvent(new Event('input'))}",x)
    change("b",-2)
    page.click("#line summary")
    page.click("#judge")
    assert "做到了" in page.inner_text("#advice")
    change("k",0)
    assert "常数" in page.inner_text("#observe")
    page.click("#reset")
    assert page.inner_text("#right")=="3"
    for tab in ["line","fraction","evidence","english"]:
        page.click('a[href="#'+tab+'"]')
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.click("#however")
    assert "转折" in page.inner_text("#why")
    page.click("#flip")
    page.click("#therefore")
    assert "原因" in page.inner_text("#why")
    page.click('a[href="#fraction"]')
    change("cuts",4)
    assert "一样长" in page.inner_text("#compare")
    page.click('a[href="#evidence"]')
    page.click("#sentences button:nth-child(2)")
    assert "对比" in page.inner_text("#support")
    print("Four illustrated lessons passed at 375px.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--url")
    parser.add_argument("--root",type=Path)
    parser.add_argument("--proxy")
    args=parser.parse_args()
    with TemporaryDirectory() as work,service(args.root or Path(work),0) as srv,sync_playwright() as pw:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        b=pw.chromium.launch(channel="msedge",headless=True,proxy={"server":args.proxy} if args.proxy else None)
        try:
            page=b.new_page(viewport={"width":390,"height":844})
            url=args.url or "http://"+srv.host+"/"
            media(page,url)
            exercise(page,url,Path(work),bool(args.root),bool(args.url))
        finally:
            b.close()
            srv.shutdown()
