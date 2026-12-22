import io
import re
import zipfile
import xml.etree.ElementTree as ET
from pypdf import PdfReader

W = "{http://schemas.openxml formats.org/wordprocessingml/2006/main}"


def extract_pdf_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def extract_docx_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml_data = z.read("word/document.xml")
    root = ET.fromstring(xml_data)
    paragraphs = []
    for p in root.iter(W + "p"):
        text = "".join(t.text or "" for t in p.iter(W + "t"))
        if text.strip():
            paragraphs.append(text)
    return "\n".join(paragraphs)


def clean_text(text: str) -> str:
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_resume(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        raw = extract_pdf_text(data)
    elif name.endswith(".docx"):
        raw = extract_docx_text(data)
    else:
        raise ValueError("Unsupported file type. Please upload a PDF or DOCX.")
    return clean_text(raw)