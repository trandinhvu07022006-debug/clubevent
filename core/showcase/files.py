"""Tệp đính kèm nhỏ cho bộ trình diễn, tạo tại chỗ để không phải đưa tệp mẫu vào Git."""
import io
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from django.conf import settings
from django.core.files.base import ContentFile

_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" '
    'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'
)
_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Target="word/document.xml" '
    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"/></Relationships>'
)


def docx(name: str, title: str, lines) -> ContentFile:
    """Tài liệu Word tối thiểu: một tiêu đề và các đoạn văn."""
    def paragraph(text, style=""):
        return f"<w:p><w:r>{style}<w:t xml:space=\"preserve\">{escape(text)}</w:t></w:r></w:p>"

    body = paragraph(title, '<w:rPr><w:b/><w:sz w:val="32"/></w:rPr>') + "".join(paragraph(line) for line in lines)
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", _TYPES)
        archive.writestr("_rels/.rels", _RELS)
        archive.writestr("word/document.xml", document)
    return ContentFile(buffer.getvalue(), name=name)


def picture(name: str = "kmg-acoustic-session.webp") -> ContentFile:
    """Ảnh minh họa có sẵn trong mã nguồn."""
    return ContentFile((Path(settings.BASE_DIR) / "static" / "img" / name).read_bytes(), name=name)
