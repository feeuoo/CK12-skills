"""Edge 端到端检查。只模拟 HTTPS 网关，测试密钥和题目不会送到外部 AI。"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from ck12.desk import service

GATEWAY = "https://school.example/v1"
ENDPOINT = GATEWAY + "/chat/completions"
KEY = "demo-ck12-fake-credential"
MODEL = "mock-tutor"
ATTEMPT = "我在等式左边加四，下一步怎么办？"
PRIVATE = "这段笔记没有选中"
FOLLOW_UP = "我想让两边同时加四。"
REPLIES = ("连接正常", "你能先指出要消去的常数吗？", "怎样检验等式两边还相等？")
ERROR_DETAIL = "仅限网关日志的错误细节"


class Gateway:
    """只放行站点静态资源。所有推理请求由测试进程应答。"""

    def __init__(self, base):
        self.base = base
        self.calls = []
        self.blocked = []

    def intercept(self, route):
        request = route.request
        if request.url == ENDPOINT:
            headers = {
                "Access-Control-Allow-Origin": request.headers.get("origin", "*"),
                "Access-Control-Allow-Headers": "Content-Type, Authorization",
                "Access-Control-Allow-Methods": "POST, OPTIONS",
            }
            if request.method == "OPTIONS":
                return route.fulfill(status=204, headers=headers)
            if request.method == "POST":
                self.calls.append(request)
                if len(self.calls) > len(REPLIES):
                    return route.fulfill(status=401, headers=headers,
                                         json={"error": {"message": ERROR_DETAIL + KEY}})
                reply = {"role": "assistant", "content": REPLIES[len(self.calls) - 1]}
                return route.fulfill(headers=headers, json={"choices": [{"message": reply}]})
        if request.url == self.base + "coach" and request.method == "POST":
            return route.fulfill(json={"strategy": "检查"})
        if (request.method == "GET" and request.url.startswith(self.base)
                and "authorization" not in request.headers and KEY not in request.url):
            return route.continue_()
        self.blocked.append((request.method, urlsplit(request.url).hostname))
        return route.abort()

    def messages(self, index):
        request = self.calls[index]
        assert request.headers.get("authorization") == "Bearer " + KEY
        assert request.headers["content-type"].startswith("application/json")
        body = request.post_data_json
        assert body["model"] == MODEL
        text = json.dumps(body, ensure_ascii=False)
        assert not any(s in text for s in [KEY, PRIVATE, "image_url", "data:image", "blob:", "base64,"])
        assert all(isinstance(m["content"], str) for m in body["messages"])
        return body["messages"]


def exercise(browser, base, name):
    mock = Gateway(base)
    errors = []
    context = browser.new_context(service_workers="block")
    context.route("**/*", mock.intercept)
    page = context.new_page()
    page.set_default_timeout(9000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.goto(base + name)
    if name == "coach.html":
        page.click("#example")
        page.fill("#attempt", ATTEMPT + PRIVATE)
        question = page.input_value("#question")
        page.check("#confirmed")
        page.click("#begin")
        page.wait_for_selector("#practice")
    else:
        page.fill("#answer", ATTEMPT + PRIVATE)
        question = page.inner_text("#question")

    page.click("#aiOpen")
    page.select_option("#aiProvider", "custom")
    page.fill("#aiBase", GATEWAY)
    page.fill("#aiModel", MODEL)
    page.fill("#aiKey", KEY)
    assert page.get_attribute("#aiKey", "type") == "password"
    draft = page.input_value("#aiDraft")
    assert ATTEMPT in draft and PRIVATE in draft
    page.fill("#aiDraft", draft.replace(PRIVATE, ""))
    page.select_option("#aiProvider","kimi")
    page.select_option("#aiProvider","custom")
    assert PRIVATE not in page.input_value("#aiDraft")
    assert not page.input_value("#aiKey")
    page.fill("#aiBase", GATEWAY)
    page.fill("#aiModel", MODEL)
    page.fill("#aiKey", KEY)
    assert not mock.calls
    with page.expect_response(ENDPOINT):
        page.click("#aiTest")
    expect(page.locator("#aiStatus")).to_contain_text("连接成功")
    test_prompt = json.dumps(mock.messages(0), ensure_ascii=False)
    assert ATTEMPT not in test_prompt and question not in test_prompt
    assert not page.is_checked("#aiConfirm")
    page.click("#aiSend")
    expect(page.locator("#aiStatus")).to_contain_text("勾选")
    assert len(mock.calls) == 1

    def send(text, response):
        page.fill("#aiDraft", text)
        page.check("#aiConfirm")
        page.click("#aiSend")
        expect(page.locator("#aiHistory")).to_contain_text(response)

    first = draft.replace(PRIVATE, "").strip()
    send(first, REPLIES[1])
    assert mock.messages(1)[-1] == {"role": "user", "content": first}
    assert not page.is_checked("#aiConfirm")
    page.fill("#aiDraft", FOLLOW_UP)
    page.click("#aiSend")
    expect(page.locator("#aiStatus")).to_contain_text("勾选")
    assert len(mock.calls)==2
    send(FOLLOW_UP, REPLIES[2])
    messages = mock.messages(2)
    assert messages[-3:] == [
        {"role": "user", "content": first},
        {"role": "assistant", "content": REPLIES[1]},
        {"role": "user", "content": FOLLOW_UP},
    ]
    assert len(mock.calls) == 3
    assert KEY not in page.evaluate("JSON.stringify([localStorage,sessionStorage,document.cookie])")
    if not page.is_visible("#aiTest"):
        page.click("#aiOptions summary")
    with page.expect_response(ENDPOINT) as response:
        page.click("#aiTest")
    assert response.value.status == 401
    expect(page.locator("#aiStatus")).to_contain_text("401")
    assert ERROR_DETAIL not in page.inner_text("body") and KEY not in page.inner_text("body")
    page.fill("#aiKey", KEY)
    page.fill("#aiBase", "https://other.example/v1")
    expect(page.locator("#aiKey")).to_have_value("")
    page.fill("#aiBase", GATEWAY)
    page.fill("#aiKey", KEY)
    page.click("#aiForget")
    expect(page.locator("#aiKey")).to_have_value("")
    assert page.input_value("#aiProvider") == "off"
    assert all(page.input_value("#" + key) == "" for key in ("aiBase", "aiModel", "aiDraft"))
    assert REPLIES[1] not in page.text_content("#aiHistory")
    page.click("#aiClose")
    expect(page.locator("#aiPanel")).to_be_hidden()
    assert KEY not in page.evaluate("JSON.stringify([localStorage,sessionStorage,document.cookie])")
    assert len(mock.calls) == 4 and not mock.blocked, mock.blocked
    assert not errors, errors
    context.close()
    print(name, "模拟网关通过，连接检查、预览、两轮追问、401、换地址和清除均已核对", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="线上站点的 HTTPS 根地址，以 / 结尾")
    parser.add_argument("--proxy")
    args = parser.parse_args()
    if args.url and not (args.url.startswith("https://") and args.url.endswith("/")):
        parser.error("--url 需提供以 / 结尾的 HTTPS 根地址")
    with TemporaryDirectory() as tmp, service(Path(tmp), 0, "ck12-qwen") as srv, sync_playwright() as pw:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel="msedge", headless=True,
                                     proxy={"server": args.proxy} if args.proxy else None)
        try:
            base = args.url or "http://" + srv.host + "/"
            for name in ("index.html", "coach.html"):
                exercise(browser, base, name)
        finally:
            browser.close()
            srv.shutdown()


if __name__ == "__main__":
    main()
