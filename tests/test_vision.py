"""图片转写的离线测试。只用合成图片和模拟 OCR 结果。"""

from contextlib import redirect_stdout, redirect_stderr
from importlib.util import find_spec
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ck12 import vision


class PhotoTests(unittest.TestCase):
    def cli(self, *args, status=0):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            result = vision.main(list(args))
        self.assertEqual(result, status, output.getvalue())
        return output.getvalue()

    def test_consent_before_read(self):
        with patch.object(vision, "recognize") as recognize:
            self.assertIn("成人", self.cli("test.jpg", status=1))
            self.cli("test.jpg", "--confirmed", "--manual", status=1)
            recognize.assert_not_called()

    def test_manual_without_engine(self):
        with patch.object(vision.sys, "stdin", io.StringIO("题干\n作答〔?〕\n\n隐藏行")):
            output = self.cli("--manual", "--confirmed")
            self.assertIn("题干\n作答〔?〕", output)
            self.assertNotIn("隐藏行", output)
        with patch.object(vision.shutil, "which", return_value=None):
            self.assertIn("--manual", self.cli("test.jpg", "--confirmed", status=1))
        with patch.object(vision, "recognize", return_value="\n\f"):
            self.assertIn("未得到", self.cli("test.jpg", "--confirmed", status=1))
        with patch.object(vision, "recognize", side_effect=subprocess.TimeoutExpired("ocr", 60)):
            self.assertIn("--manual", self.cli("test.jpg", "--confirmed", status=1))

    @unittest.skipUnless(find_spec("PIL"), "需要 Pillow")
    def test_rotation_privacy_limit_and_no_writes(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "single.png"
            original = Image.new("RGBA", (40, 20), (0, 0, 0, 0))
            metadata = Image.Exif()
            metadata[274] = 6
            metadata[315] = "private"
            original.save(source, exif=metadata)
            before = source.read_bytes()
            with patch.object(vision.shutil, "which", return_value="tesseract"), \
                 patch.object(vision.subprocess, "run") as run:
                with patch.object(vision, "MAX_PIXELS", 799):
                    self.assertIn("图片过大", self.cli(str(source), "--confirmed", status=1))
                    run.assert_not_called()
                run.return_value.stdout = "计算 5 − 2".encode()
                self.assertIn("待复核", self.cli(str(source), "--confirmed"))
                self.assertNotIn(str(source), run.call_args.args[0])
                with Image.open(io.BytesIO(run.call_args.kwargs["input"])) as clean:
                    self.assertEqual(clean.size, (20, 40))
                    self.assertFalse(clean.getexif())
                    self.assertEqual(clean.getpixel((0, 0)), (255, 255, 255))
                self.cli(str(source), "--confirmed", "--rotate", "90")
                with Image.open(io.BytesIO(run.call_args.kwargs["input"])) as clean:
                    self.assertEqual(clean.size, (40, 20))
            self.assertEqual(list(Path(tmp).iterdir()), [source])
            self.assertEqual(source.read_bytes(), before)
