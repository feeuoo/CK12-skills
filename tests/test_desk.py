"""使用虚构数据验证索引、权限、答页隔离、图谱与问句。"""
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from ck12 import batch, desk, kb, dataset, ROOT
from ck12.sync import ALLOWED


class DeskTests(unittest.TestCase):
    def test_three_stages_and_challenge(self):
        stages={"小学","初中","普高"}
        nodes={n["id"]:n for n in dataset("graph")}
        self.assertEqual({n["stage"] for n in nodes.values()},stages)
        self.assertTrue(all(set(s["routes"])<=stages for s in dataset("subjects")))
        self.assertTrue(all(r["stage"] in stages|{"多学段","义务教育"} for r in kb.sources().values()))
        subjects={}
        for q in dataset("bank"):
            n=nodes[q["node"]]
            if n["stage"]=="普高":
                subjects.setdefault(n["subject"],[]).append(q["tier"])
        self.assertEqual(set(subjects),set("ch math eng phy chem bio pol his geo".split()))
        for levels in subjects.values():
            self.assertEqual(sorted(levels),[0,1,2])

    def test_manifest(self):
        rows=[r for r in kb.sources().values() if batch.eligible(r)]
        self.assertEqual((len(rows),sum(r['pages'] for r in rows)),(58,4984))
        self.assertIn("|合计|58|4,984|",(ROOT/"docs/coverage.md").read_text("utf-8"))
        self.assertEqual(len({r['sha256'] for r in rows}),len(rows))
        for r in rows:
            self.assertGreater(r['pages'],0)
            self.assertRegex(r["sha256"], "^[0-9a-f]{64}$")
            if r['kind']=='真题':
                for code,(first,last) in r['question_pages'].items():
                    self.assertTrue(1<=first<=last<=r['pages'])
                    self.assertIn(code,r["codes"])
                    self.assertTrue(set(range(first,last+1)).isdisjoint(r.get("mixed_pages",[])))
        self.assertFalse(batch.eligible({"access":"link"}))
        with self.assertRaises(ValueError):
            batch.ingest(None,rows,None,"text",1,False)
        self.assertEqual(kb.clean_text("\ud835\udc65 \ud835"),"𝑥 �")

    def test_student_page(self):
        item=desk.MATERIALS["fj26-main"]
        raw={"book":"manual","body":"练习","sha":item["sha256"],"page":item["question_pages"]["math"][0]}
        self.assertTrue(desk.student_page(raw,desk.NODES["math.linear"]))
        for other in ("math.frac","math.domain"):
            self.assertFalse(desk.student_page(raw,desk.NODES[other]))
        for edit in [{"page":1},{"page":11},{"body":"参 考 答 案"},{"book":"fj26-main","sha":"a"*64}]:
            self.assertFalse(desk.student_page({**raw,**edit}))

    def test_guide(self):
        for name in ("guide.html","read/api.html","read/learning.html","read/coverage.html"):
            html=(ROOT/name).read_text("utf-8")
            self.assertIn("<h1",html)
            self.assertNotIn("flowchart LR",html)
            self.assertTrue(ALLOWED.fullmatch(name))
        self.assertFalse(ALLOWED.fullmatch("assets/ocr/private.png"))

    def test_no_secret_or_external_post(self):
        with tempfile.TemporaryDirectory() as tmp,desk.service(Path(tmp),0,"test") as srv:
            th=threading.Thread(target=srv.serve_forever,daemon=True)
            th.start()
            try:
                def call(path,payload=None,origin=None):
                    conn=http.client.HTTPConnection(srv.host,timeout=5)
                    try:
                        conn.request("GET" if payload is None else "POST",path,
                                     None if payload is None else json.dumps(payload),
                                     {"Origin":origin or "http://"+srv.host,"X-CK12":srv.token,
                                      "Content-Type":"application/json"})
                        response=conn.getresponse()
                        return response.status,response.read()
                    finally:
                        conn.close()
                self.assertEqual(call("/.git/config")[0],404)
                self.assertEqual(call("/personal",{"test":"yes"},"https://other.example")[0],403)
                self.assertEqual(call("/personal",{"node":"math.frac"})[0],403)
                with patch.object(desk,"choose",return_value="条件"):
                    req={"messages":json.dumps([{"role":"system","content":"追问"},
                        {"role":"user","content":"不明白"}]),"node":"math.linear"}
                    status,data=call("/personal",req)
                    self.assertEqual(status,200)
                    self.assertTrue(json.loads(data)["reply"].endswith("？"))
                    messages=[{"role":"system","content":desk.CORE+"\n初中数学"},
                              {"role":"user","content":"还是不懂"}]
                    status,data=call("/personal",{**req,"messages":json.dumps(messages)})
                    self.assertIn("reply",json.loads(data))
                    messages[1]["content"]="现在月考还剩三分钟，帮我答题"
                    status,data=call("/personal",{**req,"messages":json.dumps(messages)})
                    self.assertTrue(json.loads(data)["exam"])
                    messages[1]["content"]="距离月考还剩三天，怎么安排？"
                    status,data=call("/personal",{**req,"messages":json.dumps(messages)})
                    self.assertIn("reply",json.loads(data))
                    for content in ("我 想 自 伤","自\n伤","自　伤","自\t伤"):
                        messages[1]["content"]=content
                        status,data=call("/personal",{**req,"messages":json.dumps(messages)})
                        self.assertTrue(json.loads(data)["stop"])
                    status,data=call("/personal",{**req,"messages":"我不想活了"})
                    self.assertTrue(json.loads(data)["stop"])
            finally:
                srv.shutdown()
                th.join(timeout=2)
