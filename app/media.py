from html import escape
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
import uuid

from PIL import Image, UnidentifiedImageError
from starlette.datastructures import UploadFile

UPLOADS_DIR = Path(__file__).resolve().parent / "static" / "uploads"
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB

ALLOWED_IMAGE_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png",
}

ALLOWED_HTML_TAGS = frozenset({
    "b", "strong", "i", "em", "p", "br", "ul", "ol", "li"
})

VOID_HTML_TAGS = frozenset({
    "br"
})


def verify_image_extension(data: bytes) -> str | None:
    try:
        with Image.open(BytesIO(data)) as img:
            img.verify()
            return ALLOWED_IMAGE_FORMATS.get(img.format)
    except (UnidentifiedImageError, OSError):
        return None
    

async def save_uploaded_image(
    upload: UploadFile | None,
    *,
    invalid_format_error: str,
    too_large_error: str
) -> str | None:
    if upload is None or not upload.filename:
        return None
    data = await upload.read(MAX_IMAGE_BYTES + 1)
    if not data:
        return None
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError(too_large_error)
    
    ext = verify_image_extension(data)
    if ext is None:
        raise ValueError(invalid_format_error)
    
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    (UPLOADS_DIR / filename).write_bytes(data)
    return f"uploads/{filename}"


def remove_uploaded_image(img_path: str | None) -> None:
    if not img_path or not img_path.startswith("uploads/"):
        return
    target = (UPLOADS_DIR / Path(img_path).name).resolve()
    if target.parent == UPLOADS_DIR.resolve() and target.is_file():
        target.unlink()
        

class _HtmlSanitizer(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._open_stack: list[str] = []
        self._skip_depth = 0
        
    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "iframe", "object", "embed"}:
            self._skip_depth += 1
            return
        if self._skip_depth > 0 or tag not in ALLOWED_HTML_TAGS:
            return
        if tag in VOID_HTML_TAGS:
            self._parts.append(f"<{tag}>")
        else:
            self._open_stack.append(tag)
            self._parts.append(f"<{tag}>")
            
    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "iframe", "object", "embed"}:
            self._skip_depth -= 1
            return
        if self._skip_depth > 0 or tag not in ALLOWED_HTML_TAGS or tag in VOID_HTML_TAGS:
            return
        if tag in self._open_stack:
            while self._open_stack:
                top = self._open_stack.pop()
                self._parts.append(f"</{top}>")
                if top == tag:
                    break
                
    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._parts.append(escape(data, quote=False))
            
    def get_html(self) -> str:
        while self._open_stack:
            self._parts.append(f"</{self._open_stack.pop()}>")
        return "".join(self._parts).strip()
    

def sanitize_description_html(raw_html: str) -> str:
    if not raw_html or not raw_html.strip():
        return ""
    parser = _HtmlSanitizer()
    parser.feed(raw_html)
    parser.close()
    return parser.get_html()
        