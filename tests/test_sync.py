"""模拟版本库与进程，验证未经审核或错误地址不会推送。"""
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from ck12 import sync


class SyncTests(unittest.TestCase):
    def preview(self, approved=False, duplicate=False, path="docs/design.md"):
        head,base="a"*40,"b"*40
        args=["sync"]+(["--publish-reviewed",head] if approved else [])
        def fake(*cmd):
            if cmd[0]=="remote":
                return sync.PUBLIC+("\nhttps://example.org/no.git" if duplicate else "")
            if cmd[0]=="rev-parse":
                return head if cmd[1]=="HEAD" else base
            if cmd[0]=="diff":
                return path
            if cmd[0]=="rev-list":
                return head+" "+base
            if cmd[0]=="ls-remote" and cmd[-1]=="refs/heads/main":
                return base+" refs/heads/main"
            return ""
        with patch("sys.argv",args),patch.object(sync,"git",side_effect=fake),patch("subprocess.run") as run,redirect_stdout(io.StringIO()):
            sync.main()
            return [call.args[0] for call in run.call_args_list]

    def test_unauthorized(self):
        self.assertEqual(self.preview(),[])
        with self.assertRaises(SystemExit):
            self.preview(True,True)
        with self.assertRaises(SystemExit):
            self.preview(True,path="data/CK12-私有记录-1.json")

    def test_reviewed(self):
        calls=self.preview(True)
        self.assertIn("unittest",calls[0])
        self.assertEqual(calls[1][:3],["git","push",sync.PUBLIC])
        self.assertTrue(calls[1][-1].endswith("refs/heads/review/ck12-"+"a"*12))
