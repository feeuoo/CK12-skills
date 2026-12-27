"""Windows 中文 OCR。使用系统已有语言，逐页在内存中识别。"""
import asyncio
from functools import lru_cache
import re


@lru_cache(maxsize=1)
def engine():
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.globalization import Language
    reader = OcrEngine.try_create_from_language(Language("zh-Hans-CN"))
    if not reader:
        raise ValueError("未找到 Windows 简体中文 OCR 语言包")
    return reader


async def read(picture):
    from winrt.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat
    from winrt.windows.storage.streams import DataWriter
    gray = picture.convert("L")
    writer = DataWriter()
    writer.write_bytes(gray.tobytes())
    bitmap = SoftwareBitmap.create_copy_from_buffer(
        writer.detach_buffer(), BitmapPixelFormat.GRAY8, gray.width, gray.height)
    try:
        result = await engine().recognize_async(bitmap)
        text = "\n".join(line.text for line in result.lines)
        return re.sub(r"(?<=[\u3400-\u9fff]) +(?=[\u3400-\u9fff])", "", text).strip()
    finally:
        bitmap.close()
        writer.close()


def page(path, index):
    import pypdfium2
    with pypdfium2.PdfDocument(path) as doc:
        sheet = doc[index]
        scale = min(2.5, 1550 / max(sheet.get_size()))
        picture = sheet.render(scale=scale).to_pil()
        text = asyncio.run(read(picture))
        if len(text) < 70:
            for angle in (90, -90):
                rotated = asyncio.run(read(picture.rotate(angle, expand=True)))
                if len(rotated) > len(text) + 35:
                    text = rotated
                    if len(text) >= 160:
                        break
        return text
