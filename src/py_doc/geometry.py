"""DIN 5008 page geometry for German business letters — Form A and Form B.

This module is the spec-critical core: it encodes the millimetre measurements
the standard prescribes for an A4 letter, separated cleanly from any rendering
so the geometry can be unit-tested on its own.

The only structural difference between **Form A** and **Form B** is vertical:
Form A places the address field higher (small/no letterhead), Form B places it
lower to leave room for a large letterhead (Briefkopf). The fold marks
(Falzmarken) move with it.

All measurements are millimetres from the top-left corner of the A4 page,
unless converted via :func:`mm_to_pt` for the PDF canvas (ReportLab works in
points; 1 mm = 2.834645… pt).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

MM_PER_PT = 25.4 / 72.0
PT_PER_MM = 72.0 / 25.4

# A4 page size in millimetres.
PAGE_WIDTH_MM = 210.0
PAGE_HEIGHT_MM = 297.0

# Address field (window-envelope compatible) — identical size in both forms.
ADDRESS_FIELD_LEFT_MM = 20.0
ADDRESS_FIELD_WIDTH_MM = 85.0
ADDRESS_FIELD_HEIGHT_MM = 40.0

# Within the address field: the return-address / remark zone sits on top, the
# recipient (Anschriftzone) below it.
RETURN_ADDRESS_HEIGHT_MM = 17.7  # Rücksendeangabe + Zusatz-/Vermerkzone

# Body text margins (DIN 5008): left 25 mm, right 20 mm.
BODY_LEFT_MARGIN_MM = 25.0
BODY_RIGHT_MARGIN_MM = 20.0

# Hole-punch mark is at the vertical centre of the page in both forms.
HOLE_MARK_MM = 148.5


class Form(StrEnum):
    """The two DIN 5008 letter forms."""

    A = "A"
    B = "B"


@dataclass(frozen=True)
class LetterGeometry:
    """Resolved vertical geometry for one :class:`Form`."""

    form: Form
    address_field_top_mm: float
    first_fold_mark_mm: float
    second_fold_mark_mm: float

    @property
    def recipient_zone_top_mm(self) -> float:
        """Top of the Anschriftzone (where the recipient address is printed)."""
        return self.address_field_top_mm + RETURN_ADDRESS_HEIGHT_MM

    @property
    def address_field_bottom_mm(self) -> float:
        return self.address_field_top_mm + ADDRESS_FIELD_HEIGHT_MM


# The defining measurements of each form (millimetres from the top edge).
_GEOMETRY: dict[Form, LetterGeometry] = {
    Form.A: LetterGeometry(Form.A, address_field_top_mm=27.0,
                           first_fold_mark_mm=87.0, second_fold_mark_mm=192.0),
    Form.B: LetterGeometry(Form.B, address_field_top_mm=45.0,
                           first_fold_mark_mm=105.0, second_fold_mark_mm=210.0),
}


def geometry_for(form: Form | str) -> LetterGeometry:
    """Return the :class:`LetterGeometry` for a form (``Form`` or ``"A"``/``"B"``)."""
    return _GEOMETRY[Form(form)]


def mm_to_pt(mm: float) -> float:
    """Convert millimetres to PDF points."""
    return mm * PT_PER_MM


def pt_to_mm(pt: float) -> float:
    """Convert PDF points to millimetres."""
    return pt * MM_PER_PT


def y_from_top_pt(mm_from_top: float) -> float:
    """PDF y-coordinate (origin bottom-left) for a distance measured from the top."""
    return mm_to_pt(PAGE_HEIGHT_MM - mm_from_top)
