"""个人模型接入只用模拟响应。测试中没有真实账号、密钥或学生资料。"""
import json
import unittest
from unittest.mock import patch

from ck12.provider import Provider


class ProviderTests(unittest.TestCase):
    text = [{"role": "user", "content": "这道练习题该怎样检查？"}]
    key = "fake-test-credential"

    def test_reject_ambiguous_address(self):
        for url in ("http://example.org/v1", "https://a@b.test/v1",
                    "https://a.test?token=hidden", "https://a.test/#hi",
                    "https://a.test/\n", "https://a.test/../x", "https://a.test//v1",
                    "https://a.test:600000/v1", "https://a.test\\@b.test",
                    "http://127.0.0.1/v1", "http://127.0.0.1.invalid:9000/v1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                Provider(url, "model", self.key)
        for key in (None, "", "bearer test", "fake\r\nHeader:test"):
            with self.assertRaises(ValueError):
                Provider("https://a.test", "model", key)

    @staticmethod
    def content(value):
        return json.dumps({"choices": [{"message": {"content": value}}]}).encode()

    @patch("ck12.provider.http.client.HTTPSConnection")
    def test_key_only_in_header(self, connect):
        client = Provider("https://school.example:9443/compatible-mode/v1/", "my.model", self.key)
        self.assertEqual(client.label, "https://school.example:9443 · my.model")
        response = connect.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = self.content("哪一步缺少依据？")
        self.assertEqual(client.ask(self.text), "哪一步缺少依据？")
        connect.assert_called_once_with("school.example", 9443, timeout=40)
        method, path, body, headers = connect.return_value.request.call_args.args
        self.assertEqual((method, path), ("POST", "/compatible-mode/v1/chat/completions"))
        self.assertEqual(headers["Authorization"], "Bearer " + self.key)
        self.assertNotIn(self.key, body.decode())
        self.assertEqual(json.loads(body)["messages"], self.text)
        connect.return_value.close.assert_called_once()

    @patch("ck12.provider.http.client.HTTPConnection")
    def test_local_test_contains_no_student_input(self, connect):
        client = Provider("http://127.0.0.1:8176/v1/chat/completions", "local")
        response = connect.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = self.content("收到")
        self.assertTrue(client.test())
        method, path, body, headers = connect.return_value.request.call_args.args
        self.assertEqual((method, path), ("POST", "/v1/chat/completions"))
        self.assertNotIn("Authorization", headers)
        self.assertIn("测试连接", body.decode())
        self.assertNotIn(self.text[0]["content"], body.decode())

    @patch("ck12.provider.http.client.HTTPSConnection")
    def test_no_redirect_or_upstream_error_exposure(self, connect):
        client = Provider("https://example.org/v1", "model", self.key)
        response = connect.return_value.getresponse.return_value
        for status in (301, 302, 307, 308, 401, 429, 500):
            response.status = status
            with self.assertRaises(ValueError) as error:
                client.test()
            self.assertNotIn(self.key, str(error.exception))
            connect.return_value.request.assert_called_once()
            response.read.assert_not_called()
            connect.reset_mock()
        connect.side_effect = OSError(self.key)
        with self.assertRaises(ValueError) as error:
            client.ask(self.text)
        self.assertNotIn(self.key, str(error.exception))

    @patch("ck12.provider.http.client.HTTPSConnection")
    def test_invalid_provider_response(self, connect):
        client = Provider("https://example.org/v1", "model", self.key)
        response = connect.return_value.getresponse.return_value
        response.status = 200
        for text in ("", None, ["text"], "\ud800", self.key + "？", "问" * 2000 + "？"):
            response.read.return_value = self.content(text)
            with self.assertRaises(ValueError) as error:
                client.ask(self.text)
            self.assertNotIn(self.key, str(error.exception))
        response.read.return_value = b" " * 65537 + self.content("你怎么看？")
        with self.assertRaises(ValueError):
            client.ask(self.text)

    @patch("ck12.provider.http.client.HTTPSConnection")
    def test_reject_non_text_or_overlong(self, connect):
        client = Provider("https://example.org/v1", "model", self.key)
        for msgs in ([], [{"role": "user", "content": []}],
                     [{"role": "user", "content": "x", "name": "x"}],
                     [{"role": "user", "content": "x" * 33000}],
                     [{"role": "assistant", "content": "x"}]):
            with self.assertRaises(ValueError):
                client.ask(msgs)
        connect.assert_not_called()
