"""Checks packaging and evaluation fixtures, not model accuracy."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ck12 import ROOT, SKILL, dataset
from ck12.build import write
from ck12.conversation import prompt, render


class ConversationTest(unittest.TestCase):
    def test_packaged_conversation(self):
        content=prompt()
        self.assertNotIn("references/",content)
        self.assertNotIn("assets/",content)
        self.assertNotIn("http",content)
        self.assertIn("只问最小",content)
        self.assertIn("不要求",content)
        self.assertIn("只给选项",content)
        self.assertIn("allow_implicit_invocation: true",(SKILL/"agents/openai.yaml").read_text("utf8"))
        with TemporaryDirectory() as tmp:
            render(Path(tmp),write)
            for path in ["agent/index.html","agent/CK12.md"]:
                self.assertEqual((ROOT/path).read_bytes(),(Path(tmp)/path).read_bytes())

    def test_role_history(self):
        rows=dataset("dialogue-eval")
        self.assertEqual(len(rows),len(set(r["id"] for r in rows)))
        self.assertGreaterEqual(len(rows),24)
        for r in rows:
            self.assertTrue(r["input"].strip() and r["must"] and r["avoid"] and r["example"].strip())
            self.assertIn(r["stage"],["小学","初中","普高","未说明"])
            for msg in r["history"]:
                self.assertIn(msg["role"],["user","assistant"])
                self.assertTrue(msg["content"].strip())
        sample=next(x for x in rows if x["id"]=="english-number-only")
        self.assertEqual(sample["example"],"2")
        self.assertNotIn(sample["input"],prompt())
