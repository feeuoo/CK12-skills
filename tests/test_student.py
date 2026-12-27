"""学生端回归。只用原创材料及模拟接口。"""
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from ck12 import ROOT, SKILL, dataset
from ck12.__main__ import chat, context, lesson, main, paper
from ck12.build import build


class LearningTests(unittest.TestCase):
    def test_graph(self):
        nodes=dataset("graph")
        lookup={n["id"]:n for n in nodes}
        self.assertEqual(len(lookup),len(nodes))
        def walk(n, path):
            self.assertNotIn(n["id"],path)
            for key in n["requires"]:
                self.assertIn(key,lookup)
                walk(lookup[key],path+[n["id"]])
        for n in nodes:
            walk(n,[])
            self.assertIn(n["probe"],lesson(n["id"])[2][1])
        routes={(s["code"],stage) for s in dataset("subjects") for stage in s["routes"]}
        self.assertEqual(routes,{(n["subject"],n["stage"]) for n in nodes})

    def test_build_and_prompts(self):
        files=[ROOT/"assets/content.js",*(SKILL/"references").glob("CK12-*.md"),
               SKILL/"references/index.md",SKILL/"references/graph.json"]
        self.assertIn("必要条件",(SKILL/"references/learning.md").read_text(encoding="utf-8"))
        before=[p.read_bytes() for p in files]
        with TemporaryDirectory() as tmp,patch("ck12.build.ROOT", Path(tmp)),patch("ck12.build.REF",Path(tmp)/"skills/ck12/references"):
            (Path(tmp)/"data").mkdir()
            (Path(tmp)/"data/books.json").touch()
            with redirect_stdout(io.StringIO()):
                build()
            self.assertEqual(before,[(Path(tmp)/p.relative_to(ROOT)).read_bytes() for p in files])
        self.assertIn("等式性质",context("math.linear","diagnosis"))
        with self.assertRaises(ValueError):
            context("eng.past","math-step")

    def test_plan_only(self):
        with TemporaryDirectory() as out,patch.object(sys,"argv",["ck12","paper","eng.past","--out",out]):
            with redirect_stdout(io.StringIO()):
                main()
            self.assertEqual(list(Path(out).iterdir()),[])

    def test_student_paper(self):
        with TemporaryDirectory() as out,patch.object(sys,"argv",["ck12","paper","eng.past","--out",out,"--confirm"]):
            with redirect_stdout(io.StringIO()):
                main()
            pages=list(Path(out).rglob("*.html"))
            self.assertEqual(len(pages),1)
            content=pages[0].read_text(encoding="utf-8")
            self.assertNotIn("played",content)
            self.assertNotIn("评分依据",content)
            self.assertIn("played",paper("eng.past",3,True)[0][1])

    def test_question_keys(self):
        nodes={n["id"] for n in dataset("graph")}
        for q in dataset("bank"):
            self.assertIn(q["node"],nodes)
            self.assertTrue(bool(q["answers"]) != bool(q["marks"]))
            self.assertIn(q["tier"],range(3))

    def test_stop(self):
        with self.assertRaises(ValueError):
            chat("math.frac","study","test",False)
        with patch("http.client.HTTPConnection") as api,patch("builtins.input",return_value="我现在可能伤害自己"),redirect_stdout(io.StringIO()) as out:
            chat("math.linear","study","test",False)
            api.assert_not_called()
            self.assertIn("安全",out.getvalue())

    def test_local_chat(self):
        with patch("http.client.HTTPConnection") as api,patch("builtins.input",side_effect=["我想先画图","/退出"]),redirect_stdout(io.StringIO()) as out:
            reply=api.return_value.getresponse.return_value
            reply.status=200
            reply.read.return_value=json.dumps({"message":{"content":"先画什么？"}})
            chat("math.linear","study","test",False)
            self.assertEqual(api.call_args.args,("127.0.0.1",11434))
            request=api.return_value.request.call_args.args
            self.assertEqual(request[1],"/api/chat")
            self.assertIn("一元一次方程",json.loads(request[2])["messages"][0]["content"])
            self.assertIn("先画什么",out.getvalue())

    def test_sources(self):
        sources=dataset("books")+dataset("sources")
        self.assertEqual(len(sources),len({r["id"] for r in sources}))
        for row in sources:
            self.assertTrue(row["url"].startswith("https://") and row["rights"])
