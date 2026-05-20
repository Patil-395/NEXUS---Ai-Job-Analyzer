from __future__ import annotations

from pathlib import Path

try:
    from docx import Document
except ImportError:
    Document = None

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None


class ResumeParser:
    def parse(self, resume_path: Path) -> str:
        if not resume_path.exists():
            raise FileNotFoundError(resume_path)

        suffix = resume_path.suffix.lower()
        if suffix == ".pdf":
            return self._parse_pdf(resume_path)
        if suffix == ".docx":
            return self._parse_docx(resume_path)
        if suffix in {".txt", ".md"}:
            return resume_path.read_text(encoding="utf-8")

        raise ValueError(f"Unsupported resume format: {suffix}")

    @staticmethod
    def _parse_pdf(path: Path) -> str:
        if PdfReader is None:
            raise RuntimeError("Install pypdf to parse PDF resumes, or paste resume text instead.")
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()

    @staticmethod
    def _parse_docx(path: Path) -> str:
        if Document is None:
            raise RuntimeError("Install python-docx to parse DOCX resumes, or paste resume text instead.")
        document = Document(str(path))
        return "\n".join(paragraph.text for paragraph in document.paragraphs).strip()
