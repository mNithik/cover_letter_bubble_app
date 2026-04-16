from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.shared import Pt
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas


def build_docx_bytes(letter_text: str, full_name: str) -> bytes:
    document = Document()
    normal_style = document.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)

    title = document.add_paragraph(full_name or "Cover Letter")
    title.runs[0].bold = True
    document.add_paragraph("")

    for line in letter_text.splitlines():
        if line.strip():
            document.add_paragraph(line.rstrip())
        else:
            # Preserve intentional blank lines from pasted content.
            document.add_paragraph("")

    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def build_pdf_bytes(letter_text: str) -> bytes:
    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=LETTER)
    width, height = LETTER
    left = 72
    top = height - 72
    line_height = 14

    y = top
    for raw_line in letter_text.splitlines():
        if not raw_line.strip():
            y -= line_height
            if y <= 72:
                pdf.showPage()
                y = top
            continue
        for line in _wrap_line(raw_line.rstrip(), max_chars=95):
            if y <= 72:
                pdf.showPage()
                y = top
            pdf.drawString(left, y, line)
            y -= line_height

    pdf.save()
    return stream.getvalue()


def _wrap_line(text: str, max_chars: int) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if len(trial) <= max_chars:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines
