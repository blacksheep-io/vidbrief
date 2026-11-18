"""Smoke tests for the PDF generator."""

from __future__ import annotations

from app.services.ai.engine import (
    DocumentSection,
    GeneratedDocument,
    ReadingDepth,
)
from app.services.pdf.generator import PDFGenerator


def _sample_document() -> GeneratedDocument:
    section = DocumentSection(
        title="Main Topic",
        content="Body paragraph with **bold** markdown that must be stripped.",
        subsections=[DocumentSection(title="Subtopic", content="Sub detail.")],
    )
    return GeneratedDocument(
        title="Test Video Title",
        summary="Executive summary paragraph.",
        sections=[section],
        key_takeaways=["Takeaway one", "Takeaway two"],
        topics=[{"name": "Topic A", "mentioned_count": 3}],
        definitions=[{"term": "Widget", "definition": "A small gadget."}],
        reading_depth=ReadingDepth.SMART_NOTES,
        source_language="en",
        output_language="en",
    )


def test_generate_pdf(tmp_path):
    generator = PDFGenerator()
    out = generator.generate(_sample_document(), tmp_path / "out" / "summary.pdf")

    assert out.is_file()
    raw = out.read_bytes()
    assert raw.startswith(b"%PDF"), "output must be a PDF file"
    assert len(raw) > 1000, "PDF should contain real content"
    assert b"Test Video Title" in raw or b"Test" in raw


def test_generate_pdf_without_optional_fields(tmp_path):
    generator = PDFGenerator()
    document = GeneratedDocument(
        title="Minimal",
        summary="Just a summary.",
        reading_depth=ReadingDepth.QUICK_BRIEF,
    )
    out = generator.generate(document, tmp_path / "minimal.pdf")
    assert out.read_bytes().startswith(b"%PDF")


def test_pdf_escaping_special_characters(tmp_path):
    generator = PDFGenerator()
    document = GeneratedDocument(
        title="A <b> & <i> Title",
        summary="Summary with <angle> brackets & ampersands.",
    )
    out = generator.generate(document, tmp_path / "escape.pdf")
    assert out.read_bytes().startswith(b"%PDF")
