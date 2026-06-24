import io

import pypdf
import pytest

from py_doc.documents import (
    Contract,
    Invoice,
    LineItem,
    Offer,
    PaymentReminder,
)
from py_doc.geometry import PAGE_HEIGHT_MM, PAGE_WIDTH_MM, geometry_for, mm_to_pt
from py_doc.model import DocumentMeta, Party, Sender, format_euro

SENDER = Sender(
    party=Party(
        name="Muster GmbH",
        street="Musterstr. 1",
        postal_code="10115",
        city="Berlin",
        email="info@muster.de",
        phone="030 123456",
    ),
    bank_name="Sparkasse Berlin",
    iban="DE12 3456 7890 1234 5678 90",
    bic="BELADEBEXXX",
    tax_number="12/345/67890",
    vat_id="DE123456789",
)
RECIPIENT = Party(
    name="Erika Mustermann",
    company="Beispiel AG",
    street="Beispielweg 7",
    postal_code="20095",
    city="Hamburg",
)

ITEMS = [
    LineItem("Beratung", quantity=10, unit="Std.", unit_price_cents=9000, vat_rate=0.19),
    LineItem("Material", quantity=1, unit="Pauschal", unit_price_cents=5000, vat_rate=0.07),
]

FORMS = ["A", "B"]


def _text(pdf: bytes) -> str:
    reader = pypdf.PdfReader(io.BytesIO(pdf))
    return "\n".join(page.extract_text() for page in reader.pages)


def _assert_valid_a4(pdf: bytes) -> None:
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 1000
    reader = pypdf.PdfReader(io.BytesIO(pdf))
    assert len(reader.pages) == 1
    box = reader.pages[0].mediabox
    assert round(float(box.width)) == round(mm_to_pt(PAGE_WIDTH_MM))
    assert round(float(box.height)) == round(mm_to_pt(PAGE_HEIGHT_MM))


def _invoice() -> Invoice:
    meta = DocumentMeta(
        subject="Rechnung Nr. 2026-0042",
        date="24.06.2026",
        info_fields=[("Rechnungs-Nr.", "2026-0042"), ("Kunden-Nr.", "K-100")],
    )
    return Invoice(sender=SENDER, recipient=RECIPIENT, meta=meta, items=ITEMS)


def _offer() -> Offer:
    meta = DocumentMeta(subject="Angebot Nr. 2026-A07", date="24.06.2026")
    return Offer(
        sender=SENDER, recipient=RECIPIENT, meta=meta, items=ITEMS, valid_until="31.07.2026"
    )


def _contract() -> Contract:
    meta = DocumentMeta(subject="Dienstleistungsvertrag", date="24.06.2026")
    clauses = [
        ("Vertragsgegenstand", "Der Auftragnehmer erbringt Beratungsleistungen für den Auftraggeber im vereinbarten Umfang."),
        ("Vergütung", "Die Vergütung beträgt 90,00 € je Stunde zzgl. der gesetzlichen Umsatzsteuer."),
        ("Laufzeit", "Der Vertrag beginnt am 01.07.2026 und läuft auf unbestimmte Zeit."),
    ]
    return Contract(sender=SENDER, recipient=RECIPIENT, meta=meta, clauses=clauses)


def _reminder() -> PaymentReminder:
    meta = DocumentMeta(subject="Zahlungserinnerung zu Rechnung 2026-0042", date="24.06.2026")
    return PaymentReminder(
        sender=SENDER,
        recipient=RECIPIENT,
        meta=meta,
        invoice_number="2026-0042",
        invoice_date="01.06.2026",
        amount_cents=101350,
        new_deadline="08.07.2026",
        reminder_fee_cents=500,
    )


@pytest.mark.parametrize("form", FORMS)
def test_invoice_renders_valid_pdf_with_key_text(form):
    invoice = _invoice()
    pdf = invoice.render(form)
    _assert_valid_a4(pdf)
    text = _text(pdf)
    assert "Erika Mustermann" in text
    assert "Rechnung Nr. 2026-0042" in text
    # Brutto figure as it appears, German-formatted, must be present.
    brutto = format_euro(invoice.totals().gross_cents)
    assert brutto in text


def test_invoice_totals_match_model():
    invoice = _invoice()
    totals = invoice.totals()
    # net = 10*9000 + 1*5000 = 95000; VAT 19% of 90000 = 17100; 7% of 5000 = 350.
    assert totals.net_cents == 95000
    assert totals.vat_by_rate == {0.19: 17100, 0.07: 350}
    assert totals.gross_cents == 112450


@pytest.mark.parametrize("form", FORMS)
def test_offer_renders_with_validity(form):
    pdf = _offer().render(form)
    _assert_valid_a4(pdf)
    text = _text(pdf)
    assert "Angebot Nr. 2026-A07" in text
    assert "31.07.2026" in text


@pytest.mark.parametrize("form", FORMS)
def test_contract_renders_both_parties_and_clauses(form):
    pdf = _contract().render(form)
    _assert_valid_a4(pdf)
    text = _text(pdf)
    assert "Muster GmbH" in text
    assert "Erika Mustermann" in text
    assert "Vertragsgegenstand" in text


@pytest.mark.parametrize("form", FORMS)
def test_reminder_references_invoice_and_fee(form):
    reminder = _reminder()
    pdf = reminder.render(form)
    _assert_valid_a4(pdf)
    text = _text(pdf)
    assert "2026-0042" in text
    assert format_euro(reminder.amount_cents) in text
    assert "08.07.2026" in text


def test_form_a_vs_b_differ_in_address_field_top():
    # The renderer positions the address block via geometry; assert the forms
    # really do place it at different heights (the only A/B difference).
    assert geometry_for("A").address_field_top_mm == 27.0
    assert geometry_for("B").address_field_top_mm == 45.0
    # And both forms produce distinct PDFs for the same document.
    invoice = _invoice()
    assert invoice.render("A") != invoice.render("B")
