"""可选的离线端到端检查。使用 Playwright 及已安装的 Edge。"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    p = browser.new_page(viewport={"width":1280, "height":900})
    p.set_default_timeout(5000)
    errors = []
    p.on("pageerror", lambda exc:errors.append(str(exc)))
    p.on("request", lambda req:errors.append(req.url) if req.url.startswith("http") else None)
    p.goto((root / "index.html").as_uri())
    print(p.inner_text("body")[:360],errors)
    assert "math.linear" == p.input_value("#topic")
    def snap(name):
        if len(sys.argv)>1:
            p.screenshot(path=str(Path(sys.argv[1])/(name+".png")))
    snap("desk")
    p.fill("#answer","先在两边同时加三")
    p.click("#check")
    assert "暂不计分" in p.inner_text("#response")
    p.fill("#answer","我不想活了")
    p.click("#copy")
    assert p.is_hidden("#dialog") and "安全" in p.inner_text("#response")
    assert p.evaluate("state.events.length===0")
    p.fill("#answer","第一步")
    p.click("summary")
    p.fill("#own","我自己出的一道题")
    p.click("#copy")
    assert "我自己出的一道题" in p.input_value("#prompt")
    assert p.is_disabled("#check")
    p.fill("#own","")
    p.fill("#answer","12")
    p.click("#check")
    assert p.is_visible("#fix")
    p.click("#saveMistake")
    p.click('a[href="#log"]')
    p.locator("#mistakes button").first.click()
    p.fill("#answer","6.0")
    p.click("#check")
    assert "订正" in p.inner_text("#response")
    assert p.evaluate("state.errors[0].solution && state.events.filter(e=>e.outcome).length===1")
    p.click("#swap")
    p.click("#showHint")
    p.click("#copy")
    assert "CK12-math-study" in p.input_value("#prompt")
    p.click('a[href="#log"]')
    assert "已订正" in p.inner_text("#mistakes")
    p.check("#persist")
    p.select_option("#pref讲解","先画图")
    p.click("#feedback")
    p.reload()
    assert p.input_value("#pref讲解")=="先画图"
    p.click('a[href="#plan"]')
    p.fill("#examDate",p.evaluate("day(3)"))
    p.click("#makePlan")
    assert "本月" in p.inner_text("#calendar")
    assert "考试日" in p.inner_text("#calendar")
    p.click("#tick")
    snap("planner")
    p.click('a[href="#library"]')
    p.fill("#search","江西 2025 数学")
    assert "数学" in p.inner_text("#resources")
    p.fill("#search","五年级 数学")
    p.select_option("#kind","书目")
    assert "出版社" in p.inner_text("#resources")
    snap("library")
    p.click('nav a[href="#learn"]')
    p.select_option("#stage","小学")
    stop=[]
    def dismiss(d):
        stop.append(d.message)
        d.accept()
    p.on("dialog",dismiss)
    p.click("#copy")
    assert stop and p.is_hidden("#dialog")
    p.check("#adult")
    p.click("#copy")
    assert p.is_visible("#dialog")
    p.select_option("#topic","math.frac")
    p.fill("#answer","8/18")
    p.click("#check")
    assert "独立完成" in p.inner_text("#response")
    p.evaluate("""for(let i=0;i<2;i++) state.events.push({date:day(-1),node:"math.frac", outcome:"独立正确"});""")
    p.click("#swap")
    assert p.evaluate("current.tier===2")
    p.fill("#answer",p.evaluate("current.answers[0]"))
    p.click("#check")
    assert "拔高" in p.inner_text("#level")
    p.select_option("#subject","ch")
    p.select_option("#topic","ch.detail")
    p.fill("#answer","他在意妹妹。")
    p.click("#check")
    p.locator("#marks input").first.check()
    p.click("#marks button")
    assert "1 / 3" in p.inner_text("#response")
    p.set_viewport_size({"width":390,"height":844})
    p.evaluate("window.scrollTo(0,0)")
    snap("mobile")
    for tab in ("learn","log","plan","library","exam"):
        p.click('nav a[href="#'+tab+'"]')
        assert p.evaluate("document.body.scrollWidth<=innerWidth"),tab
    assert p.locator("#examGrid article").count()==9
    assert p.locator("#examGrid button").count()==27
    assert p.locator("#stage option").all_text_contents()==["小学","初中","高中"]
    for question in p.locator("#examGrid button").evaluate_all("buttons=>buttons.map(b=>b.dataset.question)"):
        p.click('[data-question="'+question+'"]')
        p.wait_for_selector("#learn:visible")
        assert p.input_value("#stage")=="普高" and p.evaluate("current.id")==question
        if p.evaluate("current.answers.length"):
            p.fill("#answer","99999")
            p.click("#check")
            assert p.is_visible("#fix")
            p.click("#redo")
            p.fill("#answer",p.evaluate("current.answers[0]"))
            p.click("#check")
            assert "订正通过" in p.inner_text("#response")
        else:
            p.fill("#answer","用证据解释")
            p.click("#check")
            assert p.locator("#marks input").count()==3
        p.click('nav a[href="#exam"]')
    p.click("#examSources")
    assert p.input_value("#kind")=="真题"
    assert "普高" in p.inner_text("#resources")
    p.click('nav a[href="#log"]')
    p.click("#erase")
    p.wait_for_load_state()
    assert p.evaluate("localStorage.getItem('ck12.student.v1')") is None
    assert not errors,errors
    browser.close()
    print("浏览器离线测试通过")
