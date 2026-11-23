"""
VidBrief - PDF Document Generator
Renders a GeneratedDocument into a styled PDF using reportlab.
"""
from __future__ import annotations

import html
import logging
import re
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from app.core.config import settings
from app.services.ai.engine import DocumentSection, GeneratedDocument

logger = logging.getLogger(__name__)

# ── Fonts ─────────────────────────────────────────────────────────────────
# TTF files placed in PDF_FONT_DIR (e.g. Noto Sans) are registered for wide
# script coverage (Bengali, etc.). Without them we fall back to Helvetica.
_FONT_CANDIDATES = {
    "regular": ("NotoSans-Regular.ttf", "DejaVuSans.ttf", "NotoSansBengali-Regular.ttf"),
    "bold": ("NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf", "NotoSansBengali-Bold.ttf"),
    "italic": ("NotoSans-Italic.ttf", "DejaVuSans-Oblique.ttf"),
    "bold_italic": ("NotoSans-BoldItalic.ttf", "DejaVuSans-BoldOblique.ttf"),
}


def _escape(text: str) -> str:
    """Escape text for reportlab's XML-ish paragraph markup."""
    return html.escape(text, quote=False)


def _strip_markdown(text: str) -> str:
    """Remove common markdown symbols that reportlab cannot render."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"__(.+?)__", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
    return text


class PDFGenerator:
    """Render a :class:`GeneratedDocument` into a styled PDF file."""

    def __init__(self, font_dir: Optional[str | Path] = None):
        if font_dir:
            font_path = Path(font_dir)
        else:
            bundled = Path(__file__).parent / "fonts"
            cfg_path = Path(settings.PDF_FONT_DIR)
            font_path = cfg_path if cfg_path.is_dir() else bundled
        self.font_dir = font_path
        self._fonts: dict[str, str] = {}
        self._register_fonts()
        self._styles = self._build_styles()

    # ── Font registration ──────────────────────────────────────────────
    def _register_fonts(self) -> None:
        for alias, candidates in _FONT_CANDIDATES.items():
            for name in candidates:
                path = self.font_dir / name
                if path.is_file():
                    try:
                        font_name = f"VidBrief-{alias}"
                        pdfmetrics.registerFont(TTFont(font_name, str(path)))
                        self._fonts[alias] = font_name
                        break
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("Failed to register font %s: %s", path, exc)
        if not self._fonts:
            logger.info(
                "No custom fonts found in %s; using Helvetica. "
                "Drop TTFs (e.g. Noto Sans) there for full script coverage.",
                self.font_dir,
            )

    def _font(self, alias: str) -> str:
        return self._fonts.get(alias, "Helvetica")

    # ── Styles ─────────────────────────────────────────────────────────
    def _build_styles(self) -> dict[str, ParagraphStyle]:
        base = self._font("regular")
        bold = self._font("bold")
        italic = self._font("italic") if self._fonts.get("italic") else base

        return {
            "title": ParagraphStyle(
                "VidBriefTitle",
                fontName=bold,
                fontSize=21,
                leading=26,
                alignment=TA_CENTER,
                spaceAfter=4 * mm,
                textColor=colors.HexColor("#1e293b"),
            ),
            "meta": ParagraphStyle(
                "VidBriefMeta",
                fontName=base,
                fontSize=8.5,
                leading=12,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#64748b"),
                spaceAfter=4 * mm,
            ),
            "h2": ParagraphStyle(
                "VidBriefH2",
                fontName=bold,
                fontSize=13.5,
                leading=17,
                spaceBefore=5 * mm,
                spaceAfter=2.5 * mm,
                textColor=colors.HexColor("#0f172a"),
            ),
            "h3": ParagraphStyle(
                "VidBriefH3",
                fontName=bold,
                fontSize=11.5,
                leading=15,
                spaceBefore=3.5 * mm,
                spaceAfter=1.8 * mm,
                textColor=colors.HexColor("#334155"),
            ),
            "body": ParagraphStyle(
                "VidBriefBody",
                fontName=base,
                fontSize=10,
                leading=14.5,
                spaceAfter=2.2 * mm,
                textColor=colors.HexColor("#1f2937"),
            ),
            "bullet": ParagraphStyle(
                "VidBriefBullet",
                fontName=base,
                fontSize=10,
                leading=14,
                leftIndent=6 * mm,
                bulletIndent=2 * mm,
                spaceAfter=1.4 * mm,
                textColor=colors.HexColor("#1f2937"),
            ),
            "italic": ParagraphStyle(
                "VidBriefItalic",
                fontName=italic,
                fontSize=10,
                leading=14,
                spaceAfter=2.2 * mm,
                textColor=colors.HexColor("#475569"),
            ),
        }

    # ── Document build ─────────────────────────────────────────────────
    def generate(
        self,
        document: GeneratedDocument,
        output_path: str | Path,
    ) -> Path:
        """Write the document to ``output_path`` and return it."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        styles = self._styles
        story = [
            Paragraph(_escape(_strip_markdown(document.title or "VidBrief Document")), styles["title"]),
            Spacer(1, 2 * mm),
            HRFlowable(
                width="100%",
                thickness=0.7,
                color=colors.HexColor("#cbd5e1"),
                spaceAfter=4 * mm,
            ),
        ]

        # Meta line
        depth_label = (document.reading_depth.value if hasattr(document.reading_depth, "value") else str(document.reading_depth))
        meta_parts = [
            f"Reading depth: {depth_label.replace('_', ' ').title()}",
            f"Source language: {document.source_language or 'unknown'}",
            f"Output language: {document.output_language or 'same'}",
        ]
        story.append(
            Paragraph(
                _escape(" · ".join(meta_parts)),
                styles["meta"],
            )
        )

        # Summary
        if document.summary:
            story.append(Paragraph(_escape("Summary"), styles["h2"]))
            for para in document.summary.strip().split("\n\n"):
                if para.strip():
                    story.append(Paragraph(_escape(_strip_markdown(para.strip())), styles["body"]))

        # Key takeaways
        if document.key_takeaways:
            story.append(Paragraph(_escape("Key Takeaways"), styles["h2"]))
            for takeaway in document.key_takeaways:
                story.append(
                    Paragraph(
                        _escape(_strip_markdown(takeaway)),
                        styles["bullet"],
                        bulletText="•",
                    )
                )

        # Definitions
        if document.definitions:
            story.append(Paragraph(_escape("Key Terms & Definitions"), styles["h2"]))
            for entry in document.definitions:
                term = entry.get("term", "") if isinstance(entry, dict) else str(entry)
                definition = entry.get("definition", "") if isinstance(entry, dict) else ""
                story.append(
                    Paragraph(
                        f"<b>{_escape(str(term))}</b> — {_escape(_strip_markdown(str(definition)))}",
                        styles["body"],
                    )
                )

        # Sections
        if document.sections:
            story.append(PageBreak())
            story.append(Paragraph(_escape("Full Notes"), styles["h2"]))
            for section in document.sections:
                story.append(Paragraph(_escape(_strip_markdown(section.title)), styles["h2"]))
                if section.content:
                    for para in section.content.strip().split("\n\n"):
                        if para.strip():
                            story.append(
                                Paragraph(_escape(_strip_markdown(para.strip())), styles["body"])
                            )
                for sub in section.subsections:
                    story.append(Paragraph(_escape(_strip_markdown(sub.title)), styles["h3"]))
                    if sub.content:
                        for para in sub.content.strip().split("\n\n"):
                            if para.strip():
                                story.append(
                                    Paragraph(_escape(_strip_markdown(para.strip())), styles["body"])
                                )

        # Footer note
        story.append(Spacer(1, 6 * mm))
        story.append(
            Paragraph(
                _escape("Generated by VidBrief — AI-powered video & audio knowledge extraction."),
                styles["italic"],
            )
        )

        doc = SimpleDocTemplate(
            str(out),
            pagesize=A4,
            title=document.title or "VidBrief Document",
            author="VidBrief",
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
        )
        doc.build(story)
        logger.info("Generated PDF: %s", out)
        return out
