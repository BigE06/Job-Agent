# app/services/pdf.py
from __future__ import annotations
import io
from typing import Iterable
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics

PAGE = A4
LEFT_RIGHT_MARGIN = 36  # pts (~0.5")
TOP_BOTTOM_MARGIN = 36
LINE_GAP = 16            # line height in pts
FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
FS_TITLE = 14
FS_BODY = 11

def _wrap_lines(text: str, max_width: float, font: str, size: int) -> Iterable[str]:
    """
    Simple width-based word wrap using ReportLab's stringWidth.
    """
    words = text.split()
    if not words:
        yield ""
        return
    line = ""
    sw = pdfmetrics.stringWidth
    for w in words:
        candidate = w if not line else line + " " + w
        if sw(candidate, font, size) <= max_width:
            line = candidate
        else:
            if line:
                yield line
            # very long single word: hard-break
            while sw(w, font, size) > max_width and len(w) > 1:
                # binary split (rough)
                k = max(1, int(len(w) * max_width / (sw(w, font, size) + 1)))
                yield w[:k]
                w = w[k:]
            line = w
    if line:
        yield line

def make_cover_letter_pdf_bytes(*, company: str, role: str, cover_text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=PAGE)
    width, height = PAGE
    x = LEFT_RIGHT_MARGIN
    y = height - TOP_BOTTOM_MARGIN

    # Title
    c.setFont(FONT_BOLD, FS_TITLE)
    title = f"Apply Packet — {role} at {company}"
    c.drawString(x, y, title)
    y -= LINE_GAP * 1.5

    # Body
    c.setFont(FONT, FS_BODY)
    max_w = width - 2 * LEFT_RIGHT_MARGIN
    for para in cover_text.splitlines():
        for line in _wrap_lines(para, max_w, FONT, FS_BODY):
            if y < TOP_BOTTOM_MARGIN + LINE_GAP:
                c.showPage()
                c.setFont(FONT, FS_BODY)
                y = height - TOP_BOTTOM_MARGIN
            c.drawString(x, y, line)
            y -= LINE_GAP
        y -= LINE_GAP * 0.5  # paragraph spacing

    c.showPage()
    c.save()
    return buf.getvalue()
