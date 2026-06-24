"""Generate one sample PDF per document type × form into ``examples/``.

Run from the project root with the venv active::

    python examples/generate_samples.py

The PDFs themselves are gitignored; this script must always run and is the
quickest way to eyeball the rendered output for both Form A and Form B.
"""

from __future__ import annotations

from pathlib import Path

from py_doc import (
    Contract,
    DocumentMeta,
    Form,
    Invoice,
    LineItem,
    Offer,
    Party,
    PaymentReminder,
    Sender,
)

OUTPUT_DIR = Path(__file__).parent

SENDER = Sender(
    party=Party(
        name="Anna Beispiel",
        company="Beispiel Software GmbH",
        street="Lindenstr. 12",
        postal_code="10969",
        city="Berlin",
        contact="Anna Beispiel",
        email="rechnung@beispiel-software.de",
        phone="030 9876543",
    ),
    bank_name="Berliner Sparkasse",
    iban="DE89 1005 0000 0123 4567 89",
    bic="BELADEBEXXX",
    tax_number="29/123/45678",
    vat_id="DE298765432",
)

RECIPIENT = Party(
    name="Dr. Erika Mustermann",
    company="Mustermann Handel AG",
    street="Hafenstr. 88",
    postal_code="20457",
    city="Hamburg",
)

ITEMS = [
    LineItem("Konzeption & Beratung", quantity=12, unit="Std.", unit_price_cents=11000, vat_rate=0.19),
    LineItem("Softwarelizenz (Jahr)", quantity=1, unit="Stk.", unit_price_cents=49900, vat_rate=0.19),
    LineItem("Schulungsunterlagen", quantity=3, unit="Stk.", unit_price_cents=2500, vat_rate=0.07),
]


def build_documents() -> dict[str, object]:
    """Return one ready-to-render instance of each document type."""
    invoice = Invoice(
        sender=SENDER,
        recipient=RECIPIENT,
        meta=DocumentMeta(
            subject="Rechnung Nr. 2026-0042",
            date="24.06.2026",
            info_fields=[("Rechnungs-Nr.", "2026-0042"), ("Kunden-Nr.", "K-100")],
        ),
        items=ITEMS,
    )
    offer = Offer(
        sender=SENDER,
        recipient=RECIPIENT,
        meta=DocumentMeta(subject="Angebot Nr. 2026-A07", date="24.06.2026"),
        items=ITEMS,
        valid_until="31.07.2026",
    )
    contract = Contract(
        sender=SENDER,
        recipient=RECIPIENT,
        meta=DocumentMeta(subject="Dienstleistungsvertrag", date="24.06.2026"),
        clauses=[
            ("Vertragsgegenstand", "Der Auftragnehmer erbringt für den Auftraggeber Software- und Beratungsleistungen im vereinbarten Umfang."),
            ("Vergütung", "Die Vergütung erfolgt nach Aufwand zu 110,00 € je Stunde zzgl. der gesetzlichen Umsatzsteuer."),
            ("Laufzeit und Kündigung", "Der Vertrag beginnt am 01.07.2026 und kann mit einer Frist von vier Wochen zum Monatsende gekündigt werden."),
        ],
    )
    reminder = PaymentReminder(
        sender=SENDER,
        recipient=RECIPIENT,
        meta=DocumentMeta(subject="Zahlungserinnerung zu Rechnung 2026-0042", date="24.06.2026"),
        invoice_number="2026-0042",
        invoice_date="01.06.2026",
        amount_cents=invoice.totals().gross_cents,
        new_deadline="08.07.2026",
        reminder_fee_cents=500,
    )
    return {
        "rechnung": invoice,
        "angebot": offer,
        "vertrag": contract,
        "zahlungserinnerung": reminder,
    }


def main() -> None:
    for name, document in build_documents().items():
        for form in (Form.A, Form.B):
            pdf_bytes = document.render(form)
            path = OUTPUT_DIR / f"{name}_form_{form.value}.pdf"
            path.write_bytes(pdf_bytes)
            print(f"wrote {path} ({len(pdf_bytes)} bytes)")


if __name__ == "__main__":
    main()
