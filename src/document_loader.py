from pathlib import Path

import fitz
import pandas as pd
from docx import Document


SUPPORTED_EXTENSIONS = {".txt", ".md", ".docx", ".pdf", ".xlsx", ".csv"}


def load_uploaded_file(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {suffix}")

    if suffix in {".txt", ".md"}:
        return content.decode("utf-8", errors="ignore")

    temp_path = Path("data") / "uploads" / filename
    temp_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path.write_bytes(content)

    if suffix == ".docx":
        return _load_docx(temp_path)
    if suffix == ".pdf":
        return _load_pdf(temp_path)
    if suffix in {".xlsx", ".csv"}:
        return _load_table(temp_path)

    return ""


def _load_docx(path: Path) -> str:
    doc = Document(path)
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def _load_pdf(path: Path) -> str:
    pieces: list[str] = []
    with fitz.open(path) as pdf:
        for page in pdf:
            pieces.append(page.get_text())
    return "\n".join(pieces)


def _load_table(path: Path) -> str:
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path)
    else:
        df = pd.read_excel(path)
    return df.to_markdown(index=False)
