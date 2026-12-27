"""离线集成测试，不接触家庭目录或真实教材。"""

import io
from contextlib import redirect_stdout, redirect_stderr
from importlib.util import find_spec
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ck12 import kb


class LocalLibraryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.root = self.work / "library"

    def cli(self, *argv, status=0):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            code = kb.main(["--root", str(self.root), *argv])
        self.assertEqual(code, status, output.getvalue())
        return output.getvalue()

    def test_offline_sources(self):
        index = self.work / "books.json"
        row = {"id": "demo", "url": "https://example.org/", "title": "小学数学",
               "rights": "仅索引"}
        index.write_text(json.dumps([row]), encoding="utf-8")
        output = self.cli("--sources", str(index), "discover", "小学", "数学")
        self.assertIn("仅索引", output)
        self.assertNotIn("book-2024-", output)
        self.assertFalse(self.root.exists())

    def test_book_and_source_lookup(self):
        output = self.cli("discover", "书目", "数学", "五年级", "人民教育出版社")
        self.assertIn("book-2024-02-10", output)
        self.assertIn(".pdf#page=5", output)
        self.assertNotIn("大字版", output)
        self.assertIn("smart-basic", self.cli("discover", "smart-basic"))
        records = kb.sources().values()
        books = [row for row in records if row["kind"] == "书目" and row["year"] == "2024"]
        self.assertEqual(len(books), len({row["title"] for row in books}))
        self.assertTrue(all(row["url"].endswith(f"#page={row['page']}") for row in books))
        self.assertFalse(self.root.exists())

    def test_local_boundary_and_authorization(self):
        with self.assertRaises(ValueError):
            kb.open_library(kb.PROJECT / "private")
        with patch.object(kb.socket, "getaddrinfo") as resolve:
            for url in ["http://example.org/t.pdf", "https://example.org/t.pdf?token=value",
                        "https://someone@example.org/t.pdf", "file:///private.pdf"]:
                self.cli("fetch-pdf", url, "--authorized", status=1)
            self.cli("fetch-pdf", "https://example.org/t.pdf", status=1)
            resolve.assert_not_called()
        with patch.object(kb.socket, "getaddrinfo", return_value=[(0, 0, 0, "", ("127.0.0.1", 443))]):
            self.assertIn("公网", self.cli("fetch-pdf", "https://localhost/t.pdf",
                                        "--authorized", status=1))
        self.assertFalse(list(self.root.rglob("*.pdf")))

    @unittest.skipUnless(find_spec("pypdf") and find_spec("reportlab"), "需要 requirements-kb.txt")
    def test_chinese_page_and_toc(self):
        self.cli("demo")
        self.assertIn("PDF 2  分数与整体", self.cli("catalog"))
        result = self.cli("ask-kb", "分数", "--book-id", "ck12-demo")
        self.assertIn("PDF 第 2 页", result)
        self.assertIn(".pdf#page=2", result)
        self.assertIn("部分词命中", self.cli("ask-kb", "为什么平均分成四份"))
        self.assertIn("未找到", self.cli("ask-kb", "宇宙飞船"))
        self.assertIn("复核通过", self.cli("verify", "1", "2", "分数与整体"))
        self.assertIn("不引用", self.cli("verify", "1", "1", "分数与整体", status=1))
        self.cli("verify", "1", "3", "分数", status=1)
        next(self.root.rglob("*.pdf")).write_bytes(b"changed")
        self.assertIn("校验失败", self.cli("ask-kb", "分数", status=1))

    @unittest.skipUnless(find_spec("pypdf") and find_spec("reportlab"), "需要 requirements-kb.txt")
    def test_bulk_import_and_revision(self):
        folder = self.work / "家用讲义"
        folder.mkdir()
        file = folder / "讲义.pdf"
        file.write_bytes(kb.sample().getvalue())
        (folder / "讲义副本.PDF").write_bytes(file.read_bytes())
        (folder / "格式错误.pdf").write_bytes(b"<html>")
        self.assertIn("1 份资料未入库", self.cli("fetch-pdf", str(folder), "--authorized", status=1))
        self.assertEqual(len(list(self.root.rglob("*.pdf"))), 1)
        self.cli("pdf-to-kb")
        self.assertIn("没有新增", self.cli("pdf-to-kb"))
        opts = ["fetch-pdf", str(file), "--authorized", "--book-id", "test"]
        self.cli(*opts, "--edition", "甲版")
        self.assertIn("重复", self.cli(*opts, "--edition", "甲版"))
        file.write_bytes(file.read_bytes() + b"\n")
        self.cli(*opts, "--edition", "乙版", "--printed-first", "2")
        self.assertIn("未找到", self.cli("ask-kb", "分数", "--book-id", "test"))
        self.cli("pdf-to-kb")
        result = self.cli("ask-kb", "分数", "--book-id", "test")
        self.assertIn("乙版", result)
        self.assertIn("印刷约第 1 页", result)
        self.assertNotIn("甲版", result)
        self.assertIn("甲版", self.cli("ask-kb", "分数", "--revision", "3"))
        with sqlite3.connect(self.root / "index.sqlite3") as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM pages").fetchone()[0], 4)
        db.close()

    @unittest.skipUnless(find_spec("pypdf"), "需要 pypdf")
    def test_scan_disclosure(self):
        from pypdf import PdfWriter
        book = self.work / "scan.pdf"
        writer = PdfWriter()
        writer.add_blank_page(width=300, height=500)
        writer.write(book)
        self.cli("fetch-pdf", str(book), "--authorized")
        self.assertIn("待识别 1 页", self.cli("pdf-to-kb"))
        with patch.object(kb.shutil, "which", return_value=None):
            self.assertIn("Tesseract", self.cli("pdf-to-kb", "--ocr", status=1))
        with patch.object(kb.shutil, "which", return_value="tesseract"), \
             patch.object(kb, "ocr_page", return_value="少量文字"):
            self.assertIn("待识别 1 页", self.cli("pdf-to-kb", "--ocr"))
            self.assertIn("文字稀少 1 页", self.cli("catalog"))
            self.assertIn("待人工核图", self.cli("ask-kb", "少量"))
        if not (find_spec("pypdfium2") and find_spec("PIL")):
            return
        fake = subprocess.CompletedProcess([], 0, stdout="模拟的 OCR 转写结果".encode())
        with patch.object(kb.shutil, "which", return_value="tesseract"), \
             patch.object(kb, "subprocess") as local_process:
            local_process.run.return_value = fake
            self.cli("pdf-to-kb", "--ocr")
            self.assertTrue(local_process.run.call_args.kwargs["input"].startswith(b"\x89PNG"))
            self.assertIn("待人工核图", self.cli("ask-kb", "模拟"))


if __name__ == "__main__":
    unittest.main()
