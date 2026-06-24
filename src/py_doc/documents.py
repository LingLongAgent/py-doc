"""The four concrete document types, each rendering to a DIN 5008 letter.

Every document is a frozen dataclass exposing ``render(form) -> bytes``. They
share the same machinery: build a :class:`LetterContent` (recipient, meta,
body callback) and hand it to :func:`render_letter`. The body callbacks here are
where each document's character lives — the invoice draws a money table, the
contract draws numbered clauses, and so on.

Money is never touched as a float: every figure shown comes from the integer-
cent helpers in :mod:`model`, formatted at the last moment with ``format_euro``.
"""

from __future__ import annotations

from dataclasses import dataclass

from py_doc.geometry import mm_to_pt, y_from_top_pt
from py_doc.model import (
    DocumentMeta,
    LineItem,
    Party,
    Sender,
    Totals,
    compute_totals,
    format_euro,
    format_percent,
    format_quantity,
)
from py_doc.render import (
    BODY_FONT_SIZE,
    FONT,
    FONT_BOLD,
    Cursor,
    LetterContent,
    render_letter,
)


def _draw_item_table(cursor: Cursor, items: list[LineItem]) -> None:
    """Draw the position table (Pos, Bezeichnung, Menge, Einzelpreis, USt, Gesamt).

    Figures are right-aligned at fixed column edges so the decimal commas line up
    the way they do on a printed invoice. Columns are expressed relative to the
    body's left/right margins so the table stays inside the DIN body area.
    """
    canvas = cursor.canvas
    left = cursor.left_mm
    right = cursor.right_mm

    # Right edges of the numeric columns (mm from left page edge).
    col_gesamt = right
    col_ust = right - 26.0
    col_einzel = right - 42.0
    col_menge = right - 64.0
    col_pos = left
    col_desc = left + 12.0

    def row(pos: str, desc: str, menge: str, einzel: str, ust: str, gesamt: str, *, bold=False):
        font = FONT_BOLD if bold else FONT
        canvas.setFont(font, BODY_FONT_SIZE)
        y = y_from_top_pt(cursor.y_mm)
        canvas.drawString(mm_to_pt(col_pos), y, pos)
        canvas.drawString(mm_to_pt(col_desc), y, desc)
        canvas.drawRightString(mm_to_pt(col_menge), y, menge)
        canvas.drawRightString(mm_to_pt(col_einzel), y, einzel)
        canvas.drawRightString(mm_to_pt(col_ust), y, ust)
        canvas.drawRightString(mm_to_pt(col_gesamt), y, gesamt)
        cursor.newline()

    row("Pos", "Bezeichnung", "Menge", "Einzelpreis", "USt", "Gesamt", bold=True)
    _hline(cursor)
    for index, item in enumerate(items, start=1):
        menge = f"{format_quantity(item.quantity)} {item.unit}"
        row(
            str(index),
            item.description,
            menge,
            format_euro(item.unit_price_cents),
            format_percent(item.vat_rate),
            format_euro(item.net_cents()),
        )
    _hline(cursor)


def _hline(cursor: Cursor) -> None:
    """Draw a thin horizontal rule across the body width at the cursor."""
    canvas = cursor.canvas
    canvas.setLineWidth(0.3)
    y = y_from_top_pt(cursor.y_mm - 1.0)
    canvas.line(mm_to_pt(cursor.left_mm), y, mm_to_pt(cursor.right_mm), y)
    cursor.newline(0.4)


def _draw_totals(cursor: Cursor, totals: Totals) -> None:
    """Draw the Netto / USt-per-rate / Brutto summary, right-aligned."""
    canvas = cursor.canvas
    right = cursor.right_mm
    label_x = right - 42.0

    def summary(label: str, value: str, *, bold=False):
        font = FONT_BOLD if bold else FONT
        canvas.setFont(font, BODY_FONT_SIZE)
        y = y_from_top_pt(cursor.y_mm)
        canvas.drawRightString(mm_to_pt(label_x), y, label)
        canvas.drawRightString(mm_to_pt(right), y, value)
        cursor.newline()

    summary("Netto", format_euro(totals.net_cents))
    for rate in sorted(totals.vat_by_rate, reverse=True):
        summary(f"zzgl. USt {format_percent(rate)}", format_euro(totals.vat_by_rate[rate]))
    summary("Gesamtbetrag", format_euro(totals.gross_cents), bold=True)


def _common_letter(
    document: Invoice | Offer | Contract | PaymentReminder,
    form,
    draw_body,
    *,
    closing: str = "Mit freundlichen Grüßen",
) -> bytes:
    """Assemble the shared LetterContent for a single-recipient document."""
    content = LetterContent(
        sender=document.sender,
        recipient=document.recipient,
        meta=document.meta,
        draw_body=draw_body,
        closing=closing,
        signature_name=document.sender.party.company or document.sender.party.name,
        footer_lines=document.sender.footer_lines(),
    )
    return render_letter(content, form)


@dataclass(frozen=True)
class Invoice:
    """A German invoice (Rechnung): item table, multi-rate VAT summary, due date."""

    sender: Sender
    recipient: Party
    meta: DocumentMeta
    items: list[LineItem]
    payment_terms: str = "Zahlbar innerhalb von 14 Tagen ohne Abzug."

    def totals(self) -> Totals:
        return compute_totals(self.items)

    def render(self, form) -> bytes:
        totals = self.totals()

        def draw_body(cursor: Cursor) -> None:
            cursor.text("vielen Dank für Ihren Auftrag. Wir berechnen Ihnen:")
            cursor.newline()
            _draw_item_table(cursor, self.items)
            cursor.newline()
            _draw_totals(cursor, totals)
            cursor.newline()
            cursor.text(self.payment_terms)

        return _common_letter(self, form, draw_body)


@dataclass(frozen=True)
class Offer:
    """A German offer (Angebot): item table plus a validity ("gültig bis") line."""

    sender: Sender
    recipient: Party
    meta: DocumentMeta
    items: list[LineItem]
    valid_until: str = ""
    intro: str = "gerne unterbreiten wir Ihnen folgendes Angebot:"

    def totals(self) -> Totals:
        return compute_totals(self.items)

    def render(self, form) -> bytes:
        totals = self.totals()

        def draw_body(cursor: Cursor) -> None:
            cursor.text(self.intro)
            cursor.newline()
            _draw_item_table(cursor, self.items)
            cursor.newline()
            _draw_totals(cursor, totals)
            cursor.newline()
            if self.valid_until:
                cursor.text(f"Dieses Angebot ist gültig bis {self.valid_until}.")

        return _common_letter(self, form, draw_body)


@dataclass(frozen=True)
class Contract:
    """A two-party contract (Vertrag): intro, numbered § clauses, two signatures."""

    sender: Sender
    recipient: Party
    meta: DocumentMeta
    clauses: list[tuple[str, str]]  # (title, text) per §
    intro: str = "Zwischen den nachstehenden Parteien wird folgender Vertrag geschlossen:"
    party_a_label: str = "Auftraggeber"
    party_b_label: str = "Auftragnehmer"

    def render(self, form) -> bytes:
        def draw_body(cursor: Cursor) -> None:
            cursor.text(self.intro)
            cursor.newline()
            cursor.text(f"{self.party_a_label}: {self.sender.party.name}")
            cursor.text(f"{self.party_b_label}: {self.recipient.name}")
            cursor.newline()
            for index, (title, text) in enumerate(self.clauses, start=1):
                cursor.text(f"§ {index} {title}", font=FONT_BOLD)
                for line in _wrap(text, cursor):
                    cursor.text(line)
                cursor.newline()
            _draw_signature_lines(cursor, self.party_a_label, self.party_b_label)

        # A contract is not signed off with "Mit freundlichen Grüßen".
        return _common_letter(self, form, draw_body, closing="")


@dataclass(frozen=True)
class PaymentReminder:
    """A payment reminder (Zahlungserinnerung/Mahnung) referencing an invoice."""

    sender: Sender
    recipient: Party
    meta: DocumentMeta
    invoice_number: str
    invoice_date: str
    amount_cents: int
    new_deadline: str
    stage: str = "Zahlungserinnerung"
    reminder_fee_cents: int = 0

    def render(self, form) -> bytes:
        def draw_body(cursor: Cursor) -> None:
            cursor.text(
                f"unsere Rechnung Nr. {self.invoice_number} vom {self.invoice_date} "
                f"über {format_euro(self.amount_cents)}"
            )
            cursor.text("ist bis heute leider noch nicht beglichen.")
            cursor.newline()
            cursor.text("Wir bitten Sie, den offenen Betrag zu begleichen:")
            cursor.newline()
            cursor.text(f"Offener Rechnungsbetrag: {format_euro(self.amount_cents)}")
            total_due = self.amount_cents
            if self.reminder_fee_cents:
                cursor.text(f"Mahngebühr: {format_euro(self.reminder_fee_cents)}")
                total_due += self.reminder_fee_cents
                cursor.text(f"Zu zahlender Gesamtbetrag: {format_euro(total_due)}", font=FONT_BOLD)
            cursor.newline()
            cursor.text(f"Bitte überweisen Sie den Betrag bis zum {self.new_deadline}.")

        return _common_letter(self, form, draw_body)


def _draw_signature_lines(cursor: Cursor, label_a: str, label_b: str) -> None:
    """Draw two side-by-side Ort/Datum + Unterschrift blocks for both parties."""
    cursor.newline(3)
    canvas = cursor.canvas
    left = cursor.left_mm
    mid = left + (cursor.right_mm - left) / 2 + 5.0
    line_len_mm = 55.0
    canvas.setLineWidth(0.4)
    y_line = y_from_top_pt(cursor.y_mm)
    canvas.line(mm_to_pt(left), y_line, mm_to_pt(left + line_len_mm), y_line)
    canvas.line(mm_to_pt(mid), y_line, mm_to_pt(mid + line_len_mm), y_line)
    cursor.newline(0.9)
    canvas.setFont(FONT, BODY_FONT_SIZE - 1)
    y_caption = y_from_top_pt(cursor.y_mm)
    canvas.drawString(mm_to_pt(left), y_caption, f"Ort, Datum / Unterschrift ({label_a})")
    canvas.drawString(mm_to_pt(mid), y_caption, f"Ort, Datum / Unterschrift ({label_b})")
    cursor.newline()


def _wrap(text: str, cursor: Cursor) -> list[str]:
    """Greedy word-wrap to the body width using ReportLab's string metrics.

    Clause texts are free prose, so they must wrap to the 25/20 mm body box;
    measuring with the canvas keeps the wrap honest at the real font size.
    """
    canvas = cursor.canvas
    max_width_pt = mm_to_pt(cursor.content_width_mm)
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if canvas.stringWidth(candidate, FONT, BODY_FONT_SIZE) <= max_width_pt:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


# Re-export a convenient alias so callers can build offer/invoice items directly.
InvoiceItem = LineItem
OfferItem = LineItem

__all__ = [
    "Invoice",
    "Offer",
    "Contract",
    "PaymentReminder",
    "InvoiceItem",
    "OfferItem",
]
