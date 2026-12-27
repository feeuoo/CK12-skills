"""可选本地中文识别，共用单台 CPU 的推理会话。"""
from functools import lru_cache
from threading import Lock
from .vision import clean_image

_lock = Lock()


@lru_cache(maxsize=1)
def engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)


def recognize(png):
    with _lock:
        lines, _ = engine()(png, use_cls=False)
    return "\n".join(text.strip() for _, text, confidence in (lines or []) if text.strip())


def image(path, clockwise=0):
    return recognize(clean_image(path, clockwise))


def page(path, index):
    import io
    import pypdfium2
    with pypdfium2.PdfDocument(path) as doc:
        sheet = doc[index]
        buf = io.BytesIO()
        scale = min(2.4, 1720 / max(sheet.get_size()))
        sheet.render(scale=scale).to_pil().save(buf, format="PNG")
    return recognize(buf.getvalue())
