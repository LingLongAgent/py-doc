"""ReportLab letter renderer for DIN 5008 Form A and Form B.

This module owns *where things go on the page*; it asks :mod:`geometry` for every
millimetre and never hard-codes a position. A document type (invoice, offer, …)
describes *what* to print by filling a :class:`LetterContent` and providing a
``draw_body`` callback; this renderer arranges the common letter scaffold around
it: the address field (window-envelope compatible), the right-aligned
Informationsblock, the fold/hole marks, the bold Betreff, and the footer.

The single difference between Form A and Form B is vertical placement of the
address field and fold marks — and that comes entirely from
``geometry_for(form)``, so the same code renders both forms correctly.
"""

from __future__ import annotations

import io
from collections.abc import Callable
from dataclasses import dataclass, field

from reportlab.pdfgen.canvas import Canvas

from py_doc.geometry import (
    ADDRESS_FIELD_LEFT_MM,
    BODY_LEFT_MARGIN_MM,
    BODY_RIGHT_MARGIN_MM,
    HOLE_MARK_MM,
    PAGE_HEIGHT_MM,
    PAGE_WIDTH_MM,
    Form,
    geometry_for,
    mm_to_pt,
    y_from_top_pt,
)
from py_doc.model import DocumentMeta, Party, Sender

FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"

BODY_FONT_SIZE = 10
SMALL_FONT_SIZE = 7
LINE_HEIGHT_MM = 4.6  # ~ single line spacing at 10 pt

# Footer baseline near the bottom edge (mm from top), same for both forms.
FOOTER_BOTTOM_MM = 287.0


@dataclass
class Cursor:
    """A moving baseline for body text, measured in mm from the top of the page.

    Keeping the cursor in millimetres (not points) lets body-drawing code speak
    the same units as :mod:`geometry`; the renderer converts when it draws.
    """

    canvas: Canvas
    y_mm: float
    left_mm: float = BODY_LEFT_MARGIN_MM
    right_mm: float = PAGE_WIDTH_MM - BODY_RIGHT_MARGIN_MM

    def text(self, text: str, *, font: str = FONT, size: int = BODY_FONT_SIZE) -> None:
        """Draw one left-aligned line at the cursor and advance one line down."""
        self.canvas.setFont(font, size)
        self.canvas.drawString(mm_to_pt(self.left_mm), y_from_top_pt(self.y_mm), text)
        self.newline()

    def newline(self, lines: float = 1.0) -> None:
        """Move the cursor down by ``lines`` line heights without drawing."""
        self.y_mm += LINE_HEIGHT_MM * lines

    @property
    def content_width_mm(self) -> float:
        return self.right_mm - self.left_mm


@dataclass
class LetterContent:
    """Everything a concrete document hands to :func:`render_letter`.

    ``draw_body`` receives a :class:`Cursor` positioned just under the Betreff and
    is free to draw the document-specific content (tables, clauses, …). The
    renderer supplies the surrounding scaffold.
    """

    sender: Sender
    recipient: Party
    meta: DocumentMeta
    draw_body: Callable[[Cursor], None]
    return_address: str | None = None  # the small line above the recipient
    closing: str | None = None  # e.g. "Mit freundlichen Grüßen"
    signature_name: str | None = None
    footer_lines: list[str] = field(default_factory=list)


def _draw_marks(canvas: Canvas, form: Form) -> None:
    """Draw the two Falzmarken and the central Lochmarke as thin left-edge ticks.

    These help when folding the letter for a window envelope and when punching it
    for a binder; they are short horizontal strokes at the very left of the page.
    """
    geometry = geometry_for(form)
    canvas.setLineWidth(0.3)
    fold_tick_mm = 5.0
    hole_tick_mm = 8.0
    for mark_mm in (geometry.first_fold_mark_mm, geometry.second_fold_mark_mm):
        y = y_from_top_pt(mark_mm)
        canvas.line(0, y, mm_to_pt(fold_tick_mm), y)
    # Lochmarke at the vertical centre is drawn slightly longer to stand out.
    y_hole = y_from_top_pt(HOLE_MARK_MM)
    canvas.line(0, y_hole, mm_to_pt(hole_tick_mm), y_hole)


def _draw_address_field(canvas: Canvas, content: LetterContent, form: Form) -> None:
    """Print the return-address line and the recipient inside the address field."""
    geometry = geometry_for(form)
    left_pt = mm_to_pt(ADDRESS_FIELD_LEFT_MM)

    # Rücksendeangabe: a small one-line return address at the top of the field.
    return_line = content.return_address or _default_return_address(content.sender)
    if return_line:
        canvas.setFont(FONT, SMALL_FONT_SIZE)
        canvas.drawString(
            left_pt,
            y_from_top_pt(geometry.address_field_top_mm + 3.0),
            return_line,
        )

    # Recipient (Anschriftzone) starts below the return/remark zone.
    canvas.setFont(FONT, BODY_FONT_SIZE)
    y_mm = geometry.recipient_zone_top_mm + 2.0
    for line in content.recipient.address_lines():
        canvas.drawString(left_pt, y_from_top_pt(y_mm), line)
        y_mm += LINE_HEIGHT_MM


def _default_return_address(sender: Sender) -> str:
    """One-line return address built from the sender, separated by middle dots."""
    party = sender.party
    parts = [
        party.company or party.name,
        party.street,
        " ".join(p for p in (party.postal_code, party.city) if p),
    ]
    return " · ".join(part for part in parts if part)


def _draw_info_block(canvas: Canvas, content: LetterContent, form: Form) -> None:
    """Print the right-aligned Informationsblock: sender contact + meta fields.

    The block sits to the right of the address field and lists the date plus the
    per-document fields (invoice number, customer number, …) as label/value rows.
    """
    geometry = geometry_for(form)
    right_pt = mm_to_pt(PAGE_WIDTH_MM - BODY_RIGHT_MARGIN_MM)
    y_mm = geometry.address_field_top_mm

    rows: list[tuple[str, str]] = []
    party = content.sender.party
    if party.contact:
        rows.append(("Ansprechpartner", party.contact))
    if party.phone:
        rows.append(("Telefon", party.phone))
    if party.email:
        rows.append(("E-Mail", party.email))
    rows.append(("Datum", content.meta.date))
    rows.extend(content.meta.info_fields)

    canvas.setFont(FONT, SMALL_FONT_SIZE)
    for label, value in rows:
        text = f"{label}: {value}"
        canvas.drawRightString(right_pt, y_from_top_pt(y_mm), text)
        y_mm += LINE_HEIGHT_MM * 0.85


def _draw_subject(canvas: Canvas, content: LetterContent, form: Form) -> float:
    """Print the bold Betreff (no "Betreff:" label) and return its baseline mm."""
    geometry = geometry_for(form)
    # The subject sits a fixed gap below the address field bottom, so Form B —
    # whose field is lower — pushes the subject (and body) down with it.
    subject_mm = geometry.address_field_bottom_mm + 18.0
    canvas.setFont(FONT_BOLD, BODY_FONT_SIZE + 1)
    canvas.drawString(
        mm_to_pt(BODY_LEFT_MARGIN_MM),
        y_from_top_pt(subject_mm),
        content.meta.subject,
    )
    return subject_mm


def _draw_footer(canvas: Canvas, content: LetterContent) -> None:
    """Print the optional footer block (bank / tax line) centred at the bottom."""
    if not content.footer_lines:
        return
    canvas.setFont(FONT, SMALL_FONT_SIZE)
    centre_pt = mm_to_pt(PAGE_WIDTH_MM / 2)
    y_mm = FOOTER_BOTTOM_MM - LINE_HEIGHT_MM * (len(content.footer_lines) - 1)
    for line in content.footer_lines:
        canvas.drawCentredString(centre_pt, y_from_top_pt(y_mm), line)
        y_mm += LINE_HEIGHT_MM


def render_letter(content: LetterContent, form: Form | str) -> bytes:
    """Render a complete DIN 5008 letter and return the PDF as bytes.

    The scaffold (address field, info block, marks, subject, footer) is drawn
    here; ``content.draw_body`` fills the body between subject and footer.
    """
    form = Form(form)
    buffer = io.BytesIO()
    canvas = Canvas(
        buffer,
        pagesize=(mm_to_pt(PAGE_WIDTH_MM), mm_to_pt(PAGE_HEIGHT_MM)),
    )

    _draw_marks(canvas, form)
    _draw_address_field(canvas, content, form)
    _draw_info_block(canvas, content, form)
    subject_mm = _draw_subject(canvas, content, form)

    # Body starts two line heights below the subject.
    cursor = Cursor(canvas, y_mm=subject_mm + LINE_HEIGHT_MM * 2)
    content.draw_body(cursor)

    if content.closing:
        cursor.newline()
        cursor.text(content.closing)
        cursor.newline(2)  # space for a handwritten signature
        if content.signature_name:
            cursor.text(content.signature_name)

    _draw_footer(canvas, content)

    canvas.showPage()
    canvas.save()
    return buffer.getvalue()
