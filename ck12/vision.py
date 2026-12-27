"""单张拍题图片的本地文字转写。原图和转写均不写入 CK12 档案。"""

import argparse
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import sys
import unicodedata


MAX_PIXELS = 16_000_000
MAX_BYTES = 24 * 1024 * 1024


def clean_image(path, clockwise):
    from PIL import Image, ImageOps

    if str(path).startswith(("\\\\", "//")):
        raise ValueError("请先将图片保存到本机私人目录")
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("请选择不超过 24 MiB 的单张本机图片")
    try:
        image = Image.open(path, formats=("JPEG", "PNG", "WEBP"))
    except Image.DecompressionBombError as exc:
        raise ValueError("像素过多，请先裁剪单题") from exc
    with image as photo:
        if photo.width * photo.height > MAX_PIXELS or max(photo.size) > 12000:
            raise ValueError("图片过大，请先裁剪至 1600 万像素以内，长边不超过 12000 像素")
        if getattr(photo, "n_frames", 1) != 1:
            raise ValueError("只接受单帧图片")
        oriented = ImageOps.exif_transpose(photo)
        if clockwise:
            oriented = oriented.rotate(-clockwise, expand=True)
        # 只复制可见像素，在白底合并透明度，不转存 EXIF、定位、缩略图或文本块。
        rgba = oriented.convert("RGBA")
        clean = Image.new("RGB", rgba.size, "white")
        clean.paste(rgba, mask=rgba.getchannel("A"))
        buffer = BytesIO()
        clean.save(buffer, format="PNG")
        return buffer.getvalue()


def recognize(path, clockwise):
    executable = shutil.which("tesseract")
    if not executable:
        raise ValueError("未找到 Tesseract，请检查本机安装和 PATH")
    image = clean_image(path, clockwise)
    result = subprocess.run(
        [executable, "stdin", "stdout", "-l", "chi_sim+eng"],
        input=image, capture_output=True, timeout=60, check=True,
    )
    return result.stdout.decode("utf-8")


def manual_entry():
    print("逐行录入已脱敏的题干、选项、图表说明和作答。看不清处写〔?〕，空行结束。")
    lines = []
    for line in sys.stdin:
        if not line.strip():
            break
        lines.append(line.rstrip("\r\n"))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", nargs="?", type=Path, help="单张 JPEG、PNG 或 WebP")
    parser.add_argument("--confirmed", action="store_true", help="成人已确认授权、裁剪和遮挡个人信息")
    parser.add_argument("--manual", action="store_true", help="手工录入，无需图片和识别工具")
    parser.add_argument("--rapid", action="store_true", help="使用本机 RapidOCR 识别中文")
    parser.add_argument("--rotate", type=int, choices=(0, 90, 180, 270), default=0,
                        help="校正照片方向后再顺时针旋转的角度")
    args = parser.parse_args(argv)
    if not args.confirmed:
        print("请先由成人确认已获许可并遮挡个人信息，再加 --confirmed。", file=sys.stderr)
        return 1
    if args.manual == bool(args.image) or (args.manual and (args.rotate or args.rapid)):
        print("请选择一张图片，或只用 --manual 手工录入。", file=sys.stderr)
        return 1
    try:
        if args.rapid:
            from .recognition import image
            raw = image(args.image, args.rotate)
        else:
            raw = manual_entry() if args.manual else recognize(args.image, args.rotate)
        text = "".join(c for c in raw if c in "\n\t" or not unicodedata.category(c).startswith("C")).strip()
        if not text:
            raise ValueError("未得到可核对的文字")
    except (ImportError, OSError, ValueError, SyntaxError, subprocess.SubprocessError) as exc:
        if isinstance(exc, ImportError):
            reason = "请安装 requirements-ocr.txt 中的识别依赖"
        elif isinstance(exc, ValueError) and not isinstance(exc, UnicodeError):
            reason = str(exc)
        else:
            reason = "请检查图片格式、清晰度和本机中英文语言包"
        print(f"{reason}。可改用 python -m ck12.vision --manual --confirmed", file=sys.stderr)
        return 1
    print("【手工录入，待复核】" if args.manual else "【OCR 草稿，待复核】")
    print(text)
    print("请对照原图核对题干、选项、图示、手写作答、单位、负号和上下标。"
          "有疑点请手工补正，确认前不评分、不交给其他技能。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
