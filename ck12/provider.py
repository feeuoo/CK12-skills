"""由本机启动者指定的 Chat Completions 服务。无重定向、磁盘配置或环境密钥。"""
import http.client
import json
import re
from contextlib import closing
from urllib.parse import urlsplit


class Provider:
    """地址和模型在启动时固定。网页仅能提交待讨论的文本。"""

    def __init__(self, base, model, key=None):
        invalid = "请核对服务根地址。使用 HTTPS，或本机 http://127.0.0.1 加端口。"
        if not isinstance(base, str) or not re.fullmatch(r"[A-Za-z0-9._~:/-]{1,512}", base):
            raise ValueError(invalid)
        try:
            url = urlsplit(base)
            host, port = url.hostname or "", url.port
        except ValueError:
            raise ValueError(invalid) from None
        local = url.scheme == "http" and host == "127.0.0.1" and bool(port)
        if (not local and url.scheme != "https" or port == 0 or url.netloc.endswith(":")
                or not host or len(host) > 253
                or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                       for label in host.split("."))
                or "//" in url.path or set(url.path.split("/")) & {".", ".."}):
            raise ValueError(invalid)
        if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,159}", model):
            raise ValueError("请填写模型标识。")
        if not (local and key in (None, "")) and (
                not isinstance(key, str) or not re.fullmatch(r"[\x21-\x7e]{1,2048}", key)):
            raise ValueError("请在本机启动时提供有效密钥。")
        self._host, self._port = host, port
        self._local, self._model, self._key = local, model, key
        path = url.path.rstrip("/")
        self._path = path if path.endswith("/chat/completions") else path + "/chat/completions"
        self.label = f"{url.scheme}://{url.netloc} · {model}"

    def test(self):
        """固定的连通性测试，不附带学生会话。"""
        self._request([{"role": "user", "content": "测试连接，请只回复「收到」。"}])
        return True

    def ask(self, messages):
        """返回短文本，由学习桌统一核对提问格式并处理不合格的提示。"""
        if (not isinstance(messages, list) or not 1 <= len(messages) <= 24
                or any(not isinstance(m, dict) or set(m) != {"role", "content"}
                       or m["role"] not in ("system", "user", "assistant")
                       or not isinstance(m["content"], str) for m in messages)
                or messages[-1]["role"] != "user"):
            raise ValueError("请检查对话内容。")
        return self._request(messages)

    def _request(self, messages):
        data = {"model": self._model, "stream": False, "messages": messages,
                "max_tokens": 520, "temperature": 0.2}
        try:
            payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        except UnicodeError:
            raise ValueError("请检查输入文本。") from None
        if len(payload) > 32000:
            raise ValueError("对话太长，请缩短到一道题。")
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self._key:
            headers["Authorization"] = "Bearer " + self._key
        connect = http.client.HTTPConnection if self._local else http.client.HTTPSConnection
        try:
            with closing(connect(self._host, self._port, timeout=40)) as conn:
                conn.request("POST", self._path, payload, headers)
                res = conn.getresponse()
                if res.status != 200:
                    raise ValueError()
                raw = res.read(65537)
                if len(raw) > 65536:
                    raise ValueError()
                text = json.loads(raw)["choices"][0]["message"]["content"]
                if (not isinstance(text, str) or not text.strip() or len(text)>2000
                        or (self._key and self._key in text)):
                    raise ValueError()
                text.encode("utf-8")
                return text.strip()
        except (OSError, http.client.HTTPException, ValueError, KeyError, IndexError,
                TypeError, RecursionError, OverflowError):
            raise ValueError("AI 请求失败，请核对地址、模型、密钥或配额。") from None
