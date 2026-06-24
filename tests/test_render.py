import io

import pypdf

from py_doc.geometry import PAGE_HEIGHT_MM, PAGE_WIDTH_MM, mm_to_pt
from py_doc.model import DocumentMeta, Party, Sender
from py_doc.render import LetterContent, render_letter

SENDER = Sender(party=Party(name="Muster GmbH", city="Berlin", postal_code="10115"))
RECIPIENT = Party(name="Erika Mustermann", city="Hamburg", postal_code="20095")


def _letter(body_text: str = "Hallo Welt") -> LetterContent:
    return LetterContent(
        sender=SENDER,
        recipient=RECIPIENT,
        meta=DocumentMeta(subject="Betreff Zeile", date="24.06.2026"),
        draw_body=lambda cursor: cursor.text(body_text),
    )


def _extract_text(pdf_bytes: bytes) -> str:
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    return "\n".join(page.extract_text() for page in reader.pages)


def test_render_returns_nonempty_a4_pdf():
    for form in ("A", "B"):
        pdf = render_letter(_letter(), form)
        assert pdf.startswith(b"%PDF")
        reader = pypdf.PdfReader(io.BytesIO(pdf))
        assert len(reader.pages) == 1
        box = reader.pages[0].mediabox
        assert round(float(box.width)) == round(mm_to_pt(PAGE_WIDTH_MM))
        assert round(float(box.height)) == round(mm_to_pt(PAGE_HEIGHT_MM))


def test_render_contains_recipient_subject_and_body():
    text = _extract_text(render_letter(_letter("Mein Fließtext"), "A"))
    assert "Erika Mustermann" in text
    assert "Betreff Zeile" in text
    assert "Mein Fließtext" in text


def test_form_a_and_b_place_subject_at_different_heights():
    # The subject baseline tracks the address field, which differs by form, so
    # the same content renders at a different vertical position.
    captured: dict[str, float] = {}

    def make(form_key: str) -> LetterContent:
        def draw_body(cursor):
            captured[form_key] = cursor.y_mm
            cursor.text("x")

        return LetterContent(
            sender=SENDER,
            recipient=RECIPIENT,
            meta=DocumentMeta(subject="S", date="24.06.2026"),
            draw_body=draw_body,
        )

    render_letter(make("A"), "A")
    render_letter(make("B"), "B")
    assert captured["B"] > captured["A"]
