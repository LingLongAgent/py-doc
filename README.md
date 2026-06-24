# py_doc

Python-Package zum Erzeugen **offizieller Geschäftsdokumente** als PDF nach
**DIN 5008 – Form A und Form B**:

- **Rechnung** (Positionen, USt je Satz, Summen, Zahlungsziel)
- **Angebot** (Positionen, Gültigkeit)
- **Vertrag** (zwei Parteien, nummerierte §-Klauseln, Unterschriftszeilen)
- **Zahlungserinnerung / Mahnung** (Bezug auf Rechnung, Stufe, Mahngebühr, Frist)

Klare Trennung: Die Geometrie (DIN-Maße) liegt isoliert in `geometry.py` und ist
voll getestet; der Renderer liest **jede** Position daraus. Der einzige
Unterschied zwischen **Form A** (kleiner/kein Briefkopf, Anschriftfeld bei 27 mm)
und **Form B** (großer Briefkopf, Anschriftfeld bei 45 mm) ist die vertikale Lage
von Anschriftfeld und Falzmarken — beide Formen sind implementiert.

Geld wird durchgehend als **ganzzahlige Cent** geführt (keine Float-Beträge); die
USt wird je Position gerundet und je Satz summiert, sodass Netto + USt == Brutto
exakt aufgeht. Die Anzeige erfolgt deutsch formatiert (`1.234,56 €`).

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Schnellstart — Absender & Empfänger

```python
from py_doc import Party, Sender

sender = Sender(
    party=Party(
        name="Anna Beispiel",
        company="Beispiel Software GmbH",
        street="Lindenstr. 12",
        postal_code="10969",
        city="Berlin",
        email="rechnung@beispiel-software.de",
        phone="030 9876543",
    ),
    iban="DE89 1005 0000 0123 4567 89",
    bic="BELADEBEXXX",
    vat_id="DE298765432",
)

recipient = Party(
    name="Dr. Erika Mustermann",
    company="Mustermann Handel AG",
    street="Hafenstr. 88",
    postal_code="20457",
    city="Hamburg",
)
```

### Rechnung

```python
from py_doc import DocumentMeta, Form, Invoice, LineItem

invoice = Invoice(
    sender=sender,
    recipient=recipient,
    meta=DocumentMeta(
        subject="Rechnung Nr. 2026-0042",
        date="24.06.2026",
        info_fields=[("Rechnungs-Nr.", "2026-0042"), ("Kunden-Nr.", "K-100")],
    ),
    items=[
        LineItem("Beratung", quantity=10, unit="Std.", unit_price_cents=11000, vat_rate=0.19),
        LineItem("Schulung", quantity=3, unit="Stk.", unit_price_cents=2500, vat_rate=0.07),
    ],
)
open("rechnung.pdf", "wb").write(invoice.render(Form.B))
print(invoice.totals().gross_cents)  # Brutto in Cent
```

### Angebot

```python
from py_doc import DocumentMeta, Form, LineItem, Offer

offer = Offer(
    sender=sender,
    recipient=recipient,
    meta=DocumentMeta(subject="Angebot Nr. 2026-A07", date="24.06.2026"),
    items=[LineItem("Lizenz", quantity=1, unit="Stk.", unit_price_cents=49900, vat_rate=0.19)],
    valid_until="31.07.2026",
)
open("angebot.pdf", "wb").write(offer.render(Form.A))
```

### Vertrag

```python
from py_doc import Contract, DocumentMeta, Form

contract = Contract(
    sender=sender,
    recipient=recipient,
    meta=DocumentMeta(subject="Dienstleistungsvertrag", date="24.06.2026"),
    clauses=[
        ("Vertragsgegenstand", "Der Auftragnehmer erbringt Beratungsleistungen im vereinbarten Umfang."),
        ("Vergütung", "Die Vergütung beträgt 110,00 € je Stunde zzgl. gesetzlicher USt."),
        ("Laufzeit", "Der Vertrag beginnt am 01.07.2026 und läuft auf unbestimmte Zeit."),
    ],
)
open("vertrag.pdf", "wb").write(contract.render(Form.A))
```

### Zahlungserinnerung / Mahnung

```python
from py_doc import DocumentMeta, Form, PaymentReminder

reminder = PaymentReminder(
    sender=sender,
    recipient=recipient,
    meta=DocumentMeta(subject="Zahlungserinnerung zu Rechnung 2026-0042", date="24.06.2026"),
    invoice_number="2026-0042",
    invoice_date="01.06.2026",
    amount_cents=101350,
    new_deadline="08.07.2026",
    stage="Zahlungserinnerung",
    reminder_fee_cents=500,
)
open("mahnung.pdf", "wb").write(reminder.render(Form.B))
```

## Beispiel-PDFs erzeugen

Schreibt je ein Muster pro Dokumenttyp × Form (A/B) nach `examples/`
(die PDFs sind gitignored):

```bash
python examples/generate_samples.py
# oder gleichwertig:
python -m py_doc
```

## Entwicklung

```bash
ruff check . && pytest -q
```

## DIN-5008-Vereinfachungen

Das Package setzt die maßgeblichen DIN-5008-Strukturmerkmale um (Anschriftfeld
inkl. Rücksendeangabe, Informationsblock rechts, Falz-/Lochmarken, Betreff ohne
Label, Body-Ränder 25/20 mm, Fußzeile). Bewusst vereinfacht: Es gibt aktuell
keinen automatischen Seitenumbruch (sehr lange Positions- oder Klausellisten
laufen auf einer Seite), und Schriftarten sind auf die PDF-Standardfonts
(Helvetica) festgelegt.
